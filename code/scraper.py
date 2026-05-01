import requests
from bs4 import BeautifulSoup
import json
import os
import time

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def scrape_page(url, company):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        title = soup.title.string if soup.title else url
        return {"title": str(title), "content": text[:3000], "url": url, "company": company}
    except Exception as e:
        print(f"  Failed {url}: {e}")
        return None

URLS = {
    "hackerrank": [
        "https://support.hackerrank.com/hc/en-us",
        "https://support.hackerrank.com/hc/en-us/categories/115001641112-For-Developers",
        "https://support.hackerrank.com/hc/en-us/categories/115001514028-For-Recruiters",
        "https://support.hackerrank.com/hc/en-us/articles/115005651454",
        "https://support.hackerrank.com/hc/en-us/articles/4811403281-adding-extra-time-for-candidates",
        "https://support.hackerrank.com/hc/en-us/articles/115008530488",
        "https://support.hackerrank.com/hc/en-us/articles/360060861653",
        "https://support.hackerrank.com/hc/en-us/articles/1500002547402",
    ],
    "claude": [
        "https://support.claude.ai/hc/en-us",
        "https://support.anthropic.com/en/",
        "https://support.anthropic.com/en/articles/8114521-what-is-claude",
        "https://support.anthropic.com/en/articles/9015790-usage-policy-violations",
        "https://support.anthropic.com/en/articles/8356726-how-do-i-delete-my-account",
        "https://privacy.claude.ai/en/articles/11117329-how-can-i-delete-or-rename-a-conversation",
        "https://support.anthropic.com/en/articles/7996866-what-is-claude-pro",
    ],
    "visa": [
        "https://www.visa.co.in/support.html",
        "https://www.visa.co.in/pay-with-visa/find-a-card/credit-cards.html",
        "https://www.visa.co.in/support/consumer/lost-stolen-card.html",
        "https://www.visa.co.in/support/consumer/transaction-disputes.html",
        "https://www.visa.co.in/support/consumer/travel-support.html",
        "https://www.visa.co.in/support/consumer/security.html",
    ]
}

def scrape_all():
    for company, urls in URLS.items():
        folder = f"data/{company}"
        os.makedirs(folder, exist_ok=True)
        corpus = []
        print(f"\nScraping {company}...")
        for url in urls:
            print(f"  {url}")
            result = scrape_page(url, company)
            if result:
                corpus.append(result)
            time.sleep(1.5)
        path = f"{folder}/corpus.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(corpus, f, indent=2, ensure_ascii=False)
        print(f"  Saved {len(corpus)} pages to {path}")
    print("\nScraping complete!")

if __name__ == "__main__":
    scrape_all()