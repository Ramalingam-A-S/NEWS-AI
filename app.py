"""
AI News Automation Platform - MVP Prototype
B2B Streamlit App for Indian News Automation
"""

import streamlit as st
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import io
import os
import textwrap

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────

GNEWS_API_KEY = "YOUR_GNEWS_API_KEY"   # <-- Replace with your GNews API key
GNEWS_ENDPOINT = "https://gnews.io/api/v4/top-headlines"

# Credibility tiers: if source name contains any keyword → score
CREDIBILITY_RULES = {
    "times of india":   90,
    "hindu":            88,
    "ndtv":             85,
    "india today":      82,
    "hindustan times":  80,
    "the wire":         78,
    "scroll":           75,
    "republic":         65,
    "zee news":         62,
    "aaj tak":          60,
}

POSTER_WIDTH, POSTER_HEIGHT = 1080, 1080
LOGO_PLACEHOLDER_TEXT = "★ NewsBot"

# ─────────────────────────────────────────────
# CORE FUNCTIONS
# ─────────────────────────────────────────────

def fetch_news(country: str = "in", max_articles: int = 10) -> list[dict]:
    """
    Fetch top headlines from GNews API for India.
    Returns a list of article dicts with keys:
    title, description, source, publishedAt, url, image
    """
    params = {
        "country": country,
        "max":     max_articles,
        "apikey":  GNEWS_API_KEY,
        "lang":    "en",
    }
    try:
        response = requests.get(GNEWS_ENDPOINT, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        articles = data.get("articles", [])
        return articles
    except requests.exceptions.RequestException as e:
        st.error(f"❌ Failed to fetch news: {e}")
        return []


def summarize_news(article: dict) -> dict:
    """
    Generate a simple summary from an article.
    Returns a dict with:
    - headline: cleaned title
    - bullet1: first key point from description
    - bullet2: second key point or context fallback
    """
    title = article.get("title", "No Title")
    description = article.get("description", "") or ""
    source_name = article.get("source", {}).get("name", "Unknown Source")
    published = article.get("publishedAt", "")[:10]  # YYYY-MM-DD

    # Split description into sentences for bullet points
    sentences = [s.strip() for s in description.split(".") if len(s.strip()) > 20]

    bullet1 = sentences[0] + "." if len(sentences) > 0 else "Key details are being investigated."
    bullet2 = sentences[1] + "." if len(sentences) > 1 else f"Reported by {source_name} on {published}."

    return {
        "headline": title,
        "bullet1": bullet1,
        "bullet2": bullet2,
        "source": source_name,
        "date": published,
    }


def credibility_score(article: dict) -> int:
    """
    Assign a credibility score (0–100) based on source name.
    Uses keyword matching against known Indian news outlets.
    Defaults to 50 for unknown sources.
    """
    source_name = article.get("source", {}).get("name", "").lower()

    for keyword, score in CREDIBILITY_RULES.items():
        if keyword in source_name:
            return score

    # Unknown source — neutral score
    return 50


def generate_poster(summary: dict, score: int) -> Image.Image:
    """
    Generate a 1080x1080 poster image using Pillow.
    Includes: logo placeholder, headline, date, bullet points, credibility badge.
    Returns a PIL Image object.
    """
    # ── Colour palette ──
    BG_TOP    = (15, 23, 42)      # dark navy
    BG_BTM    = (30, 41, 59)      # slightly lighter navy
    ACCENT    = (56, 189, 248)    # sky blue
    WHITE     = (255, 255, 255)
    LIGHT_GRAY = (203, 213, 225)
    BADGE_BG  = (34, 197, 94) if score >= 75 else (234, 179, 8) if score >= 60 else (239, 68, 68)

    img = Image.new("RGB", (POSTER_WIDTH, POSTER_HEIGHT), BG_TOP)
    draw = ImageDraw.Draw(img)

    # ── Gradient background (manual banding) ──
    for y in range(POSTER_HEIGHT):
        t = y / POSTER_HEIGHT
        r = int(BG_TOP[0] + t * (BG_BTM[0] - BG_TOP[0]))
        g = int(BG_TOP[1] + t * (BG_BTM[1] - BG_TOP[1]))
        b = int(BG_TOP[2] + t * (BG_BTM[2] - BG_TOP[2]))
        draw.line([(0, y), (POSTER_WIDTH, y)], fill=(r, g, b))

    # ── Load fonts (fallback to default if not available) ──
    def load_font(size):
        try:
            return ImageFont.truetype("arial.ttf", size)
        except Exception:
            return ImageFont.load_default()

    font_logo    = load_font(36)
    font_source  = load_font(28)
    font_headline = load_font(52)
    font_bullet  = load_font(34)
    font_date    = load_font(26)
    font_badge   = load_font(32)

    # ── Top accent bar ──
    draw.rectangle([(0, 0), (POSTER_WIDTH, 8)], fill=ACCENT)

    # ── Logo placeholder (top-left) ──
    draw.text((50, 35), LOGO_PLACEHOLDER_TEXT, font=font_logo, fill=ACCENT)

    # ── Source & date (top-right) ──
    source_text = summary["source"]
    date_text   = summary["date"]
    draw.text((POSTER_WIDTH - 50, 35), source_text, font=font_source, fill=LIGHT_GRAY, anchor="ra")
    draw.text((POSTER_WIDTH - 50, 70), date_text,   font=font_date,   fill=LIGHT_GRAY, anchor="ra")

    # ── Divider line ──
    draw.line([(50, 120), (POSTER_WIDTH - 50, 120)], fill=ACCENT, width=2)

    # ── Headline (wrapped) ──
    headline_lines = textwrap.wrap(summary["headline"], width=28)
    y_pos = 150
    for line in headline_lines[:3]:  # max 3 lines
        draw.text((50, y_pos), line, font=font_headline, fill=WHITE)
        y_pos += 68

    # ── Bullet points ──
    y_pos += 30
    for bullet_text in [summary["bullet1"], summary["bullet2"]]:
        wrapped = textwrap.wrap(bullet_text, width=42)
        draw.text((50, y_pos), "•", font=font_bullet, fill=ACCENT)
        x_offset = 80
        for line in wrapped[:2]:
            draw.text((x_offset, y_pos), line, font=font_bullet, fill=LIGHT_GRAY)
            y_pos += 44
        y_pos += 16

    # ── Credibility badge (bottom-right) ──
    badge_x, badge_y = POSTER_WIDTH - 200, POSTER_HEIGHT - 130
    draw.rounded_rectangle(
        [(badge_x, badge_y), (POSTER_WIDTH - 50, POSTER_HEIGHT - 60)],
        radius=20, fill=BADGE_BG
    )
    badge_label = f"Credibility: {score}/100"
    draw.text(
        ((badge_x + POSTER_WIDTH - 50) // 2, (badge_y + POSTER_HEIGHT - 60) // 2),
        badge_label, font=font_badge, fill=WHITE, anchor="mm"
    )

    # ── Bottom accent bar ──
    draw.rectangle([(0, POSTER_HEIGHT - 8), (POSTER_WIDTH, POSTER_HEIGHT)], fill=ACCENT)

    return img


# ─────────────────────────────────────────────
# STREAMLIT UI
# ─────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title="AI News Automation",
        page_icon="📰",
        layout="centered",
    )

    # ── Custom CSS for a cleaner look ──
    st.markdown("""
    <style>
        .stApp { background-color: #0f172a; color: #e2e8f0; }
        .block-container { padding-top: 2rem; }
        h1, h2, h3 { color: #38bdf8; }
        .stButton > button {
            background: linear-gradient(135deg, #0ea5e9, #6366f1);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.5rem 1.5rem;
            font-weight: 600;
        }
        .stButton > button:hover { opacity: 0.85; }
        .stSelectbox label, .stMarkdown { color: #cbd5e1; }
    </style>
    """, unsafe_allow_html=True)

    st.title("📰 AI News Automation Platform")
    st.caption("B2B MVP — Powered by GNews API & Pillow")
    st.divider()

    # ── Session state init ──
    if "articles" not in st.session_state:
        st.session_state.articles = []
    if "selected_article" not in st.session_state:
        st.session_state.selected_article = None
    if "summary" not in st.session_state:
        st.session_state.summary = None
    if "score" not in st.session_state:
        st.session_state.score = None
    if "poster" not in st.session_state:
        st.session_state.poster = None

    # ── Step 1: Fetch News ──
    st.subheader("Step 1 — Fetch Latest Indian News")
    if st.button("🔄 Fetch News"):
        with st.spinner("Fetching headlines from GNews…"):
            articles = fetch_news()
        if articles:
            st.session_state.articles = articles
            st.session_state.summary  = None
            st.session_state.poster   = None
            st.success(f"✅ Fetched {len(articles)} articles.")
        else:
            st.warning("No articles returned. Check your API key or network.")

    # ── Step 2: Select Article ──
    if st.session_state.articles:
        st.divider()
        st.subheader("Step 2 — Select an Article")
        titles = [a.get("title", f"Article {i+1}") for i, a in enumerate(st.session_state.articles)]
        selected_title = st.selectbox("Choose a news article:", titles)
        idx = titles.index(selected_title)
        st.session_state.selected_article = st.session_state.articles[idx]

        # Preview metadata
        article = st.session_state.selected_article
        st.markdown(f"**Source:** {article.get('source', {}).get('name', 'N/A')}  |  "
                    f"**Published:** {article.get('publishedAt', '')[:10]}")
        if article.get("url"):
            st.markdown(f"[🔗 Read full article]({article['url']})")

    # ── Step 3: Generate Summary ──
    if st.session_state.selected_article:
        st.divider()
        st.subheader("Step 3 — Generate Summary")
        if st.button("✍️ Generate Summary"):
            article = st.session_state.selected_article
            st.session_state.summary = summarize_news(article)
            st.session_state.score   = credibility_score(article)

        if st.session_state.summary:
            s = st.session_state.summary
            st.markdown(f"### 📌 {s['headline']}")
            st.markdown(f"- {s['bullet1']}")
            st.markdown(f"- {s['bullet2']}")
            score = st.session_state.score
            color = "green" if score >= 75 else "orange" if score >= 60 else "red"
            st.markdown(
                f"**Credibility Score:** :{color}[{score}/100]  "
                f"({'High ✅' if score >= 75 else 'Medium ⚠️' if score >= 60 else 'Low ❌'})"
            )

    # ── Step 4: Generate Poster ──
    if st.session_state.summary:
        st.divider()
        st.subheader("Step 4 — Generate Poster")
        if st.button("🖼️ Generate Poster"):
            with st.spinner("Creating poster with Pillow…"):
                img = generate_poster(st.session_state.summary, st.session_state.score)
                st.session_state.poster = img
            st.success("Poster ready!")

        if st.session_state.poster:
            st.image(st.session_state.poster, caption="Generated News Poster (1080×1080)", use_container_width=True)

            # ── Download button ──
            buf = io.BytesIO()
            st.session_state.poster.save(buf, format="PNG")
            st.download_button(
                label="⬇️ Download Poster (PNG)",
                data=buf.getvalue(),
                file_name=f"news_poster_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
                mime="image/png",
            )

            # ── Step 5: Simulated Instagram Post ──
            st.divider()
            st.subheader("Step 5 — Post to Instagram")
            if st.button("📸 Post to Instagram (Simulated)"):
                with st.spinner("Connecting to Instagram API…"):
                    import time; time.sleep(1.5)   # simulate network call
                st.success("✅ Poster successfully queued for Instagram publishing!")
                st.info("📌 Note: In production, this would call the Instagram Graph API "
                        "with your Business Account credentials.")

    # ── Footer ──
    st.divider()
    st.caption("🚀 AI News Automation Platform — B2B MVP Prototype | Built with Streamlit & GNews API")


if __name__ == "__main__":
    main()
