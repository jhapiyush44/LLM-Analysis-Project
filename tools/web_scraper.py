from langchain_core.tools import tool
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

@tool
def get_rendered_html(url: str) -> dict:
    """
    Fetch and return HTML + visible text of a webpage.
    HF-safe (requests only).
    """

    print("\nFetching and rendering:", url)

    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")

        # Remove noisy tags
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        visible_text = " ".join(soup.stripped_strings)

        imgs = [urljoin(url, img["src"]) for img in soup.find_all("img", src=True)]

        html = r.text
        if len(html) > 300000:
            html = html[:300000] + "... [TRUNCATED]"

        return {
            "html": html,
            "text": visible_text,
            "images": imgs,
            "url": url
        }

    except Exception as e:
        return {
            "error": f"HTTP fetch failed: {e}",
            "url": url
        }
