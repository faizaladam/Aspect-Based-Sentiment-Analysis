import pandas as pd

# Load the data files
print("Loading data files...")
twitter_df = pd.read_csv('tweeter-data.csv')
reddit_df = pd.read_csv('reddit_progress_110.csv')

print(f"Twitter data: {len(twitter_df)} rows")
print(f"Reddit data: {len(reddit_df)} rows")

# Create simplified Twitter dataset with id and text columns
twitter_simplified = pd.DataFrame({
    'id': 'tw_' + twitter_df['id'].astype(str),  # Prefix with 'tw_' to distinguish from Reddit
    'text': twitter_df['tweet']
})

# Create simplified Reddit dataset with id and text columns  
reddit_simplified = pd.DataFrame({
    'id': reddit_df['id'],
    'text': reddit_df['text']
})

# Combine both datasets
combined_df = pd.concat([reddit_simplified, twitter_simplified], ignore_index=True)

# Remove any rows with missing text
combined_df = combined_df.dropna(subset=['text'])

# Save the simplified combined dataset
output_file = 'combined_simple_data.csv'
combined_df.to_csv(output_file, index=False)

print(f"\n✅ Combined dataset created: {output_file}")
print(f"📊 Dataset Statistics:")
print(f"   Total rows: {len(combined_df)}")
print(f"   Reddit rows: {len(reddit_simplified)}")
print(f"   Twitter rows: {len(twitter_simplified)}")

# Display sample data
print(f"\n📋 Sample Data:")
print("Reddit samples:")
print(combined_df[~combined_df['id'].str.startswith('tw_')].head(2)[['id', 'text']].to_string())
print("\nTwitter samples:")
print(combined_df[combined_df['id'].str.startswith('tw_')].head(2)[['id', 'text']].to_string())

# Verify data quality
print(f"\n🔍 Data Quality Check:")
print(f"   Rows with missing text: {combined_df['text'].isnull().sum()}")
print(f"   Average text length: {combined_df['text'].str.len().mean():.1f} characters")
print(f"   Shortest text: {combined_df['text'].str.len().min()} characters")
print(f"   Longest text: {combined_df['text'].str.len().max()} characters")

print(f"\n✨ Ready for processing pipeline:")
print(f"   1. Use '{output_file}' as input for step2.5.py (preprocessing)")
print(f"   2. Then step2.6.py for ABSA labeling")
print(f"   3. Then step3.0.py for EDA analysis")
print(f"   4. Perfect for BERT/RoBERTa model training!")