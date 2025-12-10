import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
from collections import Counter

# Load labeled data
file_path = 'labeled_data_openai.csv'  # Adjust to your file path
df = pd.read_csv(file_path)

# Step 1: Compute statistics
# Flatten aspect lists for counting
all_aspects = [aspect for sublist in df['aspect'].apply(eval) for aspect in sublist]
aspect_counts = Counter(all_aspects)
print("Aspect Counts:", aspect_counts)

# Flatten sentiment dictionaries for counting
all_sentiments = []
for sent_dict in df['sentiment'].apply(eval).values:
    all_sentiments.extend(sent_dict.values())
sentiment_counts = Counter(all_sentiments)
print("\nSentiment Distribution:", sentiment_counts)

# Text length stats (add text_length if not present)
if 'text_length' not in df.columns:
    df['text_length'] = df['text'].str.len()
print("\nText Length Stats:")
print(df['text_length'].describe())

# Step 2: Visualizations
# Bar chart for aspect frequencies
plt.figure(figsize=(10, 6))
sns.barplot(x=list(aspect_counts.values()), y=list(aspect_counts.keys()))
plt.title('Aspect Frequencies')
plt.xlabel('Count')
plt.ylabel('Aspect')
plt.savefig('aspect_frequencies.png')
plt.close()

# Pie chart for sentiment distribution
plt.figure(figsize=(8, 8))
plt.pie(sentiment_counts.values(), labels=sentiment_counts.keys(), autopct='%1.1f%%')
plt.title('Sentiment Distribution')
plt.savefig('sentiment_distribution.png')
plt.close()

# Word cloud for processed_text
wordcloud = WordCloud(width=800, height=400, background_color='white').generate(' '.join(df['processed_text']))
plt.figure(figsize=(10, 5))
plt.imshow(wordcloud, interpolation='bilinear')
plt.axis('off')
plt.title('Word Cloud of Processed Text')
plt.savefig('wordcloud.png')
plt.close()

# Save stats to CSV
stats = pd.DataFrame({
    'Aspect': list(aspect_counts.keys()),
    'Count': list(aspect_counts.values())
})
stats.to_csv('eda_stats.csv', index=False)
print("\nEDA stats saved to 'eda_stats.csv'")
print("Visualizations saved as 'aspect_frequencies.png', 'sentiment_distribution.png', 'wordcloud.png'")