import random
import pandas as pd
from datetime import datetime, timedelta

# ============================================================
# CONFIG
# ============================================================

N_POSTS = 5000
BRAND = "Zomato"

random.seed(42)

# Start time
START_TIME = datetime(2026, 8, 22, 8, 0, 0)

# ============================================================
# POST TEMPLATES
# ============================================================

positive_posts = [
    "Zomato delivered my order way earlier than expected.",
    "Really happy with my Zomato experience today.",
    "The food arrived hot and fresh.",
    "Great delivery service from Zomato today.",
    "Zomato support solved my issue quickly.",
    "Ordered through Zomato and everything went smoothly.",
    "The delivery partner was very polite and helpful.",
    "Really good experience with Zomato today.",
    "Food was excellent and arrived on time.",
    "Zomato made ordering food super convenient.",
    "Loved the food I ordered through Zomato.",
    "Fast delivery and great food.",
]

neutral_posts = [
    "Placed an order through Zomato for dinner.",
    "Checking the Zomato app for nearby restaurants.",
    "Zomato has a lot of restaurants available.",
    "Looking at today's offers on Zomato.",
    "Just ordered food from Zomato.",
    "Comparing restaurant prices on Zomato.",
    "Checking delivery times on Zomato.",
    "Browsing restaurants on Zomato.",
    "Zomato currently shows several offers.",
    "Thinking about ordering dinner through Zomato.",
    "Just opened Zomato to check the menu.",
]

negative_delivery = [
    "My Zomato delivery is extremely late.",
    "The delivery partner has not moved for 30 minutes.",
    "Why is my Zomato order taking so long?",
    "My food still hasn't arrived.",
    "Zomato delivery is delayed again.",
    "My order has been stuck for ages.",
    "The estimated delivery time keeps increasing.",
    "Very frustrating waiting for this Zomato order.",
]

negative_refund = [
    "Zomato still hasn't refunded my money.",
    "Waiting for my Zomato refund for days.",
    "My refund hasn't arrived yet.",
    "Why is Zomato taking so long to process my refund?",
    "Zomato charged me but the refund is missing.",
    "Still waiting for the refund from my cancelled order.",
    "Customer support says my refund is processed but I haven't received it.",
    "This refund delay is ridiculous.",
]

negative_cancel = [
    "Zomato cancelled my order after I waited forever.",
    "Why was my order cancelled after 40 minutes?",
    "Zomato cancelled my order without any explanation.",
    "Order got cancelled and now I have to wait for a refund.",
    "My Zomato order was cancelled at the last minute.",
    "Restaurant accepted the order and Zomato cancelled it later.",
]

negative_support = [
    "Zomato customer support is completely useless.",
    "I keep getting automated replies from Zomato support.",
    "Nobody from Zomato support is helping me.",
    "Zomato support has not responded to my complaint.",
    "Trying to contact Zomato support is a nightmare.",
    "The support team keeps closing my complaint.",
]

negative_food = [
    "The food arrived cold.",
    "Very disappointed with the food quality.",
    "The food looked nothing like the restaurant photos.",
    "My order arrived damaged and cold.",
    "The quality of the food was terrible.",
    "Not happy with what I received.",
]

negative_pricing = [
    "Zomato is charging way too many extra fees.",
    "The delivery fee is ridiculous.",
    "Why are the platform charges so high?",
    "Zomato prices are getting unreasonable.",
    "There are too many hidden charges on the bill.",
]

# ============================================================
# SOURCES
# ============================================================

sources = [
    "Twitter",
    "Reddit",
    "Instagram",
    "Facebook",
    "LinkedIn"
]

# ============================================================
# TOPICS
# ============================================================

negative_topics = {
    "delivery": negative_delivery,
    "refund": negative_refund,
    "cancellation": negative_cancel,
    "support": negative_support,
    "food_quality": negative_food,
    "pricing": negative_pricing
}

# ============================================================
# HELPERS
# ============================================================

def random_timestamp(start, end):
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)


def make_post(post_number, timestamp, text, sentiment, topic):
    return {
        "Post_ID": f"POST_{post_number:05d}",
        "Timestamp": timestamp,
        "Platform": random.choice(sources),
        "Brand": BRAND,
        "Text": text,
        "Topic": topic,
        "True_Sentiment": sentiment
    }


# ============================================================
# GENERATE DATA
# ============================================================

rows = []

# We split the timeline into:
#
# 08:00 - 13:00 -> normal activity
# 13:00 - 14:00 -> early warning
# 14:00 - 15:00 -> major crisis
# 15:00 - 16:00 -> declining crisis
# 16:00 - 18:00 -> recovery

phases = [
    {
        "name": "normal",
        "start": datetime(2026, 8, 22, 8, 0),
        "end": datetime(2026, 8, 22, 13, 0),
        "count": 2200
    },
    {
        "name": "warning",
        "start": datetime(2026, 8, 22, 13, 0),
        "end": datetime(2026, 8, 22, 14, 0),
        "count": 700
    },
    {
        "name": "crisis",
        "start": datetime(2026, 8, 22, 14, 0),
        "end": datetime(2026, 8, 22, 15, 0),
        "count": 1000
    },
    {
        "name": "decline",
        "start": datetime(2026, 8, 22, 15, 0),
        "end": datetime(2026, 8, 22, 16, 0),
        "count": 600
    },
    {
        "name": "recovery",
        "start": datetime(2026, 8, 22, 16, 0),
        "end": datetime(2026, 8, 22, 18, 0),
        "count": 500
    }
]

post_id = 1

for phase in phases:

    for _ in range(phase["count"]):

        timestamp = random_timestamp(
            phase["start"],
            phase["end"]
        )

        # ----------------------------------------------------
        # NORMAL
        # ----------------------------------------------------
        if phase["name"] == "normal":

            r = random.random()

            if r < 0.55:
                text = random.choice(positive_posts)
                sentiment = "Positive"
                topic = "general"

            elif r < 0.90:
                text = random.choice(neutral_posts)
                sentiment = "Neutral"
                topic = "general"

            else:
                topic = random.choice(list(negative_topics.keys()))
                text = random.choice(negative_topics[topic])
                sentiment = "Negative"

        # ----------------------------------------------------
        # WARNING
        # ----------------------------------------------------
        elif phase["name"] == "warning":

            r = random.random()

            if r < 0.35:
                text = random.choice(positive_posts)
                sentiment = "Positive"
                topic = "general"

            elif r < 0.55:
                text = random.choice(neutral_posts)
                sentiment = "Neutral"
                topic = "general"

            else:
                # Refund + delivery dominate the warning period
                topic = random.choices(
                    ["refund", "delivery", "cancellation", "support"],
                    weights=[40, 35, 15, 10]
                )[0]

                text = random.choice(negative_topics[topic])
                sentiment = "Negative"

        # ----------------------------------------------------
        # CRISIS
        # ----------------------------------------------------
        elif phase["name"] == "crisis":

            r = random.random()

            if r < 0.08:
                text = random.choice(positive_posts)
                sentiment = "Positive"
                topic = "general"

            elif r < 0.17:
                text = random.choice(neutral_posts)
                sentiment = "Neutral"
                topic = "general"

            else:
                topic = random.choices(
                    ["refund", "delivery", "cancellation", "support"],
                    weights=[45, 30, 15, 10]
                )[0]

                text = random.choice(negative_topics[topic])
                sentiment = "Negative"

        # ----------------------------------------------------
        # DECLINE
        # ----------------------------------------------------
        elif phase["name"] == "decline":

            r = random.random()

            if r < 0.20:
                text = random.choice(positive_posts)
                sentiment = "Positive"
                topic = "general"

            elif r < 0.50:
                text = random.choice(neutral_posts)
                sentiment = "Neutral"
                topic = "general"

            else:
                topic = random.choice(
                    ["refund", "delivery", "cancellation", "support"]
                )

                text = random.choice(negative_topics[topic])
                sentiment = "Negative"

        # ----------------------------------------------------
        # RECOVERY
        # ----------------------------------------------------
        else:

            r = random.random()

            if r < 0.45:
                text = random.choice(positive_posts)
                sentiment = "Positive"
                topic = "general"

            elif r < 0.85:
                text = random.choice(neutral_posts)
                sentiment = "Neutral"
                topic = "general"

            else:
                topic = random.choice(list(negative_topics.keys()))
                text = random.choice(negative_topics[topic])
                sentiment = "Negative"

        rows.append(
            make_post(
                post_id,
                timestamp,
                text,
                sentiment,
                topic
            )
        )

        post_id += 1


# ============================================================
# DATAFRAME
# ============================================================

df = pd.DataFrame(rows)

# Sort by time
df = df.sort_values("Timestamp").reset_index(drop=True)

# Re-number IDs after sorting
df["Post_ID"] = [
    f"POST_{i:05d}"
    for i in range(1, len(df) + 1)
]

# ============================================================
# SAVE
# ============================================================

output_file = "zomato_social_dataset.csv"

df.to_csv(
    output_file,
    index=False
)

print("=" * 60)
print("DATASET CREATED")
print("=" * 60)

print(f"Rows: {len(df)}")
print(f"File: {output_file}")

print("\nSentiment distribution:")
print(df["True_Sentiment"].value_counts())

print("\nPlatform distribution:")
print(df["Platform"].value_counts())

print("\nTopic distribution:")
print(df["Topic"].value_counts())

print("\nTime range:")
print(df["Timestamp"].min())
print(df["Timestamp"].max())

print("\nFirst 10 rows:")
print(df.head(10))