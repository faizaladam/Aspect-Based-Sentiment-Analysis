
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import praw
import json
import requests
from datetime import datetime, timedelta
import sqlite3
import os
import threading
from typing import List, Dict, Optional
from dotenv import load_dotenv
import random
import time

load_dotenv()

app = FastAPI(title="Reddit Fetcher API", version="3.1")

# ===============================
# BRANDS & SUBREDDIT MAPPING
# ===============================
BRANDS = ['apple', 'samsung', 'tesla', 'google']

# UPDATE THIS IN fetcher_api.py
SUBREDDIT_TO_BRAND = {
    # Apple
    'apple': 'apple',
    'iphone': 'apple',
    'macos': 'apple',
    'applewatch': 'apple',
    'ipad': 'apple',

    # Samsung
    'samsung': 'samsung',
    'galaxy': 'samsung',        # NEW
    'galaxynote': 'samsung',    # NEW
    'android': 'samsung',       # Shared, but OK

    # Tesla
    'teslamotors': 'tesla',
    'tesla': 'tesla',           # NEW
    'electricvehicles': 'tesla',# NEW
    'cybertruck': 'tesla',      # NEW

    # Google
    'googlepixel': 'google',
    'android': 'google' # optional
}
SUBREDDITS = list(SUBREDDIT_TO_BRAND.keys())

# ===============================
# Pydantic Models
# ===============================
class FetcherStatus(BaseModel):
    is_running: bool
    last_fetch: Optional[str]
    total_posts: int

class SentimentData(BaseModel):
    id: str
    post_id: str
    subreddit: str
    title: str
    content: str
    keywords_mentioned: List[str]
    timestamp: str
    found_aspects: List[str]
    predictions: List[Dict]
    model_used: str
    created_utc: str
    score: int
    num_comments: int
    platform: str
    brand: str


# ===============================
# Reddit Fetcher Service
# ===============================
class RedditFetcherService:
    def __init__(self):
        self.reddit = praw.Reddit(
            client_id=os.getenv("REDDIT_CLIENT_ID"),
            client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
            user_agent=os.getenv("REDDIT_USER_AGENT"),
            username=os.getenv("REDDIT_USERNAME"),
            password=os.getenv("REDDIT_PASSWORD")
        )
        self.sentiment_api_url = "http://localhost:8000/predict"
        self.target_keywords = [
            'battery','battery life','service','performance','price','design','durability','camera',
            'microphones','noise cancellation','compatibility','heartrate','quality','repairability','frame',
            'USB-C','iOS','display','bug','feature','update','upgrade','downgrade','recommend','avoid',
            'buy','screen','speakers','sound','storage','memory','speed'
        ]
        self.subreddits = SUBREDDITS
        self.db_path = "reddit_sentiment_realtime.db"
        self.init_database()
        self.processed_posts = set()
        self.is_running = False
        self.last_fetch_time = None
        self.fetcher_thread = None

    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS social_sentiment (
                id TEXT PRIMARY KEY,
                post_id TEXT,
                subreddit TEXT,
                title TEXT,
                content TEXT,
                keywords_mentioned TEXT,
                timestamp DATETIME,
                found_aspects TEXT,
                predictions TEXT,
                model_used TEXT,
                created_utc DATETIME,
                score INTEGER,
                num_comments INTEGER,
                platform TEXT,
                brand TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def contains_target_keywords(self, text):
        txt = text.lower()
        return [kw for kw in self.target_keywords if kw in txt] or None

    def clean_text(self, text):
        return ' '.join((text or "").split())[:500]

    def get_sentiment_analysis(self, text, model="roberta"):
        try:
            resp = requests.post(self.sentiment_api_url, json={"text": text, "model_choice": model}, timeout=10)
            return resp.json() if resp.status_code == 200 else None
        except Exception as e:
            print(f"Sentiment API error: {e}")
            return None

    def save_to_database(self, post_data, sentiment_result):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute('''
            INSERT OR REPLACE INTO social_sentiment
            (id, post_id, subreddit, title, content, keywords_mentioned, timestamp,
             found_aspects, predictions, model_used, created_utc, score, num_comments, platform, brand)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            f"reddit_{post_data['post_id']}",
            post_data['post_id'],
            post_data['subreddit'],
            post_data['title'],
            post_data['content'],
            json.dumps(post_data['keywords_mentioned']),
            datetime.now().isoformat(),
            json.dumps(sentiment_result['found_aspects']) if sentiment_result else None,
            json.dumps(sentiment_result['predictions']) if sentiment_result else None,
            sentiment_result['model_used'] if sentiment_result else None,
            datetime.fromtimestamp(post_data['created_utc']).isoformat(),
            post_data['score'],
            post_data['num_comments'],
            'reddit',
            post_data['brand']
        ))
        conn.commit()
        conn.close()

    def fetch_and_process_posts(self):
        new_posts = []
        seen_ids = set()

        for sub_name in self.subreddits:
            brand = SUBREDDIT_TO_BRAND.get(sub_name.lower())
            if not brand or brand not in BRANDS:
                continue

            try:
                subreddit = self.reddit.subreddit(sub_name)
                for submission in subreddit.new(limit=50):
                    post_id = submission.id
                    if post_id in self.processed_posts or post_id in seen_ids:
                        continue

                    created_dt = datetime.fromtimestamp(submission.created_utc)
                    if (datetime.now() - created_dt) > timedelta(hours=24):
                        continue

                    full_text_lower = f"{submission.title} {submission.selftext}".lower()
                    kw = self.contains_target_keywords(full_text_lower)
                    if not kw:
                        continue

                    post_data = {
                        'post_id': post_id,
                        'subreddit': sub_name,
                        'title': submission.title,
                        'content': self.clean_text(submission.selftext),
                        'full_text': self.clean_text(f"{submission.title} {submission.selftext}"),
                        'keywords_mentioned': kw,
                        'created_utc': submission.created_utc,
                        'score': submission.score,
                        'num_comments': submission.num_comments,
                        'brand': brand
                    }
                    new_posts.append(post_data)
                    seen_ids.add(post_id)
                    self.processed_posts.add(post_id)

            except Exception as e:
                print(f"Error r/{sub_name}: {e}")

        for post in new_posts:
            try:
                model = random.choice(['bert', 'roberta'])
                result = self.get_sentiment_analysis(post['full_text'], model)
                if result:
                    self.save_to_database(post, result)
                    print(f"[{post['brand'].upper()}] r/{post['subreddit']} {post['title'][:50]}... [{model.upper()}]")
                time.sleep(1)
            except Exception as e:
                print(f"Post error {post['post_id']}: {e}")

        return len(new_posts)

    def run_continuous_fetching(self):
        print("Reddit fetcher started (ALL BRANDS)")
        while self.is_running:
            try:
                self.last_fetch_time = datetime.now()
                cnt = self.fetch_and_process_posts()
                print(f"[{self.last_fetch_time.strftime('%H:%M:%S')}] {cnt} new Reddit posts")
                time.sleep(120)
            except Exception as e:
                print(f"Fetcher loop error: {e}")
                time.sleep(60)

    def start_fetching(self):
        if not self.is_running:
            self.is_running = True
            self.fetcher_thread = threading.Thread(target=self.run_continuous_fetching, daemon=True)
            self.fetcher_thread.start()
            return True
        return False

    def stop_fetching(self):
        self.is_running = False
        return True

    def get_status(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM social_sentiment WHERE platform = 'reddit'")
        total = cur.fetchone()[0]
        conn.close()
        return {
            "is_running": self.is_running,
            "last_fetch": self.last_fetch_time.isoformat() if self.last_fetch_time else None,
            "total_posts": total
        }

    def get_recent_data(self, limit=50):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute('SELECT * FROM social_sentiment WHERE platform = "reddit" ORDER BY timestamp DESC LIMIT ?', (limit,))
        rows = cur.fetchall()
        conn.close()
        return [{
            "id": r[0], "post_id": r[1], "subreddit": r[2], "title": r[3],
            "content": r[4], "keywords_mentioned": json.loads(r[5]) if r[5] else [],
            "timestamp": r[6], "found_aspects": json.loads(r[7]) if r[7] else [],
            "predictions": json.loads(r[8]) if r[8] else [], "model_used": r[9],
            "created_utc": r[10], "score": r[11], "num_comments": r[12],
            "platform": r[13], "brand": r[14]
        } for r in rows]


# ===============================
# API Endpoints
# ===============================
fetcher_service = RedditFetcherService()

@app.get("/")
async def root():
    return {"message": "Reddit Fetcher API v3.1 — ALL BRANDS"}

@app.get("/status", response_model=FetcherStatus)
async def status():
    return FetcherStatus(**fetcher_service.get_status())

@app.post("/start")
async def start():
    return {"status": "started"} if fetcher_service.start_fetching() else {"status": "already_running"}

@app.post("/stop")
async def stop():
    return {"status": "stopped"} if fetcher_service.stop_fetching() else {"status": "not_running"}

@app.get("/data", response_model=List[SentimentData])
async def data(limit: int = 50):
    return fetcher_service.get_recent_data(limit)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)