from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from database.models import get_db, init_db, Article
from workers.pipeline import run_pipeline

app = FastAPI(title="NewsBot SaaS Core API", version="1.0.0", description="Automated Media Generation Factory")

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/generate", summary="Trigger the News Automation Pipeline")
def trigger_pipeline(topic: str = "general", max_articles: int = 10, db: Session = Depends(get_db)):
    """Spin up the synchronous content worker to fetch network updates and render graphics."""
    results = run_pipeline(db, topic=topic, max_articles=max_articles)
    return {
        "status": "success",
        "message": f"Pipeline execution finished.",
        "processed_count": len(results),
        "posters_generated": [a.poster_path for a in results if a.poster_path]
    }

@app.get("/articles", summary="Fetch generated graphic publication history")
def list_articles(limit: int = 20, db: Session = Depends(get_db)):
    """Return tracked history of generated outputs from PostgreSQL/SQLite."""
    return db.query(Article).order_by(Article.created_at.desc()).limit(limit).all()
