you have to start inference api , stats api , reddit and twitter fetcher api and teh dashboard

first install all the python packages in requirements doc 
pip install requirements.txt


then run 
.\venv\Scripts\activate


for starting api backend youll need to run 
run python .inference_api.py



for twitter run
python .\twitter_fetcher.py

for reddit run
python .\reddit_fetcher.py

when you have run the twitter and reddit fetcher api hit the start end point to start fetching and when you want to stop hit the stop endpoint


for stats api run 
uvicorn stats_api:app --host 0.0.0.0 --port 8004 --reload


after you have run these run teh dashboard with the command
streamlit run dashboard.py