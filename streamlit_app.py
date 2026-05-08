import streamlit as st
import os
from dotenv import load_dotenv
from scraper import scrape_news
from llm_summarizer import rewrite_in_nepali
import time

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="E-Newspaper Nepal",
    page_icon="🗞️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium look
st.markdown("""
<style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #e03131;
        color: white;
        font-weight: bold;
        border: none;
    }
    .stButton>button:hover {
        background-color: #c92a2a;
        color: white;
    }
    .article-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 20px;
        border-left: 5px solid #e03131;
    }
    .source-badge {
        background-color: #f1f3f5;
        padding: 2px 8px;
        border-radius: 15px;
        font-size: 0.8em;
        color: #495057;
        margin-bottom: 10px;
        display: inline-block;
    }
    .rewrite-content {
        background-color: #fff9db;
        padding: 15px;
        border-radius: 5px;
        border-left: 5px solid #fcc419;
        margin-top: 10px;
        color: #000000 !important;
    }
    .rewrite-content p, .rewrite-content div, .rewrite-content span, .rewrite-content li {
        color: #000000 !important;
    }
    .article-title {
        color: #000000 !important;
    }
</style>
""", unsafe_allow_html=True)

# App Title
st.title("🗞️ E-Newspaper Nepal: AI-Powered News")
st.markdown("Fetch news from top Nepalese sites and rewrite them using AI to avoid copyright issues.")

# Sidebar Controls
with st.sidebar:
    st.header("Controls")
    limit = st.slider("Articles per site", 1, 10, 4)
    if st.button("🚀 Refresh News"):
        with st.spinner("Scraping news articles..."):
            st.session_state.articles = scrape_news(limit_per_site=limit)
            st.success(f"Found {len(st.session_state.articles)} articles!")

# Initialize session state for articles
if 'articles' not in st.session_state:
    st.session_state.articles = []

# Display Articles
if not st.session_state.articles:
    st.info("Click 'Refresh News' in the sidebar to start.")
else:
    # Separate articles by category
    local_articles = [a for a in st.session_state.articles if a.get('category') == 'local']
    int_articles = [a for a in st.session_state.articles if a.get('category') == 'international']

    # Sort local articles so Kantipur appears first
    def local_sort_key(article):
        source = article.get('source', '').lower()
        if 'kantipur' in source:
            return 0
        return 1
    local_articles_sorted_sources = sorted(
        list(dict.fromkeys([a['source'] for a in local_articles])),
        key=lambda s: 0 if 'kantipur' in s.lower() else 1
    )
    
    # Create Tabs
    tab1, tab2 = st.tabs(["🇳🇵 Local News", "🌍 International News"])
    
    def display_category_articles(articles, sorted_sources=None):
        if not articles:
            st.warning("No articles found in this category.")
            return

        if sorted_sources is None:
            sorted_sources = list(dict.fromkeys([a['source'] for a in articles]))
        for source in sorted_sources:
            st.header(f"📍 {source}")
            source_articles = [a for a in articles if a['source'] == source]
            
            # Display in columns (grid)
            cols = st.columns(2)
            for idx, article in enumerate(source_articles):
                col_idx = idx % 2
                with cols[col_idx]:
                    st.markdown(f"""
                    <div class="article-card">
                        <span class="source-badge">{article['source']}</span>
                        <h3 class="article-title">{article['title']}</h3>
                        <p style="font-size: 0.9em; color: #666;">{article['content'][:250]}...</p>
                        <a href="{article['url']}" target="_blank" style="text-decoration: none; color: #e03131; font-weight: bold;">Original Source →</a>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Rewrite Logic
                    rewrite_key = f"rewrite_{article['url']}"
                    if st.button("✨ Rewrite with AI", key=f"btn_{article['url']}"):
                        with st.spinner("AI is rewriting in Nepali..."):
                            result = rewrite_in_nepali(article)
                            if "error" in result:
                                st.error(result["error"])
                            else:
                                st.session_state[rewrite_key] = result["rewritten_content"]
                    
                    # Show rewritten content if available
                    if rewrite_key in st.session_state:
                        with st.expander("📄 AI-Rewritten Nepali Content", expanded=True):
                            st.markdown(f"""
<div class="rewrite-content">
<strong>पुनः लेखिएको सामग्री:</strong><br><br>

{st.session_state[rewrite_key]}

</div>
""", unsafe_allow_html=True)
                            # Copy button
                            st.code(st.session_state[rewrite_key], language=None)
                            st.caption("☝️ Click the copy icon (top-right of the box above) to copy the rewritten news.")
                            if st.button("✖ Close Rewrite", key=f"close_{article['url']}"):
                                del st.session_state[rewrite_key]
                                st.rerun()

    with tab1:
        display_category_articles(local_articles, sorted_sources=local_articles_sorted_sources)
        
    with tab2:
        display_category_articles(int_articles)

st.divider()
st.caption("E-Newspaper Nepal v1.2.0 | Built with Streamlit & Groq AI")
