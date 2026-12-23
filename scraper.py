"""Lay bai tu help center (Zendesk API) va luu thanh Markdown."""
from pathlib import Path

import requests
from markdownify import markdownify

API = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100"
OUT = Path("articles")


def fetch_articles():
    """Di het tat ca cac trang ket qua."""
    url, articles = API, []
    while url:
        response = requests.get(url, timeout=30)
        response.raise_for_status()  # bao loi ngay neu API tra ve 4xx/5xx
        data = response.json()
        articles += [a for a in data["articles"] if not a.get("draft")]
        url = data.get("next_page")
    return articles


def save(article):
    # html_url co dang .../articles/123-Ten-bai -> lay doan cuoi lam ten file
    slug = article["html_url"].rstrip("/").split("/")[-1]
    body = markdownify(article["body"] or "", heading_style="ATX")
    # Ghi URL vao dau file de bot trich dan duoc
    text = f"# {article['title']}\n\nArticle URL: {article['html_url']}\n\n{body.strip()}\n"
    (OUT / f"{slug}.md").write_text(text, encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    articles = fetch_articles()
    for article in articles:
        save(article)
    print(f"Saved {len(articles)} articles to {OUT}/")


if __name__ == "__main__":
    main()
