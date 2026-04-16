import streamlit as st
import requests
import time
import os

API_URL = "http://localhost:8000"

st.set_page_config(page_title="NewsBot Dashboard", page_icon="✦", layout="wide")

# ── Clean Dark UI / Apple-style Typography ─────────────────────────────
st.markdown("""
<style>
    /* Dark Premium UI styling */
    .stApp {
        background-color: #09090b;
        color: #f8fafc;
        font-family: 'Inter', sans-serif;
    }
    h1, h2, h3 { font-family: 'Inter', sans-serif; letter-spacing: -0.02em; }
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
        color: white;
        font-weight: 600;
        border: none;
        padding: 0.75rem 1rem;
        transition: all 0.2s ease;
    }
    .stButton>button:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(168, 85, 247, 0.4); }
    
    .article-card {
        background-color: #18181b;
        border: 1px solid #27272a;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        height: 100%;
        display: flex;
        flex-direction: column;
    }
    .article-title {
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        color: #f8fafc;
        line-height: 1.3;
    }
    .badge {
        display: inline-block;
        padding: 0.25rem 0.6rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }
    .badge.success { background-color: rgba(34, 197, 94, 0.2); color: #4ade80; }
    .badge.warning { background-color: rgba(234, 179, 8, 0.2); color: #facc15; }
    .badge.error { background-color: rgba(239, 68, 68, 0.2); color: #f87171; }
</style>
""", unsafe_allow_html=True)

st.title("✦ NewsBot Production Dashboard")
st.markdown("Monitor and trigger the automated news rendering pipeline.")
st.divider()

# ── Pipeline Trigger ───────────────────────────────────────────────────
col1, col2 = st.columns([1, 3])
with col1:
    st.subheader("Control Panel")
    topic = st.selectbox("Select Topic", ["general", "nation", "technology", "business", "sports", "world"], index=0)
    max_count = st.slider("Batch Size", min_value=1, max_value=10, value=3)
    
    if st.button("🚀 Trigger Generation Pipeline"):
        with st.spinner(f"Running master orchestration pipeline for '{topic}'..."):
            try:
                t0 = time.time()
                res = requests.post(f"{API_URL}/generate", params={"topic": topic, "max_articles": max_count}, timeout=180)
                res.raise_for_status()
                data = res.json()
                elapsed = float(f"{time.time() - t0:.2f}")
                st.success(f"Pipeline executed in {elapsed}s. Generated {data.get('processed_count', 0)} new graphics.")
            except Exception as e:
                st.error(f"API Connection Failed. Is the FastAPI server running on port 8000? Exception: {e}")

# ── History Viewer ─────────────────────────────────────────────────────
try:
    history_res = requests.get(f"{API_URL}/articles?limit=20", timeout=5)
    history_res.raise_for_status()
    articles = history_res.json()
except Exception:
    articles = []

with col2:
    st.subheader("📰 Recent Generated Posts")
    if not articles:
        st.info("No articles found in the database. Start your backend FastAPI server and hit Trigger.")
    else:
        # Create a dynamic grid
        cols = st.columns(2)
        for idx, art in enumerate(articles):
            with cols[idx % 2]:
                status_class = "success" if art["status"] == "generated" else "warning" if "pending" in art["status"].lower() else "error"
                
                html = f"""
                <div class="article-card">
                    <span class="badge {status_class}">{art["status"].upper()}</span>
                    <div class="article-title">{art["title"]}</div>
                    <div style="font-size: 0.85rem; color: #a1a1aa; margin-bottom: 1rem;">
                        Added: {art["created_at"][:19]}
                    </div>
                </div>
                """
                st.markdown(html, unsafe_allow_html=True)
                
                # Show image natively through Streamlit
                if art.get("poster_path") and os.path.exists(art["poster_path"]):
                    st.image(art["poster_path"], use_container_width=True)
                elif status_class == "error":
                    st.error("Engine failed to render layout or fetch DOM tags.")
