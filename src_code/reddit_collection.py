from dotenv import load_dotenv
import time
import pandas as pd
import re
import os
import random
from datetime import datetime

import praw
from prawcore.exceptions import RequestException, ResponseException, ServerError
from praw.exceptions import RedditAPIException

# Load credentials from .env
load_dotenv()
client_id = os.getenv("REDDIT_CLIENT_ID")
client_secret = os.getenv("REDDIT_CLIENT_SECRET")
user_agent = os.getenv("REDDIT_USER_AGENT")
username = os.getenv("REDDIT_USERNAME")
password = os.getenv("REDDIT_PASSWORD")

# Initialize Reddit instance
reddit = praw.Reddit(
    client_id=client_id,
    client_secret=client_secret,
    user_agent=user_agent,
    username=username,
    password=password
)

class RedditRateLimiter:
    def __init__(self):
        self.request_count = 0
        self.start_time = time.time()
        self.max_requests_per_minute = 50  # Conservative limit (Reddit allows 60)
        
    def wait_if_needed(self):
        """Ensure we don't exceed rate limits"""
        self.request_count += 1
        elapsed_time = time.time() - self.start_time
        
        # If we've made too many requests in the current minute, wait
        if self.request_count >= self.max_requests_per_minute:
            if elapsed_time < 60:
                sleep_time = 60 - elapsed_time + random.uniform(1, 5)  # Add random buffer
                print(f"Rate limit prevention: Sleeping for {sleep_time:.2f} seconds")
                time.sleep(sleep_time)
            
            # Reset counters
            self.request_count = 0
            self.start_time = time.time()
        
        # Add small random delay between requests to be extra safe
        time.sleep(random.uniform(1.2, 2.5))

def save_progress(data, filename="reddit_progress.csv"):
    """Save current progress to avoid losing data"""
    if data:
        df = pd.DataFrame(data)
        df = df.drop_duplicates(subset=["id"])
        df.to_csv(filename, index=False)
        print(f"Progress saved: {len(df)} unique posts saved to {filename}")

def handle_rate_limit_error(error_message):
    """Extract wait time from rate limit error message"""
    wait_time = 300  # Default 5 minutes if we can't parse
    
    # Try to extract minutes
    m = re.search(r"(\d+) minutes?", error_message)
    if m:
        wait_time = int(m.group(1)) * 60 + 30  # Add 30 second buffer
    else:
        # Try to extract seconds
        m = re.search(r"(\d+) seconds?", error_message)
        if m:
            wait_time = int(m.group(1)) + 10  # Add 10 second buffer
    
    return wait_time

def collect_posts_safely(subreddit, keyword, p_type, target_posts, rate_limiter, existing_ids):
    """Safely collect posts with proper error handling and rate limiting"""
    posts_collected = 0
    after = None
    max_retries = 3
    consecutive_failures = 0
    max_consecutive_failures = 5
    posts_data = []
    
    print(f"Starting collection for {subreddit.display_name}/{keyword}/{p_type}")
    
    while posts_collected < target_posts and consecutive_failures < max_consecutive_failures:
        retry_count = 0
        success = False
        
        while retry_count < max_retries and not success:
            try:
                rate_limiter.wait_if_needed()
                
                # Get posts based on type
                if p_type == "search":
                    posts = subreddit.search(keyword, limit=25, params={"after": after} if after else {})
                elif p_type == "top":
                    posts = getattr(subreddit, p_type)(limit=25, params={"after": after} if after else {}, time_filter="all")
                else:  # hot or new
                    posts = getattr(subreddit, p_type)(limit=25, params={"after": after} if after else {})
                
                post_count = 0
                last_post = None
                
                for post in posts:
                    post_count += 1
                    last_post = post
                    
                    # Check if post contains keyword and isn't duplicate
                    if (keyword.lower() in post.title.lower() or 
                        keyword.lower() in (post.selftext or "").lower()) and \
                       post.id not in existing_ids:
                        
                        # Get comments safely
                        comments = []
                        try:
                            if post.num_comments > 0:
                                rate_limiter.wait_if_needed()
                                post.comments.replace_more(limit=0)  # Remove "more comments"
                                comments = [comment.body for comment in post.comments.list()[:5] 
                                          if hasattr(comment, 'body')]
                        except Exception as e:
                            print(f"Warning: Could not fetch comments for post {post.id}: {e}")
                        
                        post_data = {
                            "id": post.id,
                            "title": post.title,
                            "text": post.selftext if post.selftext else "No selftext available",
                            "subreddit": subreddit.display_name,
                            "timestamp": post.created_utc,
                            "type": p_type,
                            "keyword": keyword,
                            "comments": comments,
                            "score": post.score,
                            "num_comments": post.num_comments,
                            "url": post.url
                        }
                        
                        posts_data.append(post_data)
                        existing_ids.add(post.id)
                        posts_collected += 1
                        
                        print(f"  Collected post {posts_collected}/{target_posts} for {subreddit.display_name}/{keyword}/{p_type}")
                        
                        if posts_collected >= target_posts:
                            break
                
                # Update pagination
                if last_post and posts_collected < target_posts and post_count > 0:
                    after = last_post.fullname
                else:
                    break  # No more posts available
                
                success = True
                consecutive_failures = 0
                
            except RedditAPIException as e:
                print(f"Reddit API Exception: {e}")
                for subexc in e.items:
                    if subexc.error_type == "RATELIMIT":
                        wait_time = handle_rate_limit_error(subexc.message)
                        print(f"Rate limit hit. Sleeping for {wait_time} seconds.")
                        time.sleep(wait_time)
                        # Reset rate limiter after forced wait
                        rate_limiter.request_count = 0
                        rate_limiter.start_time = time.time()
                    else:
                        print(f"API Error: {subexc.error_type} - {subexc.message}")
                        time.sleep(30)
                retry_count += 1
                
            except (RequestException, ResponseException, ServerError) as e:
                print(f"Network error: {e}")
                retry_count += 1
                wait_time = min(300, 30 * (2 ** retry_count))  # Exponential backoff, max 5 minutes
                print(f"Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)
                
            except Exception as e:
                print(f"Unexpected error: {e}")
                retry_count += 1
                time.sleep(60)
        
        if not success:
            consecutive_failures += 1
            print(f"Failed to collect posts after {max_retries} retries. Consecutive failures: {consecutive_failures}")
            if consecutive_failures < max_consecutive_failures:
                time.sleep(10)  # Wait 2 minutes before trying again
    
    return posts_data

# Main execution
def main():
    # Define parameters
    subreddits = ["apple", "teslamotors", "technology", "android"]
    keywords = ["battery", "service", "performance", "price", "design", "durability", "support"]
    post_types = ["hot", "new", "top", "search"]
    target_posts_per_combo = 25 # ~2500 total posts
    
    # Initialize rate limiter and data collection
    rate_limiter = RedditRateLimiter()
    all_data = []
    existing_ids = set()
    
    total_combos = len(subreddits) * len(keywords) * len(post_types)
    combo_count = 0
    
    print(f"Starting Reddit data collection...")
    print(f"Target: {total_combos} combinations × {target_posts_per_combo} posts = {total_combos * target_posts_per_combo} total posts")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    for sub_name in subreddits:
        try:
            subreddit = reddit.subreddit(sub_name)
            for keyword in keywords:
                for p_type in post_types:
                    combo_count += 1
                    print(f"\nProgress: {combo_count}/{total_combos} - Processing {sub_name}/{keyword}/{p_type}")
                    
                    posts_data = collect_posts_safely(
                        subreddit, keyword, p_type, target_posts_per_combo, 
                        rate_limiter, existing_ids
                    )
                    
                    all_data.extend(posts_data)
                    
                    # Save progress every 10 combinations
                    if combo_count % 10 == 0:
                        save_progress(all_data, f"reddit_progress_{combo_count}.csv")
                    
                    print(f"Completed {sub_name}/{keyword}/{p_type}: collected {len(posts_data)} posts")
                    
        except Exception as e:
            print(f"Error processing subreddit {sub_name}: {e}")
            continue
    
    # Final save
    print(f"\nData collection completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if all_data:
        df = pd.DataFrame(all_data)
        df = df.drop_duplicates(subset=["id"])
        df.to_csv("reddit_full_data.csv", index=False)
        print(f"Final dataset: {len(df)} unique posts saved to reddit_full_data.csv")
        
        # Print summary statistics
        print("\nCollection Summary:")
        print(f"Total unique posts: {len(df)}")
        print(f"Posts by subreddit:")
        for sub in df['subreddit'].value_counts().items():
            print(f"  {sub[0]}: {sub[1]} posts")
    else:
        print("No data collected!")

if __name__ == "__main__":
    main()