import requests
from bs4 import BeautifulSoup
import time


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/"
}


def get_article_content(url: str) -> str:
    """Fetch and parse main content of an article page."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "html.parser")

        # Try common article content selectors
        selectors = [
            {"class": "post-content-wrap"},      # OnlineKhabar
            {"class": "the-content"},           # Ratopati (New)
            {"class": "news-inner-wrapper"},    # Kantipur / Setopati (New)
            {"class": "article-content"},       # Generic
            {"class": "entry-content"},         # Generic
            {"class": "description"},           # Setopati
            {"class": "content-main"},          # Ratopati
            {"class": "at-post-content"},       # Kantipur
            {"itemprop": "articleBody"},        # Standard
            {"class": "story-section"},         # Generic
        ]
        
        content_div = None
        for sel in selectors:
            content_div = soup.find(["div", "section", "article"], sel)
            if content_div:
                break
        
        if content_div:
            # Remove scripts, styles, etc.
            for s in content_div(["script", "style", "nav", "header", "footer", "form"]):
                s.decompose()
            paragraphs = content_div.find_all(["p", "div"]) # Some sites use divs for paragraphs
            text = " ".join(p.get_text(separator=" ") for p in paragraphs).strip()
            # Clean up extra whitespace
            text = " ".join(text.split())
            if len(text) > 100:
                return text[:5000]

        # Final Fallback: grab all <p> tags from the whole page if they look like content
        paragraphs = soup.find_all("p")
        text_list = []
        for p in paragraphs:
            parent = p.parent
            if parent.name in ["nav", "footer", "header", "aside"]:
                continue
            p_text = p.get_text().strip()
            if len(p_text) > 30: # Only meaningful paragraphs
                text_list.append(p_text)
        
        text = " ".join(text_list).strip()
        return text[:5000] if text else "सामग्री फेला परेन।"

    except Exception as e:
        return f"त्रुटि: {e}"


def scrape_site(url: str, site_name: str, item_selector: str, limit: int = 3, category: str = "local", title_selector: str = None) -> list[dict]:
    """General scraper for various news sites using CSS selectors."""
    articles = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "html.parser")

        seen = set()
        # Find all matching items using CSS selector
        items = soup.select(item_selector)
        
        for item in items:
            if len(articles) >= limit:
                break
            
            # item is usually the 'a' tag or contains it
            a_tag = item if item.name == "a" else item.find("a")
            if not a_tag or not a_tag.get("href"):
                continue

            # Get title - use title_selector if provided, otherwise a_tag text
            if title_selector:
                title_elem = item.select_one(title_selector)
                title = title_elem.get_text(strip=True) if title_elem else a_tag.get_text(strip=True)
            else:
                title = a_tag.get_text(strip=True)

            link = a_tag["href"]
            if not link.startswith("http"):
                base_url = "/".join(url.split("/")[:3])
                link = base_url + ("/" if not link.startswith("/") else "") + link
            
            # Filter out external links or odd paths
            if link in seen or not title or len(title) < 15:
                continue
            seen.add(link)

            # Get image - check item or siblings
            image = ""
            img_tag = item.find("img") or item.find_next("img")
            if img_tag and img_tag.get("src"):
                image = img_tag["src"]
                if not image.startswith("http"):
                    base_url = "/".join(url.split("/")[:3])
                    image = base_url + ("/" if not image.startswith("/") else "") + image

            content = get_article_content(link)
            articles.append({
                "title": title,
                "url": link,
                "image": image,
                "content": content,
                "source": site_name,
                "category": category
            })
            time.sleep(0.2)

    except Exception as e:
        print(f"Scraper error for {site_name}: {e}")

    return articles


def scrape_news(limit_per_site: int = 4) -> list[dict]:
    """Main scraper entry point - aggregates news from multiple sites."""
    all_articles = []
    
    sites = [
        # Local News
        {"url": "https://ekantipur.com/", "name": "Kantipur", "selector": "h2 a, h3 a", "category": "local"},
        {"url": "https://www.onlinekhabar.com/", "name": "Online Khabar", "selector": ".ok-news-post a", "category": "local"},
        {"url": "https://www.setopati.com/", "name": "Setopati", "selector": ".items a", "category": "local"},
        
        # International News
        {"url": "https://www.bbc.com/news/world", "name": "BBC World", "selector": 'a[data-testid="internal-link"]', "title_selector": "h2", "category": "international"},
        {"url": "https://www.aljazeera.com/news/", "name": "Al Jazeera", "selector": "h3 a, .gc__title a", "category": "international"},
    ]
    
    for site in sites:
        print(f"Scraping {site['name']}...")
        site_articles = scrape_site(
            site["url"], 
            site["name"], 
            site["selector"], 
            limit=limit_per_site, 
            category=site.get("category", "local"),
            title_selector=site.get("title_selector")
        )
        all_articles.extend(site_articles)
        
    return all_articles
