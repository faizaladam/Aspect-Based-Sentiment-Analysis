# Sentiment Analysis Project

This project is a real-time brand perception analysis system that collects data from Reddit and Twitter (X), performs sentiment analysis using BERT and RoBERTa models on various aspects (e.g., battery, camera, performance), and provides APIs for inference, statistics, and a dashboard for visualization.

## Features

- Real-time data collection from Reddit and Twitter
- Aspect-based sentiment analysis using fine-tuned BERT and RoBERTa models
- APIs for inference, stats, and data fetching
- Streamlit dashboard for visualizing brand sentiment reports
- Support for brands like Apple, Samsung, Tesla, Google
- Smart neutral-to-negative sentiment correction for pain points

## Installation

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

## Usage

### Starting the Services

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

### API Endpoints

- **Stats API** (http://localhost:8004):
  - `GET /api/apple` - Apple brand report
  - `GET /api/samsung` - Samsung brand report
  - `GET /api/tesla` - Tesla brand report
  - `GET /api/google` - Google brand report
  - `GET /` - API status

- **Inference API** (check api_backend.py for port, likely 8000 or similar):
  - Endpoints for sentiment inference on text data.

## Project Structure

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

## Data Collection

- **Reddit**: Collects posts from subreddits like r/apple, r/teslamotors, etc., based on keywords and post types (hot, new, top, search).
- **Twitter**: Fetches tweets related to brands and aspects.
- Data is stored in SQLite database (`reddit_sentiment_realtime.db`) for real-time analysis.

## Model Inference

- Uses BERT and RoBERTa models for aspect-based sentiment analysis.
- Supports 27 aspects: battery, camera, performance, display, etc.
- Includes smart correction to convert neutral sentiments to negative for pain points.

## Requirements

See `requirements.txt` for the full list. Key packages include:
- fastapi, uvicorn (APIs)
- streamlit (dashboard)
- transformers, torch (models)
- praw (Reddit API)
- tweepy (Twitter API, assumed)
- pandas, numpy (data processing)
- altair, plotly (visualization)

## Environment Variables

Create a `.env` file with:
```
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=your_user_agent
REDDIT_USERNAME=your_username
REDDIT_PASSWORD=your_password
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
# Add other Twitter credentials as needed
```

## Contributing

1. Fork the repository.
2. Create a feature branch.
3. Make changes and test.
4. Submit a pull request.

## License

This project is for educational purposes. Check individual licenses for dependencies.

## Troubleshooting

- Ensure all environment variables are set.
- Check API rate limits for Reddit/Twitter.
- If models fail to load, verify model paths in `models/` directory.
- For dashboard issues, ensure Streamlit is installed and ports are free.