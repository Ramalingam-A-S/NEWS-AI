import io
import re
import random
import requests
from bs4 import BeautifulSoup
from PIL import Image
from utils.helpers import extract_keywords

POSTER_W, POSTER_H = 1080, 1080

def build_query(headline: str) -> str:
    """Build semantic image search queries from the headline."""
    text = headline.lower()

    if "earthquake" in text or "tsunami" in text:
        return "earthquake damage news real photo"
    elif "flood" in text or "storm" in text:
        return "flood disaster city news photo"
    elif "result" in text or "exam" in text or "board" in text:
        return "students exam results india real photo"
    elif "actor" in text or "film" in text or "movie" in text:
        return "bollywood actor news event photo"
    elif "war" in text or "ambassador" in text or "military" in text:
        return "political conflict news real photography"
    elif "tech" in text or "cyber" in text or "apple" in text:
        return "technology announcement event real photo"
    elif "cricket" in text or "sports" in text:
        return "cricket stadium match action photo"

    keywords = extract_keywords(headline)
    if keywords:
        random.shuffle(keywords)
        return " ".join(keywords) + " news event real photo"

    return "breaking news event real photo"

def download_image(url: str) -> Image.Image | None:
    """Safely fetch bytes and resize it quadratically to crop borders."""
    if not url:
        return None
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=5)
        res.raise_for_status()
        img = Image.open(io.BytesIO(res.content)).convert("RGB")
        
        w, h = img.size
        if w < 500 or h < 500:
            print(f"[image_service] Rejecting low-resolution image ({w}x{h}).")
            return None
            
        size = min(w, h)
        left, top = (w - size) // 2, (h - size) // 2
        img = img.crop((left, top, left + size, top + size))
        return img.resize((POSTER_W, POSTER_H), Image.Resampling.LANCZOS)
    except Exception:
        return None

def fetch_image_from_article(url: str) -> str | None:
    """DOM scrape the canonical news URL for the genuine publication graphic."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(response.text, "html.parser")

        og_image = soup.find("meta", property="og:image")
        if og_image and og_image.get("content"):
            return str(og_image["content"])

        twitter_image = soup.find("meta", property="twitter:image")
        if twitter_image and twitter_image.get("content"):
            return str(twitter_image["content"])

        for img in soup.find_all("img"):
            src = img.get("src")
            if src and "http" in src:
                return str(src)
    except Exception:
        return None
    return None

def fetch_duckduckgo_images(query: str) -> Image.Image | None:
    """
    Scrape DuckDuckGo's undocumented image API by first retrieving the vqd token
    and then querying the json endpoint i.js. Selects randomly from results.
    """
    url = "https://duckduckgo.com/"
    params = {"q": query}
    headers_web = {"User-Agent": "Mozilla/5.0"}
    
    try:
        res = requests.get(url, params=params, headers=headers_web, timeout=6)
        if res.status_code != 200:
            return None
            
        match = re.search(r'vqd="(.*?)"', res.text)
        if not match:
            match = re.search(r'vqd=([\w-]+)', res.text)
            if not match:
                return None
                
        vqd = match.group(1)
        
        image_url = "https://duckduckgo.com/i.js"
        params_img = {
            "q": query,
            "vqd": vqd,
            "o": "json",
            "f": ",,,",
            "p": "1"
        }
        
        response = requests.get(image_url, headers=headers_web, params=params_img, timeout=6)
        data = response.json()
        
        if "results" not in data:
            return None
            
        images = [img["image"] for img in data["results"] if "image" in img]
        
        if images:
            candidates: list[str] = []
            for i in range(min(20, len(images))):
                candidates.append(images[i])
            random.shuffle(candidates)
            for img_url in candidates:
                img = download_image(img_url)
                if img:
                    return img
                    
    except Exception as e:
        print(f"[image_service] DuckDuckGo API error: {e}")

    return None

def get_best_image(headline: str, article_url: str = "") -> tuple[Image.Image | None, str]:
    """
    Cascading retry logic starting with 100% relevant article direct-scraping,
    falling back to intelligent queries against DuckDuckGo.
    """
    if article_url:
        img_url = fetch_image_from_article(article_url)
        if img_url:
            img = download_image(img_url)
            if img:
                return img, "Image: From Source Article"

    queries = [
        build_query(headline),
        headline,
        "breaking news " + headline
    ]

    for q in queries:
        img = fetch_duckduckgo_images(q)
        if img:
            return img, "Image Source: DuckDuckGo"

    print("[image_service] All image extraction avenues failed. Using safe abstract fallback.")
    fallback = download_image(f"https://picsum.photos/seed/{random.randint(1,90000)}/1080/1080")
    return fallback, "Image Source: Auto-Generated"
