import logging
import sys
from services.news_service import fetch_news
from services.filter_service import is_political_news, calculate_trend_score
from services.geo_service import rank_article

print("=== DEEP PIPELINE TRACE ===")

raw_articles = fetch_news(topic="nation", max_articles=10)
print(f"RAW API ITEMS: {len(raw_articles)}")
for a in raw_articles:
    print(f" - {a.get('title')}")

if not raw_articles:
    print("FAILED AT FETCH_NEWS")
    sys.exit()

political = [art for art in raw_articles if is_political_news(art.get("title", ""))]
print(f"POLITICAL ITEMS: {len(political)}")
for a in political:
    print(f" - {a.get('title')}")

if not political:
    print("FAILED AT POLITICAL GATEWAY")
    sys.exit()

trends = calculate_trend_score(political)
print(f"TREND ITEMS: {len(trends)}")

ranked = [rank_article(art) for art in trends]
print(f"RANKED ITEMS: {len(ranked)}")
