import pandas as pd
import re
import nltk
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
from nltk.corpus import stopwords

# Download NLTK data (run once)
nltk.download('punkt')
nltk.download('punkt_tab')  # Add this line
nltk.download('wordnet')
nltk.download('stopwords')

# Load verified data
file_path = 'verified_data.csv'  # Adjust to your file path
df = pd.read_csv(file_path)

# Step 1: Clean text (remove punctuation, lowercase, remove URLs)
df['processed_text'] = df['text'].str.lower().str.replace(r'[^\w\s]', '', regex=True).str.replace(r'http\S+|www\S+|https\S+', '', regex=True)

# Step 2: Tokenize, lemmatize, and remove stopwords
lemmatizer = WordNetLemmatizer()
stop_words = set(stopwords.words('english'))
df['processed_text'] = df['processed_text'].apply(
    lambda x: ' '.join([lemmatizer.lemmatize(word) for word in word_tokenize(str(x)) if word not in stop_words and len(word) > 2]) if pd.notna(x) else ''
)

# Step 3: Save processed data
output_file = 'preprocessed_data.csv'
df.to_csv(output_file, index=False)
print(f"Preprocessed data saved to {output_file}")

# Display sample
print("\nSample of Preprocessed Data:")
print(df[['id', 'text', 'processed_text']].head())