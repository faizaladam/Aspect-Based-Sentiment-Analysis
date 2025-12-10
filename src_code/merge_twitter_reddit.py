import pandas as pd
import numpy as np
import random
import string
from datetime import datetime

# Load the data files
twitter_df = pd.read_csv('tweeter-data.csv')
reddit_df = pd.read_csv('reddit_progress_110.csv')

print(f"Twitter data: {len(twitter_df)} rows")
print(f"Reddit data: {len(reddit_df)} rows")

# Function to generate random strings
def generate_random_string(length=10):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_random_url():
    return f"https://twitter.com/user/{generate_random_string(8)}/status/{random.randint(1000000000000000000, 9999999999999999999)}"

def generate_random_title():
    templates = [
        "Tweet about {topic}",
        "User shares thoughts on {topic}",
        "Discussion: {topic}",
        "Thoughts on {topic}",
        "Opinion about {topic}"
    ]
    topics = ["technology", "life", "work", "sports", "entertainment", "food", "travel", "news", "weather", "business"]
    return random.choice(templates).format(topic=random.choice(topics))

# Convert Twitter data to Reddit structure
twitter_converted = []

for index, row in twitter_df.iterrows():
    # Generate random data for Reddit-like structure
    converted_row = {
        'id': f'tw_{row["id"]}',  # Prefix with 'tw_' to distinguish from Reddit IDs
        'title': generate_random_title(),
        'text': row['tweet'],  # Use the actual tweet text
        'subreddit': random.choice(['twitter', 'tweets', 'socialmedia', 'thoughts', 'general']),
        'timestamp': random.uniform(1609459200, 1704067200),  # Random timestamp between 2021-2024
        'type': random.choice(['hot', 'new', 'top', 'rising']),
        'keyword': random.choice(['battery', 'service', 'performance', 'price', 'design', 'durability', 'support']),
        'comments': '[]',  # Empty comments list
        'score': random.randint(1, 1000),
        'num_comments': random.randint(0, 50),
        'url': generate_random_url()
    }
    twitter_converted.append(converted_row)

# Convert to DataFrame
twitter_reddit_format = pd.DataFrame(twitter_converted)

# Combine Reddit and converted Twitter data
combined_df = pd.concat([reddit_df, twitter_reddit_format], ignore_index=True)

# Save the merged dataset
output_file = 'merged_reddit_twitter_data.csv'
combined_df.to_csv(output_file, index=False)

print(f"\nMerged dataset created: {output_file}")
print(f"Total rows in merged dataset: {len(combined_df)}")
print(f"Reddit rows: {len(reddit_df)}")
print(f"Twitter rows: {len(twitter_reddit_format)}")

# Display sample of merged data
print("\nSample of merged data:")
print("Reddit sample:")
print(combined_df.head(2)[['id', 'title', 'text', 'subreddit']].to_string())
print("\nTwitter sample:")
print(combined_df.tail(2)[['id', 'title', 'text', 'subreddit']].to_string())

# Verify structure matches
print(f"\nColumn structure verification:")
print(f"Original Reddit columns: {list(reddit_df.columns)}")
print(f"Merged data columns: {list(combined_df.columns)}")
print(f"Columns match: {list(reddit_df.columns) == list(combined_df.columns)}")