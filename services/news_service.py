import requests
from bs4 import BeautifulSoup

# ── Config ──────────────────────────────────────────────────────────────────
GNEWS_API_KEY = "4c8f8375688379924ef027e261009cd9"   # GNews API key
GNEWS_URL     = "https://gnews.io/api/v4/top-headlines"

DEFAULT_PARAMS = {
    "country": "in",   # India
    "lang":    "en",
    "max":     10,     # articles per call (free tier max: 10)
}

# Supported GNews topics
TOPICS = [
    "general", "world", "nation", "business",
    "technology", "entertainment", "sports", "science", "health",
]

def fetch_article_body(url: str) -> str:
    """Scrape the original article URL for <p> tags to build comprehensive context."""
    if not url: return ""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        res = requests.get(url, headers=headers, timeout=8)
        
        if res.status_code != 200:
            return ""
            
        soup = BeautifulSoup(res.text, "html.parser")
        
        paragraphs = []
        garbage_markers = ["reference #", "errors.edgesuite", "enable cookies", "javascript", "browser is not supported", "captcha", "security check", "access denied", "please log in"]
        
        for p in soup.find_all("p"):
            text = p.get_text(strip=True)
            text_lower = text.lower()
            
            # Skip tiny garbage nav links AND CDN/Firewall rejections
            if len(text) > 40 and not any(marker in text_lower for marker in garbage_markers):
                paragraphs.append(text)
                
        # Return first 3 legit paragraphs combined
        selected = [paragraphs[i] for i in range(min(3, len(paragraphs)))]
        return " ".join(selected)
    except Exception:
        return ""

def fetch_news(
    api_key: str      = GNEWS_API_KEY,
    max_articles: int = 10,
    country: str      = "in",
    language: str     = "en",
    topic: str        = "general",
) -> list[dict]:
    """
    Fetch top Indian news headlines from GNews API.
    """
    params = {
        "apikey":  api_key,
        "lang":    language,
        "max":     max_articles,
        "topic":   topic,
    }
    # Keep results India-specific for general/nation topics
    if topic in ("general", "nation"):
        params["country"] = country

    try:
        response = requests.get(GNEWS_URL, params=params, timeout=10)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        print(f"[fetch_news] HTTP error: {e}")
        return []
    except requests.exceptions.RequestException as e:
        print(f"[fetch_news] Network error: {e}")
        return []

    raw_articles = response.json().get("articles", [])

    articles = []
    for item in raw_articles:
        articles.append({
            "title":        item.get("title", "").strip(),
            "description":  item.get("description", "").strip(),
            "content":      item.get("content", "").strip(),
            "source":       item.get("source", {}).get("name", "Unknown"),
            "url":          item.get("url", ""),
            "published_at": item.get("publishedAt", ""),
            "topic":        topic,
        })

    return articles

def summarize_article(article: dict) -> dict:
    """
    Generate a short summary from a news article dict.
    """
    title       = article.get("title", "No title").strip()
    description = article.get("description", "").strip()
    source      = article.get("source", "Unknown")
    date        = article.get("published_at", "")[:10]  # YYYY-MM-DD

    # ── Headline: trim at word boundary ≤ 90 chars ──
    if len(title) > 90:
        headline = title[:87].rsplit(" ", 1)[0] + "…"
    else:
        headline = title

    # ── Split description into sentences ──
    sentences = [
        s.strip()
        for s in description.replace("\n", " ").split(".")
        if len(s.strip()) > 15          # skip fragments
    ]

    bullet1 = (sentences[0] + ".") if len(sentences) > 0 \
              else "Details are still emerging."

    # Scrape genuine full-length article paragraph text
    body_text = fetch_article_body(article.get("url", ""))

    # ── Safe Content Fallback parsing ──
    raw_content = article.get("content") or description
    import re
    # Strip the GNews API "[+1234 chars]" payload footprint natively
    raw_content = re.sub(r'\[\+\d+ chars\]', '', raw_content).strip()

    if len(body_text) < 50:
        if len(raw_content) > 20 and raw_content != description: 
            bullet2 = raw_content
        elif len(sentences) > 1:
            selected = [sentences[i] for i in range(1, len(sentences))]
            bullet2 = " ".join(selected)
        else:
            bullet2 = description
            
        if len(bullet2) > 10 and not bullet2.endswith("."):
            bullet2 += "."
    else:
        bullet2 = body_text

    # ── Formatted output string ──
    formatted = (
        f"📰 {headline}\n"
        f"  • {bullet1}\n"
        f"  • {bullet2}"
    )

    return {
        "headline":  headline,
        "bullet1":   bullet1,
        "bullet2":   bullet2,
        "formatted": formatted,
    }
