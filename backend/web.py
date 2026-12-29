"""Web search and news headlines."""
import re
import xml.etree.ElementTree as ElementTree
from urllib.parse import quote_plus

import requests

SEARCH = re.compile(r"^(?:search|google|look\s+up)\s+(?:(?:the\s+)?(?:web|internet|google)\s+)?(?:for\s+)?(.+?)\W*$", re.IGNORECASE)
_SITE = re.compile(r"\s+(?:on|in)\s+(?:the\s+)?(google|web|internet|youtube)$", re.IGNORECASE)
_YOUTUBE_FIRST = re.compile(r"^youtube\s+for\s+", re.IGNORECASE)
NEWS = re.compile(r"^(?:(?:what(?:'s|s| is| are)|tell me|give me|show me|read)\s+)?(?:me\s+)?(?:the\s+)?(?:today'?s\s+|latest\s+|top\s+|current\s+)*"
                  r"(?:news|headlines)(?:\s+(?:today|now|headlines))?(?:\s+(?:about|on|for|from|in)\s+(.+?))?\W*$", re.IGNORECASE)
HEADLINES = 4


def search_url(text):
    """Return (what is searched, address) for the words after "search"."""
    on_youtube = False
    if _YOUTUBE_FIRST.match(text):
        text, on_youtube = _YOUTUBE_FIRST.sub("", text), True
    site = _SITE.search(text)
    if site:
        on_youtube = site.group(1).lower() == "youtube"
        text = text[:site.start()]
    base = "https://www.youtube.com/results?search_query=" if on_youtube else "https://www.google.com/search?q="
    return text, base + quote_plus(text)


def news(topic=""):
    """Headlines from Google News for India."""
    params = {"hl": "en-IN", "gl": "IN", "ceid": "IN:en"}
    address = "https://news.google.com/rss"
    if topic:
        address += "/search"
        params["q"] = topic + " when:7d"  # last 7 days
    try:
        response = requests.get(address, params=params, timeout=10)
        response.raise_for_status()
        titles = [item.findtext("title") or "" for item in ElementTree.fromstring(response.content).iter("item")]
    except (requests.RequestException, ElementTree.ParseError) as e:
        print(f"News error: {e}")
        return "I could not get the news. Please check your internet connection"
    # titles end with " - name of the newspaper"
    titles = [title.rsplit(" - ", 1)[0].strip() for title in titles if title][:HEADLINES]
    if not titles:
        return "I found no news about " + topic if topic else "I found no news"
    return ("News about " + topic if topic else "Here are the headlines") + ". " + ". ".join(titles)
