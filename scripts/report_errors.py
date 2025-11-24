"""Report URLs that cause errors during fetching/parsing.
The script:
1. Reads app/repositories/catalog.md and extracts all unique product URLs.
2. Performs an async GET request (HEAD could be enough, but we also parse the page).
3. Records:
   - HTTP status != 200 (including 404, 429, 500, etc.)
   - Timeout errors
   - Parsing errors raised by scraper.parser.parse_product_page
4. Saves a JSON report to data/catalog_errors_report.json with the list of error entries.
"""
import asyncio
import json
import re
from pathlib import Path
from typing import List, Dict
import aiohttp
from bs4 import BeautifulSoup

# Project imports – make sure the scraper package is on sys.path
import sys
sys.path.insert(0, "app")
from scraper.parser import parse_product_page
from scraper.config import HEADERS, REQUEST_TIMEOUT

CATALOG_PATH = Path("app/repositories/catalog.md")
REPORT_PATH = Path("data/catalog_errors_report.json")

URL_REGEX = r"https://knr\.net\.ua/ua/[^\s)\]\>]+"

async def fetch_and_check(session: aiohttp.ClientSession, url: str) -> Dict:
    """Fetch the URL and try to parse it. Return a dict with possible error info."""
    result = {"url": url, "status": None, "error": None}
    try:
        async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            result["status"] = resp.status
            if resp.status != 200:
                # No need to parse further – record HTTP error
                result["error"] = f"HTTP {resp.status}"
                return result
            # 200 – try to parse the HTML
            html = await resp.text()
            try:
                product = parse_product_page(html, url)
                if not product:
                    result["error"] = "parse returned None"
            except Exception as e:
                result["error"] = f"parse error: {type(e).__name__}: {str(e)[:120]}"
    except asyncio.TimeoutError:
        result["error"] = "timeout"
    except Exception as e:
        result["error"] = f"request error: {type(e).__name__}: {str(e)[:120]}"
    return result

async def main():
    content = CATALOG_PATH.read_text(encoding="utf-8")
    urls = set(re.findall(URL_REGEX, content))
    print(f"🔎 Found {len(urls)} unique URLs in catalog.md")

    async with aiohttp.ClientSession() as session:
        tasks = [fetch_and_check(session, u) for u in urls]
        errors: List[Dict] = []
        for fut in asyncio.as_completed(tasks):
            res = await fut
            if res["error"]:
                errors.append(res)

    print(f"⚠️  Collected {len(errors)} error entries")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump({"total_urls": len(urls), "error_count": len(errors), "errors": errors}, f, ensure_ascii=False, indent=2)
    print(f"📄 Report written to {REPORT_PATH}")

if __name__ == "__main__":
    asyncio.run(main())
