
from fastapi import FastAPI
from pydantic import BaseModel
import requests
import json
from datetime import datetime, timedelta, timezone
import sqlite3
import os
import threading
from typing import List, Dict, Optional
from dotenv import load_dotenv
import random
import time

load_dotenv()

app = FastAPI(title="X Fetcher v3.5", version="3.5")

# ===============================
# BRANDS
# ===============================
BRANDS = ['apple', 'samsung', 'tesla', 'google']

BRAND_KEYWORDS = {
    'apple': ['iphone', 'mac', 'ipad', 'airpods', 'watch', 'apple', 'ios', 'a18'],
    'samsung': ['samsung', 'galaxy', 'note', 'fold', 'flip', 'oneui', 'exynos'],
    'tesla': ['tesla', 'model 3', 'model y', 'model s', 'model x', 'cybertruck', 'autopilot'],
    'google': ['pixel', 'android', 'nest', 'google', 'chromecast', 'gemini', 'tensor']
}

# ===============================
# TECH-SPECIFIC KEYWORDS
# ===============================
TECH_ASPECT_KEYWORDS = [
    'battery', 'battery life', 'camera', 'performance', 'display', 'screen', 'storage',
    'speed', 'update', 'bug', 'feature', 'usb-c', 'ios', 'android', 'oneui', 'os',
    'processor', 'chip', 'a18', 'exynos', 'snapdragon', 'tensor', 'overheating',
    'charging', 'charger', 'watt', 'mah', 'pixel', 'fold', 'flip', 'cybertruck', 'range',
    'autopilot', 'firmware', 'software', 'app', 'lag', 'crash', 'freeze'
]

SENTIMENT_MODIFIERS = [
    'good', 'bad', 'great', 'terrible', 'amazing', 'awful', 'fast', 'slow',
    'smooth', 'laggy', 'issue', 'problem', 'fix', 'broken', 'perfect', 'trash',
    'love', 'hate', 'best', 'worst', 'recommend', 'avoid', 'buy', 'regret'
]

# ===============================
# Pydantic Models (Same)
# ===============================
class FetcherStatus(BaseModel):
    is_running: bool
    service_discontinued: bool = False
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
# X Fetcher Service
# ===============================
class XFetcherService:
    def __init__(self):
        self.api_key = os.getenv("TWITTER_API_KEY")
        if not self.api_key:
            raise ValueError("Set TWITTER_API_KEY in .env")
        self.base_url = "https://api.twitterapi.io/twitter/tweet/advanced_search"
        self.sentiment_api_url = "http://localhost:8000/predict"
        self.db_path = "reddit_sentiment_realtime.db"
        self.init_database()
        self.processed_posts = set()
        self.is_running = False
        self.service_discontinued = False
        self.last_fetch_time = None
        self.fetcher_thread = None

    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS social_sentiment (
                id TEXT PRIMARY KEY, post_id TEXT, subreddit TEXT, title TEXT, content TEXT,
                keywords_mentioned TEXT, timestamp DATETIME, found_aspects TEXT, predictions TEXT,
                model_used TEXT, created_utc DATETIME, score INTEGER, num_comments INTEGER,
                platform TEXT, brand TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def is_tech_relevant(self, text: str) -> bool:
        txt = text.lower()
        has_aspect = any(kw in txt for kw in TECH_ASPECT_KEYWORDS)
        has_sentiment = any(kw in txt for kw in SENTIMENT_MODIFIERS)
        return has_aspect and has_sentiment

    def extract_keywords(self, text: str) -> List[str]:
        txt = text.lower()
        return list({
            kw for kw in TECH_ASPECT_KEYWORDS + SENTIMENT_MODIFIERS if kw in txt
        })

    def clean_text(self, text: str) -> str:
        return ' '.join((text or "").split())[:500]

    def get_sentiment_analysis(self, text: str, model: str):
        try:
            resp = requests.post(self.sentiment_api_url, json={"text": text, "model_choice": model}, timeout=15)
            return resp.json() if resp.status_code == 200 else {}
        except Exception as e:
            print(f"[X] Sentiment error: {e}")
            return {}

    def save_to_database(self, post_data: Dict, sentiment_result: Dict):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute('''
            INSERT OR REPLACE INTO social_sentiment
            (id, post_id, subreddit, title, content, keywords_mentioned, timestamp,
             found_aspects, predictions, model_used, created_utc, score, num_comments, platform, brand)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            f"x_{post_data['post_id']}",
            post_data['post_id'],
            "x",
            post_data['title'],
            post_data['content'],
            json.dumps(post_data['keywords_mentioned']),
            datetime.now(timezone.utc).isoformat(),
            json.dumps(sentiment_result.get('found_aspects', [])),
            json.dumps(sentiment_result.get('predictions', [])),
            sentiment_result.get('model_used', 'unknown'),
            post_data['created_utc'],
            post_data['score'],
            post_data['num_comments'],
            'x',
            post_data['brand']
        ))
        conn.commit()
        conn.close()

    def fetch_brand_tweets(self, brand: str, brand_terms: List[str]) -> List[Dict]:
        since_date = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%d")
        brand_query = f"({' OR '.join(brand_terms)})"
        query = f"{brand_query} lang:en -is:retweet since:{since_date}"
        params = {"query": query, "queryType": "Latest"}
        headers = {"X-API-Key": self.api_key}

        all_tweets = []
        next_cursor = None
        page = 0
        max_pages = 6

        while page < max_pages:
            if next_cursor:
                params["cursor"] = next_cursor
            try:
                time.sleep(3)
                resp = requests.get(self.base_url, headers=headers, params=params, timeout=40)
                if resp.status_code == 410 and resp.json().get("code") == "service_discontinued":
                    self.service_discontinued = True
                    self.is_running = False
                    print("[X] TwitterAPI.io permanently discontinued (410). Stopping X polling.")
                    break
                if resp.status_code == 429:
                    print(f"[X {brand.upper()}] Rate limit. Wait 30s...")
                    time.sleep(30)
                    continue
                if resp.status_code != 200:
                    print(f"[X {brand.upper()}] Error {resp.status_code}: {resp.text}")
                    break
                data = resp.json()
                tweets = data.get("tweets", [])
                all_tweets.extend(tweets)
                print(f"[X {brand.upper()}] Page {page+1}: {len(tweets)} tweets")
                if data.get("has_next_page") and data.get("next_cursor"):
                    next_cursor = data.get("next_cursor")
                    page += 1
                else:
                    break
            except Exception as e:
                print(f"[X {brand.upper()}] Request failed: {e}")
                break
        return all_tweets

    def fetch_and_process_tweets(self) -> int:
        new_posts = []
        now_aware = datetime.now(timezone.utc)

        for brand in BRANDS:
            if self.service_discontinued:
                break
            brand_terms = BRAND_KEYWORDS[brand]
            all_tweets = self.fetch_brand_tweets(brand, brand_terms)

            for tweet in all_tweets:
                tweet_id = tweet.get("id")
                if not tweet_id or tweet_id in self.processed_posts:
                    continue

                created_at_str = tweet.get("createdAt")
                if not created_at_str:
                    continue
                try:
                    created_at = datetime.strptime(created_at_str, "%a %b %d %H:%M:%S %z %Y")
                except:
                    continue

                if (now_aware - created_at) > timedelta(hours=72):
                    continue

                full_text = tweet.get("text", "")
                if not full_text or len(full_text) < 20:
                    continue

                # TECH RELEVANCE FILTER
                if not self.is_tech_relevant(full_text):
                    continue

                kw = self.extract_keywords(full_text)
                if not kw:
                    continue

                post_data = {
                    'post_id': tweet_id,
                    'title': full_text[:100],
                    'content': self.clean_text(full_text),
                    'full_text': self.clean_text(full_text),
                    'keywords_mentioned': kw,
                    'created_utc': created_at.isoformat(),
                    'score': tweet.get("publicMetrics", {}).get("likeCount", 0),
                    'num_comments': tweet.get("publicMetrics", {}).get("replyCount", 0),
                    'brand': brand
                }

                model = random.choice(['bert', 'roberta'])
                result = self.get_sentiment_analysis(post_data['full_text'], model)
                self.save_to_database(post_data, result)
                print(f"[{brand.upper()}] X: {post_data['title'][:50]}... | {', '.join(kw[:3])} [{model.upper()}]")
                new_posts.append(post_data)
                self.processed_posts.add(tweet_id)
                time.sleep(0.3)

        return len(new_posts)

    def run_continuous_fetching(self):
        print("X fetcher v3.5 started — TECH-RELEVANT ONLY")
        while self.is_running:
            try:
                started = datetime.now(timezone.utc)
                cnt = self.fetch_and_process_tweets()
                if self.service_discontinued:
                    return
                self.last_fetch_time = started
                print(f"[{self.last_fetch_time.strftime('%H:%M:%S')}] {cnt} TECH-RELEVANT X posts saved")
                time.sleep(300)
            except Exception as e:
                print(f"[X] Loop error: {e}")
                time.sleep(60)

    def start_fetching(self) -> bool:
        if not self.is_running and not self.service_discontinued:
            self.is_running = True
            self.fetcher_thread = threading.Thread(target=self.run_continuous_fetching, daemon=True)
            self.fetcher_thread.start()
            return True
        return False

    def stop_fetching(self) -> bool:
        self.is_running = False
        return True

    def get_status(self) -> Dict:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM social_sentiment WHERE platform = 'x'")
        total = cur.fetchone()[0]
        conn.close()
        return {
            "is_running": self.is_running,
            "service_discontinued": self.service_discontinued,
            "last_fetch": self.last_fetch_time.isoformat() if self.last_fetch_time else None,
            "total_posts": total
        }

    def get_recent_data(self, limit: int = 50) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute('SELECT * FROM social_sentiment WHERE platform = "x" ORDER BY timestamp DESC LIMIT ?', (limit,))
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "id": r[0], "post_id": r[1], "subreddit": r[2], "title": r[3], "content": r[4],
                "keywords_mentioned": json.loads(r[5]) if r[5] else [], "timestamp": r[6],
                "found_aspects": json.loads(r[7]) if r[7] else [], "predictions": json.loads(r[8]) if r[8] else [],
                "model_used": r[9], "created_utc": r[10], "score": r[11], "num_comments": r[12],
                "platform": r[13], "brand": r[14]
            } for r in rows
        ]

# ===============================
# API Endpoints
# ===============================
fetcher_service = XFetcherService()

@app.get("/")
async def root():
    return {"message": "X Fetcher v3.5 — TECH-RELEVANT ONLY"}

@app.get("/status", response_model=FetcherStatus)
async def status():
    return FetcherStatus(**fetcher_service.get_status())

@app.post("/start")
async def start():
    if fetcher_service.service_discontinued:
        return {"status": "service_discontinued"}
    return {"status": "started"} if fetcher_service.start_fetching() else {"status": "already_running"}

@app.post("/stop")
async def stop():
    return {"status": "stopped"} if fetcher_service.stop_fetching() else {"status": "not_running"}

@app.get("/data", response_model=List[SentimentData])
async def data(limit: int = 50):
    return fetcher_service.get_recent_data(limit)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)