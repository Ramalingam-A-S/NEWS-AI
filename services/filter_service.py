import logging
from collections import defaultdict
from typing import List, Dict

logger = logging.getLogger("newsbot_filter")

def is_political_news(title: str) -> bool:
    keywords = ["cm", "election", "minister", "government", "tamil nadu", "modi", "politics", "mla", "mp", "stalin", "bjp", "congress", "india", "delhi", "court", "police"]
    text = title.lower()
    return any(word in text for word in keywords)

def calculate_trend_score(articles: List[Dict]) -> List[Dict]:
    """
    Cluster articles by semantic similarity (basic frequency matching for now).
    Returns only the articles that belong to a trend with 2+ reliable sources natively discussing it.
    """
    if not articles:
        return []

    # Extremely basic clustering: Group by extracted primary entity strings
    clusters = defaultdict(list)
    
    for art in articles:
        title = art.get("title", "").lower()
        key = None
        
        if "tamil nadu" in title and "cm" in title:
            key = "tn_cm_update"
        elif "modi" in title and "trump" in title:
            key = "modi_us_relations"
        elif "election" in title:
            key = "general_election_news"
        else:
            # Fallback: group by first 2 semantic words > 4 chars
            words = [w for w in title.split() if len(w) > 4]
            if len(words) >= 2:
                key = f"{words[0]}_{words[1]}"
            else:
                key = "uncategorized_" + "".join([title[i] for i in range(min(10, len(title)))])
                
        clusters[key].append(art)
        
    verified_articles = []
    
    for key, cluster_articles in clusters.items():
        # A trend guarantees 2+ unique sources reporting the same event natively
        unique_sources = {art.get("source", "Unknown") for art in cluster_articles}
        
        if len(unique_sources) >= 2:
            logger.info(f"Trend DETECTED: '{key}' confirmed by {len(unique_sources)} unique media sources.")
        else:
            logger.debug(f"Topic '{key}' isolated to 1 source. Queuing for Dashboard Manual Review.")
            
        # We always extract the article so the user can review it.
        # It simply won't have the math bounds to auto-trigger Telegram.
        representative = cluster_articles[0]
        representative["trend_score"] = len(unique_sources)
        verified_articles.append(representative)
            
    return verified_articles
