import pandas as pd
import os
import time
from dotenv import load_dotenv
from openai import OpenAI
import json

# Load environment variables (store your API key in a .env file as OPENAI_API_KEY)
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Function to label text using OpenAI GPT-4o-mini API (cost-optimized)
def label_text(text):
    # Truncate text to reduce input tokens and costs
    text = text[:200] if len(text) > 200 else text
    
    # Ultra-concise prompt to minimize input tokens
    prompt = f"Text: \"{text}\"\nExtract max 5 product aspects + sentiments as JSON: {{\"aspects\": [\"aspect1\"], \"sentiments\": {{\"aspect1\": \"positive\"}}}}"
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Cheapest GPT-4 model
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150,  # Reduced token limit to minimize costs
            temperature=0.0  # Deterministic
        )
        result_str = response.choices[0].message.content.strip()
        # Remove markdown if present
        if result_str.startswith("```json"):
            result_str = result_str[7:].split("```")[0].strip()
        elif result_str.startswith("```"):
            result_str = result_str[3:].split("```")[0].strip()
        return json.loads(result_str)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON response (truncated at {len(result_str)} chars): {result_str[:200]}... Error: {e}")
        # Try to fix common JSON issues
        if result_str.count('"aspects"') > 0 and result_str.count('"sentiments"') > 0:
            # Try to close incomplete JSON
            if not result_str.endswith('}'):
                result_str += '}'
            if result_str.count('{') > result_str.count('}'):
                result_str += '}'
            try:
                return json.loads(result_str)
            except:
                pass
        return {"aspects": [], "sentiments": {}}
    except Exception as e:
        if "rate limit" in str(e).lower() or "429" in str(e):
            print(f"Rate limit exceeded: {e}. Waiting 60 seconds...")
            time.sleep(60)
            return label_text(text)
        else:
            print(f"Error: {e}. Returning empty.")
            return {"aspects": [], "sentiments": {}}

# Load data
file_path = 'preprocessed_data.csv'  # Replace with your file path
df = pd.read_csv(file_path)

# Initialize aspect and sentiment columns if they don't exist
if 'aspect' not in df.columns:
    df['aspect'] = None
if 'sentiment' not in df.columns:
    df['sentiment'] = None

# Process data in small batches to control costs
batch_size = 50  # Process in small batches to monitor costs
total_rows = len(df)
print(f"Total rows to process: {total_rows}")
print(f"Estimated cost for {total_rows} rows: ~${(total_rows * 0.003):.2f} (rough estimate)")

# Ask for confirmation before processing
user_input = input(f"Continue with processing {batch_size} rows? (y/n): ")
if user_input.lower() != 'y':
    print("Processing cancelled.")
    exit()

# Process first batch only
batch_df = df.head(batch_size).copy()
print(f"Processing first {batch_size} rows...")

processed_count = 0
for index, row in batch_df.iterrows():
    if processed_count % 10 == 0:
        print(f"Processed {processed_count}/{batch_size} rows...")
    
    result = label_text(row['text'])
    batch_df.loc[index, 'aspect'] = str(result['aspects'])
    batch_df.loc[index, 'sentiment'] = str(result['sentiments'])
    processed_count += 1
    
    # Add small delay to avoid rate limits
    time.sleep(0.5)

# Save current batch results
batch_filename = f'labeled_batch_{batch_size}_rows.csv'
batch_df.to_csv(batch_filename, index=False)
print(f"First {batch_size} rows saved to {batch_filename}")

print("\nCost Optimization Features Added:")
print("✓ Text truncated to 200 chars max (reduces input tokens)")
print("✓ Prompt shortened significantly (reduces input tokens)")
print("✓ Max tokens reduced to 150 (reduces output costs)")
print("✓ Limited to 5 aspects max (controls response size)")
print("✓ Batch processing with cost monitoring")
print(f"✓ Processing only {batch_size} rows at a time")

print(f"\nEstimated cost per row: ~$0.002-0.004")
print(f"Estimated cost for {batch_size} rows: ~${batch_size * 0.003:.2f}")
print(f"To process all {total_rows} rows in batches, run this script multiple times")
print(f"or modify batch_size and uncomment the full processing loop below.")

# Uncomment the lines below to process all data (USE WITH CAUTION - MONITOR COSTS!)
"""
print("\\nProcessing remaining data...")
for i in range(batch_size, len(df), batch_size):
    batch_end = min(i + batch_size, len(df))
    print(f"Processing rows {i} to {batch_end-1}...")
    
    for idx in range(i, batch_end):
        if idx < len(df):
            result = label_text(df.iloc[idx]['text'])
            df.loc[df.index[idx], 'aspect'] = str(result['aspects'])
            df.loc[df.index[idx], 'sentiment'] = str(result['sentiments'])
        
        if (idx - i) % 10 == 0:
            print(f"  Processed {idx - i + 1} of {batch_end - i} in current batch")
    
    # Save progress after each batch
    df.to_csv('labeled_data_progressive.csv', index=False)
    print(f"Progress saved after batch ending at row {batch_end-1}")
"""

print("\nSample of labeled data from first batch:")
print(batch_df[['id', 'text', 'aspect', 'sentiment']].head())