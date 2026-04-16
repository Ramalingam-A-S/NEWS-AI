import logging
import sys
from database.models import SessionLocal
from workers.pipeline import run_pipeline

# Force all logger output to stdout so we can read it in Python execution
root = logging.getLogger()
root.setLevel(logging.DEBUG)

handler = logging.StreamHandler(sys.stdout)
handler.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
root.addHandler(handler)

if __name__ == "__main__":
    db = SessionLocal()
    print("=== STARTING PIPELINE TEST ===")
    try:
        articles = run_pipeline(db, topic="nation", max_articles=10)
        print(f"=== PIPELINE FINISHED. RETURNED {len(articles)} ARTICLES ===")
        for a in articles:
            print(f"- {a.title} | Status: {a.status}")
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
    finally:
        db.close()
