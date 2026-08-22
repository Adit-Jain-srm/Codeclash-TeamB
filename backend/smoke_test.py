"""End-to-end smoke test using FastAPI's in-process TestClient (no network)."""
import os
from starlette.testclient import TestClient

# fresh db
db_path = os.path.join(os.path.dirname(__file__), "sentiment.db")
if os.path.exists(db_path):
    os.remove(db_path)

import main


def run(c):
    print("keywords seed:", c.get("/api/keywords").json())
    r = c.post("/api/ingest/mock", json={"brand": "nimbuspay", "hours": 6}).json()
    print("mock ingest:", r)

    d = c.get("/api/dashboard").json()
    print("total:", d["total_mentions"], "breakdown:", d["sentiment_breakdown"], "neg_ratio:", d["negative_ratio"])
    print("top neg topics:", [t["term"] for t in d["trending_negative_topics"]])

    t = c.get("/api/trends").json()
    print("buckets:", len(t["series"]), "spikes:", len(t["spikes"]))

    inc = c.get("/api/incidents").json()["incidents"]
    print("incidents:", len(inc))
    if inc:
        top = inc[0]
        print("  top severity:", top["severity_score"], top["priority"], "factors:", top["factors"])
        print("  topics:", [x["term"] for x in top["topics"][:5]])
        cm = c.post(
            f"/api/incidents/{top['id']}/comments",
            json={"author": "Asha", "body": "Paging on-call, investigating outage.", "kind": "action_note"},
        ).json()
        print("  comment added:", cm["author"], "-", cm["kind"])

    kf = c.post("/api/ingest", json=[
        {"text": "irrelevant post about weather", "source": "Twitter"},
        {"text": "nimbuspay is down again", "source": "Twitter"},
    ]).json()
    print("keyword filter test:", kf)

    a = c.post("/api/analyze", json={"text": "total outage, refund now, this is a scam!!"}).json()
    print("analyze:", a["label"], a["confidence"], [e["token"] for e in a["explanation"]])
    print("ALL OK")


if __name__ == "__main__":
    with TestClient(main.app) as client:
        run(client)
