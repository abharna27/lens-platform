import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[1]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from transformers import pipeline

from app.core.db import SessionLocal
from app.core.models import Document

print("Loading FinBERT model (this happens once, on startup)...")
classifier = pipeline("sentiment-analysis", model="ProsusAI/finbert")


def score_pending_documents(db):
    pending = db.query(Document).filter(Document.sentiment_score.is_(None)).limit(50).all()

    if not pending:
        print("No pending documents to score.")
        return

    for doc in pending:
        result = classifier(doc.title[:512])[0]  # truncate to the model's max input length
        doc.sentiment_label = result["label"]
        doc.sentiment_score = result["score"] if result["label"] == "positive" else -result["score"]

    db.commit()
    print(f"Scored {len(pending)} documents.")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        score_pending_documents(db)
    finally:
        db.close()
