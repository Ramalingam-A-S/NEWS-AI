import logging
from typing import List
from sqlalchemy.orm import Session
from database.models import Article, init_db
from services.news_service import fetch_news, summarize_article
from services.poster_service import generate_poster
from services.filter_service import is_political_news, calculate_trend_score
from services.social_service import post_to_telegram

logger = logging.getLogger("newsbot_worker")

def run_pipeline(db: Session, topic: str = "nation", max_articles: int = 15) -> List[Article]:
    """Execute the strict multi-source pipeline: Fetch -> Trend Filter -> Dedup -> Render -> Share."""
    init_db()
    logger.info(f"Starting strict 'Forest Fire' pipeline for topic: {topic}")
    
    # 1. Fetch raw data pool
    raw_articles = fetch_news(topic=topic, max_articles=max_articles)
    if not raw_articles:
        logger.warning("No articles fetched from GNews API.")
        return []
        
    # 2. Gatekeeper: Only process critical political news
    political_articles = [art for art in raw_articles if is_political_news(art.get("title", ""))]
    logger.info(f"Filtered down from {len(raw_articles)} total to {len(political_articles)} political articles.")
    
    # 3. Trend Cross-Validation: Enforce >= 2 unique media organizations reporting it
    verified_trends = calculate_trend_score(political_articles)
    
    # 4. Geo-Spatial Priority Ranking
    from services.geo_service import rank_article
    ranked_articles = [rank_article(art) for art in verified_trends]
    ranked_articles.sort(key=lambda x: x.get("final_score", 0), reverse=True)
    
    logger.info(f"Trend Clustering & Geo-Ranking authorized {len(ranked_articles)} pristine topics.")
    
    created_articles = []
    
    for raw in ranked_articles:
        # 5. Global Database Deduplication
        existing = db.query(Article).filter(Article.title == raw["title"]).first()
        if existing:
            logger.info(f"Skipping duplicate article layout: {raw['title'][:40]}...")
            continue
            
        summary_data = summarize_article(raw)
        
        article_model = Article(
            title=raw["title"],
            summary=summary_data["bullet1"],
            content=summary_data["bullet2"],
            status="generating"
        )
        
        try:
            # 6. Core Generation
            poster_path = generate_poster(
                headline=summary_data["headline"],
                description=summary_data["bullet1"],
                content=summary_data["bullet2"],
                date=raw["published_at"][:10],
                article_url=raw.get("url", "")
            )
            article_model.poster_path = poster_path
            article_model.status = "generated"
            logger.info(f"Successfully rendered layout for: {raw['title'][:40]}...")
            
            # 7. Autonomous Social Dispersal (Controlled Guardrails)
            # Only auto-deploy hyper-local reporting or major state-wide forest fire trends
            if raw.get("location_score", 0) >= 3 or raw.get("trend_score", 0) >= 4:
                caption = f"🚨 {summary_data['headline']}\n\n{summary_data['bullet1']}\n\n#BreakingNews #{raw.get('location', 'Politics').title().replace('_', '')}"
                post_to_telegram(poster_path, caption)
                logger.info("Automatically deployed generated graphic to social channels.")
            else:
                logger.info(f"Article queued for human moderation (Score: {raw.get('final_score')}). Telegram push skipped.")
            
        except Exception as e:
            logger.error(f"Image fetching / poster rendering failed for {raw['title'][:40]}: {e}")
            article_model.status = "failed"
            
        db.add(article_model)
        db.commit()
        db.refresh(article_model)
        created_articles.append(article_model)
        
    logger.info(f"Pipeline loop complete. Deployed {len(created_articles)} new verified posters.")
    return created_articles
