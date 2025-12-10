
import torch
from transformers import BertTokenizer, BertForSequenceClassification

# Load fine-tuned model and tokenizer
model_path = 'C:\Users\sn417\Desktop\New folder (2)\bert_finetuned_model_optimized'
try:
    tokenizer = BertTokenizer.from_pretrained(model_path)
    model = BertForSequenceClassification.from_pretrained(model_path, num_labels=3)
except Exception as e:
    print(f"Error loading model or tokenizer from '{model_path}': {e}")
    raise

# Set model to evaluation mode
model.eval()

# Inference function
def predict_sentiment(text, aspect, device='cuda' if torch.cuda.is_available() else 'cpu'):
    model.to(device)
    input_text = f"{text} [SEP] {aspect}"
    encoding = tokenizer(
        input_text,
        max_length=128,
        padding='max_length',
        truncation=True,
        return_tensors='pt'
    )
    input_ids = encoding['input_ids'].to(device)
    attention_mask = encoding['attention_mask'].to(device)

    with torch.no_grad():
        outputs = model(input_ids, attention_mask=attention_mask)
    logits = outputs.logits
    pred = torch.argmax(logits, dim=1).item()
    label_map = {2: 'positive', 1: 'neutral', 0: 'negative'}
    return label_map[pred]

# Example usage
if __name__ == "__main__":
    # Example inputs
    test_cases = [
        {
            'text': "I've thought the AirPods Pro 3 were the best wireless earbuds on the market, with great battery life and ANC.",
            'aspect': "battery life"
        },
        {
            'text': "The camera bump is bulky but functional, doesn't bother me much.",
            'aspect': "camera bump"
        },
        {
            'text': "My iPhone 16 overheats when gaming, really disappointed with the performance.",
            'aspect': "performance"
        }
    ]

    # Predict sentiment for examples
    print("Example Predictions:")
    for case in test_cases:
        try:
            sentiment = predict_sentiment(case['text'], case['aspect'])
            print(f"Text: {case['text']}")
            print(f"Aspect: {case['aspect']}")
            print(f"Predicted Sentiment: {sentiment}\n")
        except Exception as e:
            print(f"Error during prediction: {e}\n")

    # Interactive input
    print("Enter your own text and aspect for sentiment prediction (or type 'exit' to quit):")
    while True:
        user_text = input("Enter text: ")
        if user_text.lower() == 'exit':
            break
        user_aspect = input("Enter aspect: ")
        try:
            sentiment = predict_sentiment(user_text, user_aspect)
            print(f"Text: {user_text}")
            print(f"Aspect: {user_aspect}")
            print(f"Predicted Sentiment: {sentiment}\n")
        except Exception as e:
            print(f"Error during prediction: {e}\n")