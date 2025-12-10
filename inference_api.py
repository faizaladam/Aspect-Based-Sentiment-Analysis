from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import pandas as pd
from typing import List, Dict, Optional
import re
from pathlib import Path
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Load paths from environment variables with defaults
ASPECTS_CSV_PATH = os.environ.get('ASPECTS_CSV_PATH', 'data/eda_aspect_statistics.csv')
BERT_MODEL_PATH = os.environ.get('BERT_MODEL_PATH', 'models/bert_finetuned_model_optimized')
ROBERTA_MODEL_PATH = os.environ.get('ROBERTA_MODEL_PATH', 'models/roberta_finetuned_model_optimized')

# Initialize FastAPI app
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load models and aspects on startup"""
    print("Loading trained aspects...")
    load_trained_aspects()
    
    print("Loading trained models...")
    load_models()
    
    print("API ready!")
    yield

app = FastAPI(title="Aspect-Based Sentiment Analysis API", version="1.0.0", lifespan=lifespan)

# Global variables to store models and aspects
bert_model = None
bert_tokenizer = None
roberta_model = None
roberta_tokenizer = None
trained_aspects = []

class QueryRequest(BaseModel):
    text: str
    model_choice: str = "roberta"  # "bert" or "roberta"
    
class AspectPrediction(BaseModel):
    aspect: str
    sentiment: str
    confidence: float

class PredictionResponse(BaseModel):
    query: str
    found_aspects: List[str]
    predictions: List[AspectPrediction]
    model_used: str

def load_trained_aspects():
    """Load the aspects that models were trained on from EDA stats"""
    global trained_aspects
    try:
        # Load aspects from your EDA statistics
        aspects_df = pd.read_csv(ASPECTS_CSV_PATH)
        trained_aspects = aspects_df['Aspect'].tolist()
        print(f"Loaded {len(trained_aspects)} trained aspects")
        return True
    except Exception as e:
        print(f"Error loading aspects: {e}")
        # Fallback to common aspects from your project
        trained_aspects = [
            "battery", "battery life", "performance", "design", "price", 
            "camera", "charging", "compatibility", "portability", "size",
            "weight", "durability", "support", "service", "quality"
        ]
        return False

def load_models():
    """Load the trained BERT and RoBERTa models"""
    global bert_model, bert_tokenizer, roberta_model, roberta_tokenizer
    
    try:
        # Load BERT model
        bert_path = BERT_MODEL_PATH
        if Path(bert_path).exists():
            bert_tokenizer = AutoTokenizer.from_pretrained(bert_path)
            bert_model = AutoModelForSequenceClassification.from_pretrained(bert_path)
            bert_model.eval()
            print("BERT model loaded successfully")
        else:
            print(f"BERT model not found at {bert_path}")
            
        # Load RoBERTa model  
        roberta_path = ROBERTA_MODEL_PATH
        if Path(roberta_path).exists():
            roberta_tokenizer = AutoTokenizer.from_pretrained(roberta_path)
            roberta_model = AutoModelForSequenceClassification.from_pretrained(roberta_path)
            roberta_model.eval()
            print("RoBERTa model loaded successfully")
        else:
            print(f"RoBERTa model not found at {roberta_path}")
            
        return True
    except Exception as e:
        print(f"Error loading models: {e}")
        return False

def find_aspects_in_text(text: str) -> List[str]:
    """Find trained aspects mentioned in the input text"""
    text_lower = text.lower()
    found_aspects = []
    
    for aspect in trained_aspects:
        aspect_lower = aspect.lower()
        # Check if aspect appears as whole word(s) in text
        if re.search(r'\b' + re.escape(aspect_lower) + r'\b', text_lower):
            found_aspects.append(aspect)
    
    return found_aspects

def predict_sentiment(text: str, aspect: str, model_choice: str) -> Dict:
    """Predict sentiment for text-aspect pair using selected model"""
    
    # Select model and tokenizer
    if model_choice.lower() == "bert":
        model, tokenizer = bert_model, bert_tokenizer
    else:
        model, tokenizer = roberta_model, roberta_tokenizer
    
    if model is None or tokenizer is None:
        raise HTTPException(status_code=500, detail=f"{model_choice} model not loaded")
    
    # Prepare input text (text + aspect context)
    input_text = f"{text} [SEP] {aspect}"
    
    # Tokenize and predict
    inputs = tokenizer(input_text, return_tensors="pt", truncation=True, max_length=512)
    
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        probabilities = torch.softmax(logits, dim=-1)
        predicted_class = torch.argmax(probabilities, dim=-1).item()
        confidence = probabilities[0][predicted_class].item()
    
    # Map class index to sentiment label
    # Assuming: 0=negative, 1=neutral, 2=positive (adjust based on your training)
    sentiment_map = {0: "negative", 1: "neutral", 2: "positive"}
    sentiment = sentiment_map.get(predicted_class, "unknown")
    
    return {
        "sentiment": sentiment,
        "confidence": confidence
    }

@app.get("/")
async def root():
    return {
        "message": "Aspect-Based Sentiment Analysis API", 
        "models": ["bert", "roberta"],
        "total_aspects": len(trained_aspects)
    }

@app.get("/aspects")
async def get_aspects():
    """Get list of all trained aspects"""
    return {"aspects": trained_aspects, "count": len(trained_aspects)}

@app.post("/predict", response_model=PredictionResponse)
async def predict(request: QueryRequest):
    """
    Main prediction endpoint:
    1. Find aspects in the query text
    2. Predict sentiment for each found aspect using selected model
    """
    
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    # Find aspects in the input text
    found_aspects = find_aspects_in_text(request.text)
    
    if not found_aspects:
        return PredictionResponse(
            query=request.text,
            found_aspects=[],
            predictions=[],
            model_used=request.model_choice
        )
    
    # Get predictions for each found aspect
    predictions = []
    for aspect in found_aspects:
        try:
            result = predict_sentiment(request.text, aspect, request.model_choice)
            predictions.append(AspectPrediction(
                aspect=aspect,
                sentiment=result["sentiment"],
                confidence=result["confidence"]
            ))
        except Exception as e:
            print(f"Error predicting for aspect '{aspect}': {e}")
            # Add failed prediction with error info
            predictions.append(AspectPrediction(
                aspect=aspect,
                sentiment="error",
                confidence=0.0
            ))
    
    return PredictionResponse(
        query=request.text,
        found_aspects=found_aspects,
        predictions=predictions,
        model_used=request.model_choice
    )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "bert_loaded": bert_model is not None,
        "roberta_loaded": roberta_model is not None,
        "aspects_loaded": len(trained_aspects) > 0
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)