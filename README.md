Sentiment Analysis Project

This project is a real-time brand perception analysis system that collects data from Reddit and Twitter (X), performs sentiment analysis using BERT and RoBERTa models on various aspects (e.g., battery, camera, performance), and provides APIs for inference, statistics, and a dashboard for visualization.

Features

Real-time data collection from Reddit and Twitter
Aspect-based sentiment analysis using fine-tuned BERT and RoBERTa models
APIs for inference, stats, and data fetching
Streamlit dashboard for visualizing brand sentiment reports
Support for brands like Apple, Samsung, Tesla, Google
Smart neutral-to-negative sentiment correction for pain points

Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd final_submission
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   - On Windows: `.\venv\Scripts\activate`
   - On macOS/Linux: `source venv/bin/activate`

4. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

5. Set up environment variables for Reddit and Twitter APIs (create a `.env` file with credentials).

 Usage

 Starting the Services

To run the full system, start the following services in separate terminals:

1. **Inference API** (api_backend.py):
   ```bash
   python api_backend.py
   ```
   This provides endpoints for brand sentiment reports.

2. **Twitter Fetcher** (twitter_fetcher.py):
   ```bash
   python twitter_fetcher.py
   ```
   To start fetching: Hit the start endpoint (check the code for the URL).
   To stop fetching: Hit the stop endpoint.

3. **Reddit Fetcher** (src_code/reddit_collection.py):
   ```bash
   python src_code/reddit_collection.py
   ```
   To start fetching: Hit the start endpoint.
   To stop fetching: Hit the stop endpoint.

4. **Stats API** (stats_api.py):
   ```bash
   uvicorn stats_api:app --host 0.0.0.0 --port 8004 --reload
   ```
   Provides statistical endpoints for brand analysis.

5. **Dashboard** (dashboard_fixed.py):
   ```bash
   streamlit run dashboard_fixed.py
   ```
   Opens the Streamlit dashboard at http://localhost:8501.

 API Endpoints

Stats API** (http://localhost:8004):
  `GET /api/apple` Apple brand report
  `GET /api/samsung` Samsung brand report
  `GET /api/tesla` Tesla brand report
  `GET /api/google` Google brand report
  `GET /` API status

Inference API(check api_backend.py for port, likely 8000 or similar):
Endpoints for sentiment inference on text data.

Project Structure

```
final_submission/
├── api_backend.py              # Inference API for sentiment analysis
├── stats_api.py                # Stats API with brand reports
├── fetcher_api.py              # General fetcher API
├── twitter_fetcher.py          # Twitter data collection
├── dashboard_fixed.py          # Streamlit dashboard
├── requirements.txt            # Python dependencies
├── readme.txt                  # Original instructions
├── data/                       # Collected and processed data
│   ├── bert_inference_results*.csv
│   ├── roberta_inference_output/
│   ├── textblob_output/
│   ├── vader_output/
│   └── ...
├── models/                     # Fine-tuned models
│   ├── bert_finetuned_model_optimized/
│   └── roberta_finetuned_model_optimized/
├── notebooks/                  # Jupyter notebooks for training/inference
│   ├── Model_inference.ipynb
│   └── Model_training.ipynb
└── src_code/                   # Source code
    ├── bert_inference.py
    ├── roberta_inference.py
    ├── reddit_collection.py
    ├── create_simple_combined_data.py
    ├── merge_twitter_reddit.py
    └── ...
```

Data Collection

Reddit: Collects posts from subreddits like r/apple, r/teslamotors, etc., based on keywords and post types (hot, new, top, search).
Twitter: Fetches tweets related to brands and aspects.
Data is stored in SQLite database (`reddit_sentiment_realtime.db`) for real-time analysis.

Model Inference

Uses BERT and RoBERTa models for aspect-based sentiment analysis.
Supports 27 aspects: battery, camera, performance, display, etc.
Includes smart correction to convert neutral sentiments to negative for pain points.

Requirements

See `requirements.txt` for the full list. Key packages include:
fastapi, uvicorn (APIs)
streamlit (dashboard)
transformers, torch (models)
praw (Reddit API)
tweepy (Twitter API, assumed)
pandas, numpy (data processing)
altair, plotly (visualization)

Environment Variables

Create a `.env` file with:
```
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=your_user_agent
REDDIT_USERNAME=your_username
REDDIT_PASSWORD=your_password
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
 Add other Twitter credentials as needed
```

Contributing

1. Fork the repository.
2. Create a feature branch.
3. Make changes and test.
4. Submit a pull request.

License

This project is for my educational project.

Troubleshooting

Ensure all environment variables are set.
Check API rate limits for Reddit/Twitter.
If models fail to load, verify model paths in `models/` directory.

For dashboard issues, ensure Streamlit is installed and ports are free.




Project Log 
This is a short log. It lists the main steps, the problems I had.
1. Data collection
I collected Reddit posts using reddit_collection.py. I searched subreddits
apple, teslamotors, technology, and android for keywords battery, service,
performance, price, design, durability, support.
I added a rate limiter and random delays so I would not hit Reddit limits. I
saved progress files like reddit_progress_*.csv and final
reddit_full_data.csv.
2. Data merge
I merged Reddit and Twitter data using create_simple_combined_data.py
and merge_twitter_reddit.py.
Twitter ids were prefixed with tw_ to avoid duplicate ids.
3. Verification and cleaning
I ran step2.4.py to remove duplicates, filter to English, and drop very short
posts. After cleaning I had about 2,366 rows saved in verified_data.csv.
4. Text preprocessing
I ran step2.5.py to remove urls, lowercase, tokenize, lemmatize, and drop
short words and stop words.
The cleaned data is preprocessed_data.csv.
5. Aspect labeling
1
Project Log
I used step2.6.py and OpenAI GPT 4o mini to extract up to five aspects and
a sentiment for each.
I limited text to 200 characters and used a short prompt to control cost. I
processed in small batches and saved the batch files like
labeled_batch_50_rows.csv and final labeled_data_openai.csv.
Problems in labeling
The API sometimes returned malformed JSON or included markdown fences.
I tried to fix these responses automatically by stripping fences and closing
braces, and I saved partial results when needed.
I also hit rate limits sometimes. I added retry logic and small sleeps to handle
that.
6. EDA outputs
I used step3.0.py to produce aspect frequency charts, sentiment
distribution, and a word cloud. Files: fig_aspect_frequencies.png,
fig_sentiment_distribution.png, fig_word_cloud.png,
eda_stats.csv.
7. Model training
I fine tuned BERT and RoBERTa. The training used learning rate 2e-5, batch
size 16, and seven epochs.
Model files are in bert_finetuned_model_optimized/ and
roberta_finetuned_model_optimized/.
8. Inference and evaluation
I ran inference and saved CSVs like bert_inference_results.csv and
roberta_inference_output/roberta_inference_results.csv.
I created confusion matrices for each model and a performance summary in
model_performance_summary.csv.
9. Environment problems I faced
2
Project Log
On Windows the PyTorch import failed with a missing DLL error and
suggested installing the Microsoft Visual C++ redistributable. This was a
system level issue and stopped me from running PyTorch until the
redistributable is installed or the code runs in WSL or Linux.
10. How I made work safe
I saved progress often. I used small batches and manual checks before
processing everything. I kept a clear list of output files for evidence in the
viva.
Files to show as proof in viva
reddit_full_data.csv, tweeter-data.csv, reddit_progress_*.csv
verified_data.csv, preprocessed_data.csv
labeled_data_openai.csv, labeled_batch_50_rows.csv
fig_aspect_frequencies.png, fig_sentiment_distribution.png,
fig_word_cloud.png, eda_stats.csv
bert_finetuned_model_optimized/,
roberta_finetuned_model_optimized/, bert_inference_results.csv,
roberta_inference_output/roberta_inference_results.csv,
model_performance_summary.csv
