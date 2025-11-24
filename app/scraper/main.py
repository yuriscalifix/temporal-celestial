"""Main entry point for KNR scraper."""
import asyncio
import logging
import argparse
from .crawler import KNRCrawler
from .storage import clear_output

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


async def main(limit: int = None, clear: bool = True):
    """Run the scraper."""
    logger.info("KNR Auto Scraper started")
    
    if clear:
        clear_output()
    
    crawler = KNRCrawler()
    await crawler.run(limit=limit)
    
    logger.info("Scraping completed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KNR Auto catalog scraper")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of products to scrape")
    parser.add_argument("--no-clear", action="store_true", help="Don't clear previous results")
    
    args = parser.parse_args()
    
    asyncio.run(main(limit=args.limit, clear=not args.no_clear))
