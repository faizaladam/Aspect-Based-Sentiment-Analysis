# dashboard_final.py  ← FINAL, ERROR-FREE, NEGATIVE BARS
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time

st.set_page_config(page_title="Real-Time ABSA Brand Perception", layout="wide")
st.markdown("""
    <h1 style='text-align: center; color: #1E90FF;'>
         AspectBased Brand Perception 
    </h1>
    
    
""", unsafe_allow_html=True)

API_BASE = "http://localhost:8004/api"

# === AUTO REFRESH CONTROL ===
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = True
if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = datetime.now()

col1, col2, col3 = st.columns([1, 1, 3])
with col1:
    if st.button("Manual Refresh Now", type="primary"):
        st.session_state.last_refresh = datetime.now()
        st.rerun()
with col2:
    if st.button("Stop Auto Refresh" if st.session_state.auto_refresh else "Enable Auto Refresh"):
        st.session_state.auto_refresh = not st.session_state.auto_refresh
with col3:
    status = "ON" if st.session_state.auto_refresh else "OFF"
    color = "green" if st.session_state.auto_refresh else "red"
    st.markdown(f"<h4>Auto-refresh: <span style='color:{color};'>{status}</span> (every 30s)</h4>", unsafe_allow_html=True)

# Auto refresh logic
if st.session_state.auto_refresh:
    time.sleep(1)
    if (datetime.now() - st.session_state.last_refresh).seconds >= 30:
        st.rerun()

# === FETCH DATA ===
@st.cache_data(ttl=25)
def get_brand_data(brand):
    try:
        return requests.get(f"{API_BASE}/{brand.lower()}", timeout=10).json()
    except Exception as e:
        st.error(f"API Error: {e}")
        return None

brands = ["apple", "samsung", "tesla", "google"]
brand_tabs = st.tabs(["APPLE", "SAMSUNG", "TESLA", "GOOGLE"])

for tab, brand in zip(brand_tabs, brands):
    with tab:
        data = get_brand_data(brand)
        if not data:
            st.error("Cannot connect to API. Run: `uvicorn stats_api:app --port 8004 --reload`")
            st.stop()

        # Header Metrics
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Overall Positivity", f"{data['overall_positivity_score']:.1f}%", data['sentiment_change_last_6h'])
        c2.metric("Total Posts (7d)", data['total_posts'])
        c3.metric("Aspect Mentions", data['total_aspect_mentions'])
        c4.metric("Controversy Index", data['controversy_index'])
        c5.metric("Live Spike", "YES" if data['spike_detected'] else "No", delta="HIGH ACTIVITY" if data['spike_detected'] else None)

        st.markdown("---")

        # Platform Gap + Gauge
        col_left, col_right = st.columns([1, 1])
        with col_left:
            st.subheader("Platform Sentiment Gap")
            plat = data['platform_sentiment']
            fig = go.Figure()
            colors = ['#FF4444' if k == 'REDDIT' else '#00C851' for k in plat.keys()]
            fig.add_trace(go.Bar(x=list(plat.keys()), y=list(plat.values()), marker_color=colors, text=[f"{v}%" for v in plat.values()], textposition='outside'))
            fig.update_layout(height=400, title=f"{data['brand']} – Reddit vs X", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        with col_right:
            st.subheader("Overall Brand Perception")
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=data['overall_positivity_score'],
                title={'text': f"{data['brand']} Positivity"},
                delta={'reference': 60},
                gauge={'axis': {'range': [0, 100]},
                       'bar': {'color': "#1E90FF"},
                       'steps': [{'range': [0, 40], 'color': "red"},
                                 {'range': [40, 70], 'color': "yellow"},
                                 {'range': [70, 100], 'color': "green"}]}
            ))
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        # === PRAISE & PAIN CHARTS ===
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top Praise Drivers")
            praise_df = pd.DataFrame(data['top_3_praise_aspects'])
            if not praise_df.empty:
                fig = px.bar(praise_df, x='aspect', y='positivity_rate', color='positivity_rate',
                             color_continuous_scale='Greens', text='positivity_rate')
                fig.update_traces(texttemplate='%{text:.0f}%', textposition='outside')
                fig.update_layout(showlegend=False, height=400, yaxis_range=[0, 100])
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("Top Pain Points")
            pain_df = pd.DataFrame(data['top_3_pain_points'])
            if not pain_df.empty:
                # USE NEGATIVITY_RATE (negative values)
                fig = px.bar(pain_df, x='aspect', y='negativity_rate', color='negativity_rate',
                             color_continuous_scale='Reds', text='negativity_rate')
                fig.update_traces(texttemplate='%{text:.0f}%', textposition='outside')
                fig.update_layout(showlegend=False, height=400, yaxis_range=[-100, 0])
                fig.update_yaxes(title="Negativity %")
                st.plotly_chart(fig, use_container_width=True)

        # Key Insight
        st.markdown("### AI-Generated Insight")
        st.info(f"**{data['key_insight']}**")

        # Latest Posts
        st.markdown("### Live Feed – Latest 5 Posts")
        for post in data['latest_5_posts']:
            icon = "Positive" if post['main_sentiment'] == "POS" else "Negative"
            color = "success" if post['main_sentiment'] == "POS" else "error"
            with st.container():
                a, b = st.columns([0.15, 0.85])
                a.markdown(f"<h4>{icon}</h4>", unsafe_allow_html=True)
                b.markdown(f"**{post['platform']}** • {post['time_ago']}")
                st.markdown(f"*{post['title']}*")
                st.caption(f"Aspects: {', '.join(post['aspects'])}")
                st.markdown("---")

        st.markdown(f"<small>Last updated: {data['generated_at']}</small>", unsafe_allow_html=True)

# Footer
st.markdown("""
    <hr>
    <p style='text-align: center; color: gray;'>
        <b>T2070645982</b> – Real-Time ABSA using BERT & RoBERTa<br>
        All 5 Objectives Achieved • Platform Divergence Proven • Live Pipeline Complete
    </p>
""", unsafe_allow_html=True)