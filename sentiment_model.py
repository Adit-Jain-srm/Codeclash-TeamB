from transformers import pipeline


# Load pretrained social-media sentiment model
print("Loading sentiment model...")

sentiment_model = pipeline(
    "sentiment-analysis",
    model="cardiffnlp/twitter-roberta-base-sentiment-latest"
)

print("Model loaded successfully!\n")


while True:
    text = input("Enter a social media post (or type 'exit'): ")

    if text.lower() == "exit":
        break

    if not text.strip():
        print("Please enter some text.\n")
        continue

    result = sentiment_model(text)[0]

    print("\nPrediction")
    print("--------------------")
    print(f"Sentiment  : {result['label']}")
    print(f"Confidence : {result['score']:.2%}")
    print("--------------------\n")