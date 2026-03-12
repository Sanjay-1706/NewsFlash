import streamlit as st
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NewsFlash",
    page_icon="⚡",
    layout="centered",
)

# ── Minimal custom style ──────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Source+Sans+3:wght@400;600&display=swap');

  html, body, [class*="css"] { font-family: 'Source Sans 3', sans-serif; }

  .nf-title {
    font-family: 'Playfair Display', serif;
    font-size: 3rem;
    letter-spacing: -1px;
    line-height: 1;
    margin-bottom: 0;
  }
  .nf-sub { color: #888; font-size: 0.9rem; margin-bottom: 1.5rem; }

  .headline-card {
    background: #111;
    border-left: 4px solid #f0c040;
    border-radius: 6px;
    padding: 14px 18px;
    margin-bottom: 12px;
    transition: background 0.2s;
  }
  .headline-card:hover { background: #1a1a1a; }
  .headline-num {
    font-size: 0.7rem;
    color: #f0c040;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
  }
  .headline-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: #f5f5f5;
    margin: 4px 0 0 0;
    line-height: 1.4;
  }
  .headline-link {
    font-size: 0.78rem;
    color: #666;
    word-break: break-all;
  }
  .ts { font-size: 0.75rem; color: #555; margin-top: 16px; }
</style>
""", unsafe_allow_html=True)

# ── Supported sources ─────────────────────────────────────────────────────────
SOURCES = {
    "BBC News":         ("https://www.bbc.com/news",              "h3"),
    "Reuters":          ("https://www.reuters.com",                "a[data-testid='Heading']"),
    "The Guardian":     ("https://www.theguardian.com/international","h3"),
    "Hacker News":      ("https://news.ycombinator.com",           ".titleline > a"),
    "Al Jazeera":       ("https://www.aljazeera.com",              "h3"),
    "NPR News":         ("https://www.npr.org/sections/news/",     "h2"),
    "TechCrunch":       ("https://techcrunch.com",                 "h2"),
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# ── Scraper ───────────────────────────────────────────────────────────────────
def scrape_headlines(url: str, selector: str, top_n: int = 5):
    """
    Fetch a news page and return up to top_n (text, href) tuples.
    Handles both CSS-selector strings and plain tag names.
    """
    resp = requests.get(url, headers=HEADERS, timeout=10)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Use CSS selector if it contains special chars, else find_all
    try:
        elements = soup.select(selector)
    except Exception:
        elements = soup.find_all(selector)

    results = []
    seen = set()
    for el in elements:
        text = el.get_text(strip=True)
        # Find nearest anchor
        link = el.find("a") if el.name != "a" else el
        href = ""
        if link and link.get("href"):
            href = link["href"]
            if href.startswith("/"):
                from urllib.parse import urlparse
                base = urlparse(url)
                href = f"{base.scheme}://{base.netloc}{href}"

        if text and text not in seen and len(text) > 20:
            seen.add(text)
            results.append((text, href))
        if len(results) >= top_n:
            break

    return results

# ── UI ────────────────────────────────────────────────────────────────────────
st.markdown('<p class="nf-title">⚡ NewsFlash</p>', unsafe_allow_html=True)
st.markdown('<p class="nf-sub">Top headlines, scraped fresh from the source</p>', unsafe_allow_html=True)

col1, col2 = st.columns([3, 1])
with col1:
    source = st.selectbox("Select a news source", list(SOURCES.keys()), label_visibility="collapsed")
with col2:
    top_n = st.selectbox("Headlines", [3, 5, 7, 10], index=1, label_visibility="collapsed")

custom_url = st.text_input("Or enter a custom URL", placeholder="https://example-news-site.com")
custom_selector = st.text_input("CSS selector for headlines (optional)", placeholder="h2, h3, .article-title …")

fetch = st.button("🔍 Fetch Headlines", use_container_width=True)

if fetch:
    if custom_url.strip():
        url      = custom_url.strip()
        selector = custom_selector.strip() or "h2"
        label    = url
    else:
        url, selector = SOURCES[source]
        label = source

    with st.spinner(f"Fetching headlines from **{label}** …"):
        try:
            headlines = scrape_headlines(url, selector, top_n=top_n)

            if not headlines:
                st.warning("No headlines found. Try a different selector or source.")
            else:
                st.success(f"Found **{len(headlines)}** headline(s) from {label}")
                for i, (title, href) in enumerate(headlines, 1):
                    link_html = (
                        f'<a class="headline-link" href="{href}" target="_blank">{href}</a>'
                        if href else '<span class="headline-link">No link available</span>'
                    )
                    st.markdown(f"""
                    <div class="headline-card">
                      <div class="headline-num">#{i:02d}</div>
                      <p class="headline-title">{title}</p>
                      {link_html}
                    </div>
                    """, unsafe_allow_html=True)

                st.markdown(
                    f'<p class="ts">Scraped at {datetime.now().strftime("%H:%M:%S")} · {url}</p>',
                    unsafe_allow_html=True,
                )

        except requests.exceptions.RequestException as e:
            st.error(f"Network error: {e}")
        except Exception as e:
            st.error(f"Scraping failed: {e}")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("NewsFlash · built with Streamlit + BeautifulSoup · for educational use only")
