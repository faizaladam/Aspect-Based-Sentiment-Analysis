# Import necessary libraries
import pandas as pd
from langdetect import detect
import os

# Set up file path (adjust 'your_file.csv' to your actual file name/location)
file_path = 'combined_simple_data.csv'  # Replace with your CSV file path

# Load the CSV into a DataFrame
df = pd.read_csv(file_path)

# Step 1: Check completeness (missing values)
missing_values = df.isnull().sum()
print("Missing Values:\n", missing_values)

# Step 2: Check basic stats
print("\nBasic Statistics:\n", df.describe())

# Step 3: Remove duplicates based on 'id' (unique post identifier)
df_no_duplicates = df.drop_duplicates(subset=['id'])
duplicates_removed = len(df) - len(df_no_duplicates)
print(f"\nDuplicates removed: {duplicates_removed}")
df = df_no_duplicates

# Step 4: Filter for relevance (text length > 20 characters) and English language
def is_english(text):
    try:
        return detect(text) == 'en'
    except:
        return False

# Apply filters
df['text_length'] = df['text'].str.len()
df_filtered = df[(df['text_length'] > 20) & df['text'].apply(is_english)]

# Step 5: Manual relevance check (sample 50 rows for review)
sample_data = df_filtered.sample(n=50 if len(df_filtered) >= 50 else len(df_filtered))
print("\nSample of 50 rows for manual relevance check (review for brand-related content):")
print(sample_data[['id', 'text']])

# Step 6: Summary of verified data
total_rows_initial = len(df)
total_rows_verified = len(df_filtered)
print(f"\nInitial rows: {total_rows_initial}")
print(f"Verified rows after filtering: {total_rows_verified}")
print(f"Columns in verified data: {list(df_filtered.columns)}")

# Optional: Save verified data to new CSV
output_file = 'verified_data.csv'
df_filtered.to_csv(output_file, index=False)
print(f"\nVerified data saved to {output_file}")

# Keep only relevant columns for next steps (simplified structure)
df_filtered = df_filtered[['id', 'text', 'text_length']]

# Display final DataFrame (first few rows)
print("\nFinal Verified Data (sample):")
print(df_filtered.head())