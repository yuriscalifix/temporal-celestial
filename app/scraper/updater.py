"""Catalog updater - incrementally updates prices, stock, and finds new products."""
import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Tuple
from .crawler import KNRCrawler
from .models import Product

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class CatalogUpdater:
    """Updates existing catalog with fresh data from website."""
    
    def __init__(self, catalog_file: str = "data/catalog/all_products.jsonl"):
        self.catalog_file = Path(catalog_file)
        self.existing_products: Dict[str, Product] = {}
        self.new_products: List[Product] = []
        self.updated_products: List[Tuple[Product, Product]] = []  # (old, new)
        self.deleted_product_ids: Set[str] = set()
        
    def load_existing_catalog(self):
        """Load existing products from JSONL."""
        if not self.catalog_file.exists():
            logger.warning(f"Catalog file not found: {self.catalog_file}")
            return
        
        with open(self.catalog_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    product = Product(**data)
                    self.existing_products[product.id] = product
        
        logger.info(f"📚 Loaded {len(self.existing_products)} existing products")
    
    def compare_products(self, old: Product, new: Product) -> Dict[str, Tuple]:
        """Compare two products and return changes."""
        changes = {}
        
        # Check price change
        if old.price != new.price:
            changes['price'] = (old.price, new.price)
        
        # Check stock status
        if old.stock_status != new.stock_status or old.stock_available != new.stock_available:
            changes['stock'] = (
                f"{old.stock_status} ({'available' if old.stock_available else 'unavailable'})",
                f"{new.stock_status} ({'available' if new.stock_available else 'unavailable'})"
            )
        
        # Check name change (rare but possible)
        if old.name != new.name:
            changes['name'] = (old.name, new.name)
        
        # Check images change
        if set(old.images) != set(new.images):
            changes['images'] = (len(old.images), len(new.images))
        
        return changes
    
    async def update_catalog(self):
        """Run full update process."""
        logger.info("🔄 Starting catalog update...")
        
        # Load existing catalog
        self.load_existing_catalog()
        
        # Scrape fresh data
        logger.info("🕷️  Scraping fresh data from website...")
        crawler = KNRCrawler()
        
        async with crawler.session_context():
            # Discover categories
            await crawler.discover_categories()
            logger.info(f"📂 Found {len(crawler.category_urls)} categories")
            
            # Collect product URLs
            from tqdm.asyncio import tqdm
            category_tasks = [crawler.crawl_category(url) for url in list(crawler.category_urls)]
            await tqdm.gather(*category_tasks, desc="Collecting URLs")
            
            logger.info(f"🔗 Found {len(crawler.product_urls)} product URLs")
            
            # Scrape all products
            product_list = list(crawler.product_urls)
            tasks = [crawler.scrape_product(url) for url in product_list]
            
            for f in tqdm.as_completed(tasks, total=len(tasks), desc="Scraping"):
                await f
        
        fresh_products = {p.id: p for p in crawler.products}
        logger.info(f"✅ Scraped {len(fresh_products)} products")
        
        # Compare and categorize
        self._categorize_changes(fresh_products)
        
        # Report changes
        self._report_changes()
        
        # Save updated catalog
        self._save_updated_catalog(fresh_products)
    
    def _categorize_changes(self, fresh_products: Dict[str, Product]):
        """Categorize products into new, updated, deleted."""
        existing_ids = set(self.existing_products.keys())
        fresh_ids = set(fresh_products.keys())
        
        # New products
        new_ids = fresh_ids - existing_ids
        self.new_products = [fresh_products[pid] for pid in new_ids]
        
        # Deleted products
        self.deleted_product_ids = existing_ids - fresh_ids
        
        # Updated products
        common_ids = existing_ids & fresh_ids
        for pid in common_ids:
            old = self.existing_products[pid]
            new = fresh_products[pid]
            changes = self.compare_products(old, new)
            if changes:
                self.updated_products.append((old, new))
    
    def _report_changes(self):
        """Print detailed change report."""
        logger.info(f"\n{'='*60}")
        logger.info("📊 ЗВІТ ПРО ОНОВЛЕННЯ КАТАЛОГУ")
        logger.info(f"{'='*60}")
        
        # New products
        logger.info(f"\n🆕 Нові товари: {len(self.new_products)}")
        if self.new_products and len(self.new_products) <= 20:
            for p in self.new_products[:20]:
                logger.info(f"  + {p.name} ({p.price} грн)")
        
        # Updated products
        logger.info(f"\n🔄 Оновлені товари: {len(self.updated_products)}")
        price_changes = 0
        stock_changes = 0
        
        for old, new in self.updated_products:
            changes = self.compare_products(old, new)
            if 'price' in changes:
                price_changes += 1
                old_price, new_price = changes['price']
                diff = new_price - old_price
                symbol = "📈" if diff > 0 else "📉"
                logger.info(f"  {symbol} {new.name}: {old_price} → {new_price} грн ({diff:+.0f} грн)")
            
            if 'stock' in changes:
                stock_changes += 1
                old_stock, new_stock = changes['stock']
                logger.info(f"  📦 {new.name}: {old_stock} → {new_stock}")
        
        logger.info(f"\n  Змін цін: {price_changes}")
        logger.info(f"  Змін наявності: {stock_changes}")
        
        # Deleted products
        logger.info(f"\n🗑️  Видалені товари: {len(self.deleted_product_ids)}")
        if self.deleted_product_ids and len(self.deleted_product_ids) <= 10:
            for pid in list(self.deleted_product_ids)[:10]:
                old = self.existing_products[pid]
                logger.info(f"  - {old.name}")
        
        logger.info(f"\n{'='*60}")
    
    def _save_updated_catalog(self, fresh_products: Dict[str, Product]):
        """Save updated catalog to file."""
        # Backup old catalog
        if self.catalog_file.exists():
            backup_file = self.catalog_file.with_suffix(f'.backup.{datetime.now().strftime("%Y%m%d_%H%M%S")}.jsonl')
            self.catalog_file.rename(backup_file)
            logger.info(f"💾 Backup saved: {backup_file}")
        
        # Write updated catalog
        with open(self.catalog_file, 'w', encoding='utf-8') as f:
            for product in sorted(fresh_products.values(), key=lambda p: p.id):
                f.write(json.dumps(product.dict(), ensure_ascii=False) + '\n')
        
        logger.info(f"✅ Updated catalog saved: {self.catalog_file}")
        
        # Save change log
        changelog_file = self.catalog_file.parent / 'changelog.json'
        changelog = {
            'updated_at': datetime.now().isoformat(),
            'new_products': len(self.new_products),
            'updated_products': len(self.updated_products),
            'deleted_products': len(self.deleted_product_ids),
            'total_products': len(fresh_products),
            'new_product_ids': [p.id for p in self.new_products],
            'deleted_product_ids': list(self.deleted_product_ids),
        }
        
        with open(changelog_file, 'w', encoding='utf-8') as f:
            json.dump(changelog, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📋 Changelog saved: {changelog_file}")


async def main():
    """Run catalog update."""
    updater = CatalogUpdater()
    await updater.update_catalog()


if __name__ == "__main__":
    asyncio.run(main())
