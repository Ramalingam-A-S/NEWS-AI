import time
import schedule
import logging
from database.models import SessionLocal
from workers.pipeline import run_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s - [DAEMON] %(message)s")
logger = logging.getLogger("newsbot_daemon")

def job():
    db = SessionLocal()
    try:
        run_pipeline(db, topic="nation", max_articles=15)
    except Exception as e:
        logger.error(f"Daemon cycle failed: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("Initializing 24/7 NewsBot Daemon...")
    # Run a test cycle immediately on boot
    job()
    
    # Block loop running passively every 2 minutes forever
    schedule.every(2).minutes.do(job)
    
    while True:
        schedule.run_pending()
        time.sleep(1)
