from typing import Dict

# Explicit hierarchical geography tracking mapped to strict priority scaling
PRIORITY_MAP = {
    "chennai": 5, "சென்னை": 5,
    "chengalpattu": 4, "செங்கல்பட்டு": 4,
    "kanchipuram": 3, "காஞ்சிபுரம்": 3,
}

TN_DISTRICTS = [
    "coimbatore", "madurai", "salem", "tiruchirappalli", "tirunelveli", 
    "vellore", "erode", "thoothukudi", "dindigul", "cuddalore", 
    "nagapattinam", "thanjavur", "ranipet", "tiruvallur"
]

def detect_location(text: str) -> str:
    """Scan natural text blocks for specific regional entities in multiple languages."""
    text = text.lower()

    for city in PRIORITY_MAP:
        if city in text:
            return city

    for district in TN_DISTRICTS:
        if district in text:
            return "other_district"

    if "tamil nadu" in text or "tamilnadu" in text or "தமிழ்நாடு" in text:
        return "tamil_nadu"

    return "unknown"

def get_location_score(location: str) -> int:
    """Map the extracted semantic location into a deterministic mathematical integer."""
    return PRIORITY_MAP.get(location, 2 if location == "other_district" else 1 if location == "tamil_nadu" else 0)

def rank_article(article: Dict) -> Dict:
    """Mutate the article schema by injecting geographical scaling factors and final metrics."""
    text = article.get("title", "") + " " + article.get("description", "")
    
    location = detect_location(text)
    score = get_location_score(location)
    
    article["location"] = location
    article["location_score"] = score
    
    # Geometrically blend the cluster consensus metric with the spatial priority metric
    trend_score = article.get("trend_score", 0)
    article["final_score"] = (trend_score * 2) + score
    
    return article
