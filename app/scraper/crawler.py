"""Async crawler for KNR catalog."""
import asyncio
import aiohttp
import logging
from typing import Set, List, Optional
from .config import BASE_URL, HEADERS, CONCURRENCY_LIMIT, REQUEST_TIMEOUT, RETRY_ATTEMPTS
from .parser import parse_product_page, parse_pagination, parse_category_links
from .storage import save_product, save_meta
from .models import Product, ScrapeMeta
import time

logger = logging.getLogger(__name__)


class KNRCrawler:
    """Async crawler for KNR Auto."""
    
    def __init__(self):
        self.semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)
        self.session: Optional[aiohttp.ClientSession] = None
        self.visited: Set[str] = set()
        self.category_urls: Set[str] = set()
        self.product_urls: Set[str] = set()
        self.products: List[Product] = []
        self.errors: List[str] = []
        self.start_time = time.time()
    
    async def session_context(self):
        """Context manager for session - for updater use."""
        self.session = aiohttp.ClientSession()
        try:
            yield self
        finally:
            if self.session:
                await self.session.aclose()
    
    async def fetch(self, url: str, retry=0) -> str:
        """Fetch URL with retry logic."""
        async with self.semaphore:
            try:
                async with self.session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT) as response:
                    # Handle 404 - product might be deleted
                    if response.status == 404:
                        logger.warning(f"404 Not Found: {url}")
                        self.errors.append(f"404: {url}")
                        return ""
                    
                    # Handle 403 - retry with backoff
                    if response.status == 403 and retry < RETRY_ATTEMPTS:
                        logger.warning(f"403 Forbidden for {url}, retrying... ({retry+1}/{RETRY_ATTEMPTS})")
                        await asyncio.sleep(2 ** retry)
                        return await self.fetch(url, retry + 1)
                    
                    # Other HTTP errors
                    if response.status != 200:
                        logger.error(f"HTTP {response.status} for {url}")
                        self.errors.append(f"HTTP {response.status}: {url}")
                        return ""
                    
                    return await response.text()
                    
            except asyncio.TimeoutError:
                if retry < RETRY_ATTEMPTS:
                    logger.warning(f"Timeout for {url}, retrying... ({retry+1}/{RETRY_ATTEMPTS})")
                    await asyncio.sleep(2 ** retry)
                    return await self.fetch(url, retry + 1)
                else:
                    logger.error(f"Timeout (final) for {url}")
                    self.errors.append(f"Timeout: {url}")
                    return ""
            except Exception as e:
                logger.error(f"Error fetching {url}: {e}")
                self.errors.append(f"Error: {url} - {str(e)}")
                return ""
    
    async def discover_categories(self):
        """Discover all category URLs."""
        logger.info("Discovering categories...")
        html = await self.fetch(BASE_URL)
        if not html:
            logger.error("Failed to fetch home page")
            return
        
        categories = parse_category_links(html, BASE_URL)
        logger.info(f"Found {len(categories)} main categories")
        
        for name, url in categories:
            if url not in self.visited:
                self.category_urls.add(url)
                logger.debug(f"Category: {name} -> {url}")
    
    async def crawl_category(self, url: str):
        """Crawl a category page and its pagination."""
        if url in self.visited:
            return
        self.visited.add(url)
        
        logger.info(f"Crawling category: {url}")
        html = await self.fetch(url)
        if not html:
            return
        
        # Extract product URLs
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        for product_card in soup.select('div.ds-module-item'):
            link = product_card.select_one('a.ds-module-title')
            if link:
                product_url = link.get('href', '')
                if product_url:
                    if not product_url.startswith('http'):
                        product_url = BASE_URL.rstrip('/') + product_url
                    self.product_urls.add(product_url)
        
        # Extract pagination
        pagination_urls = parse_pagination(html, url)
        for page_url in pagination_urls:
            if page_url not in self.visited:
                self.category_urls.add(page_url)
    
    async def scrape_product(self, url: str):
        """Scrape a single product page."""
        if url in self.visited:
            return
        self.visited.add(url)
        
        html = await self.fetch(url)
        if not html:
            # Empty response (404 or error) - skip
            return
        
        product = parse_product_page(html, url)
        if product:
            self.products.append(product)
            save_product(product)
            
            if len(self.products) % 100 == 0:
                logger.info(f"Scraped {len(self.products)} products...")
        else:
            logger.warning(f"Failed to parse product: {url}")
    
    async def run(self, limit: int = None):
        """Run the full scraping process."""
        from tqdm.asyncio import tqdm
        
        async with aiohttp.ClientSession() as session:
            self.session = session
            
            # Phase 1: Discover categories
            logger.info("🔍 Discovering categories...")
            await self.discover_categories()
            logger.info(f"📂 Found {len(self.category_urls)} categories")
            
            # Phase 2: Crawl all categories
            logger.info("🕸️  Crawling categories for product URLs...")
            category_tasks = [self.crawl_category(url) for url in list(self.category_urls)]
            await tqdm.gather(*category_tasks, desc="Categories")
            
            logger.info(f"🔗 Found {len(self.product_urls)} product URLs")
            
            # Phase 3: Scrape products with progress bar
            product_list = list(self.product_urls)
            if limit:
                product_list = product_list[:limit]
            
            logger.info(f"⚡ Scraping {len(product_list)} products with {CONCURRENCY_LIMIT} parallel workers...")
            
            # Create tasks with progress bar
            tasks = [self.scrape_product(url) for url in product_list]
            for f in tqdm.as_completed(tasks, total=len(tasks), desc="Products", unit="item"):
                await f
            
            # Save metadata
            duration = time.time() - self.start_time
            meta = ScrapeMeta(
                total_products=len(self.products),
                scrape_duration_seconds=duration,
                errors=self.errors
            )
            save_meta(meta)
            
            logger.info(f"✅ Scraping complete! {len(self.products)} products in {duration:.2f}s")
            logger.info(f"⚠️  Errors: {len(self.errors)}")
            if self.errors:
                logger.info(f"📋 First 5 errors: {self.errors[:5]}")
