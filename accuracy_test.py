import pandas as pd
from transformers import pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"
CSV_FILE = "zomato_social_dataset.csv"

print("Loading dataset...")
df = pd.read_csv(CSV_FILE)

print(f"Dataset size: {len(df)}")
print("Loading model...")

classifier = pipeline(
    "sentiment-analysis",
    model=MODEL,
    tokenizer=MODEL,
    device=-1
)

print("Running predictions...")

texts = df["Text"].astype(str).tolist()

results = classifier(
    texts,
    batch_size=32,
    truncation=True,
    max_length=512
)

predictions = []

for result in results:
    label = result["label"].lower()

    if label == "label_0":
        predictions.append("negative")
    elif label == "label_1":
        predictions.append("neutral")
    elif label == "label_2":
        predictions.append("positive")
    else:
        predictions.append(label)

actual = df["True_Sentiment"].str.lower()

accuracy = accuracy_score(actual, predictions)

print("\n" + "=" * 50)
print("SENTIMENT MODEL ACCURACY")
print("=" * 50)
print(f"Accuracy: {accuracy * 100:.2f}%")
print("=" * 50)

print("\nClassification Report:")
print(classification_report(
    actual,
    predictions,
    labels=["negative", "neutral", "positive"]
))

print("\nConfusion Matrix:")
print(confusion_matrix(
    actual,
    predictions,
    labels=["negative", "neutral", "positive"]
))

df["Predicted_Sentiment"] = predictions

df.to_csv("zomato_sentiment_results.csv", index=False)

print("\nResults saved to: zomato_sentiment_results.csv")