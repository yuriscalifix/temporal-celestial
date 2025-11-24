"""Update catalog.md with fresh data - prices, stock, remove 404s."""
import asyncio
import json
import re
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import aiohttp
from bs4 import BeautifulSoup
from tqdm.asyncio import tqdm

# Import our existing parser
import sys
sys.path.insert(0, 'app')
from scraper.parser import parse_product_page
from scraper.config import HEADERS, REQUEST_TIMEOUT


class CatalogUpdater:
    """Update catalog.md with fresh data from website."""
    
    def __init__(self):
        self.catalog_path = Path("app/repositories/catalog.md")
        self.session: Optional[aiohttp.ClientSession] = None
        self.semaphore = asyncio.Semaphore(30)  # 30 concurrent requests
        
        self.updated_products = {}
        self.deleted_urls = []
        self.errors = []
        
    async def fetch_product(self, url: str) -> Optional[Dict]:
        """Fetch product data from URL."""
        async with self.semaphore:
            try:
                async with self.session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status == 404:
                        self.deleted_urls.append(url)
                        return None
                    
                    if response.status != 200:
                        self.errors.append(f"HTTP {response.status}: {url}")
                        return None
                    
                    html = await response.text()
                    product = parse_product_page(html, url)
                    
                    if product:
                        return {
                            'url': url,
                            'name': product.name,
                            'price': product.price,
                            'price_old': product.price_old,
                            'stock_status': product.stock_status,
                            'stock_available': product.stock_available,
                            'sku': product.sku,
                            'model': product.model,
                            'brand': product.brand,
                            'images': product.images,
                            'description': product.description,
                            'attributes': product.attributes,
                        }
                    return None
                    
            except asyncio.TimeoutError:
                self.errors.append(f"Timeout: {url}")
                return None
            except Exception as e:
                self.errors.append(f"Error {url}: {str(e)}")
                return None
    
    async def update_all_products(self):
        """Fetch fresh data for all products."""
        print("📖 Читання catalog.md...")
        
        with open(self.catalog_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract all unique URLs
        url_pattern = r'https://knr\.net\.ua/ua/[^\s\)\]">]+'
        all_urls = set(re.findall(url_pattern, content))
        
        print(f"🔗 Знайдено {len(all_urls)} унікальних URL")
        print(f"⏳ Оновлення даних (це займе ~10-15 хвилин)...\n")
        
        async with aiohttp.ClientSession() as session:
            self.session = session
            
            tasks = [self.fetch_product(url) for url in all_urls]
            
            results = []
            for f in tqdm.as_completed(tasks, total=len(tasks), desc="Оновлення товарів", unit="товар"):
                result = await f
                if result:
                    results.append(result)
        
        # Index by URL
        for product in results:
            self.updated_products[product['url']] = product
        
        print(f"\n✅ Оновлено: {len(self.updated_products)} товарів")
        print(f"🗑️  Видалено (404): {len(self.deleted_urls)} товарів")
        print(f"⚠️  Помилки: {len(self.errors)}")
    
    def format_price(self, price: Optional[float]) -> str:
        """Format price in Ukrainian format."""
        if not price:
            return "—"
        # Format with spaces as thousand separator
        return f"{price:,.2f} UAH".replace(",", " ").replace(".00", ",00")
    
    def update_markdown_content(self) -> str:
        """Update markdown content with fresh data."""
        print("\n📝 Оновлення markdown файлу...")
        
        with open(self.catalog_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        updated_content = content
        update_count = 0
        
        # Update each product occurrence
        for url, product in self.updated_products.items():
            escaped_url = re.escape(url)
            
            # Update price in tables (format: | X,XXX.XX UAH |)
            price_str = self.format_price(product['price'])
            
            # Pattern: |...|[LINK](URL)|...| PRICE |...| STOCK |...|
            # Update price in table rows
            table_pattern = rf'(\|\s*\d+\s*\|\s*\[.*?\]\({escaped_url}\).*?\|\s*)[^\|]+(\s*\|\s*)([^|]+)(\s*\|)'
            
            def replace_table(match):
                nonlocal update_count
                update_count += 1
                stock_icon = "✅ В наявності" if product['stock_available'] else "🔴 Під замовлення"
                return f"{match.group(1)}{price_str}{match.group(2)}{stock_icon}{match.group(4)}"
            
            updated_content = re.sub(table_pattern, replace_table, updated_content)
            
            # Update price in details sections
            price_detail_pattern = rf'(- \*\*Ціна:\*\* )[^\n]+'
            # Use a lambda to avoid \1 being interpreted as a backreference with digits from price_str
            updated_content = re.sub(
                price_detail_pattern,
                lambda m: f"{m.group(1)}{price_str}",
                updated_content,
            )
            
            # Update stock in details
            stock_str = "✅ В наявності" if product['stock_available'] else "🔴 Під замовлення"
            stock_detail_pattern = r'(- \*\*Наявність:\*\* )[^\n]+'
            updated_content = re.sub(
                stock_detail_pattern,
                lambda m: f"{m.group(1)}{stock_str}",
                updated_content,
            )
        
        # Remove 404 products
        print(f"\n🗑️  Видалення {len(self.deleted_urls)} товарів (404)...")
        
        for url in self.deleted_urls:
            escaped_url = re.escape(url)
            
            # Remove table row
            table_row_pattern = rf'\|\s*\d+\s*\|[^|]*\[.*?\]\({escaped_url}\)[^|]*\|[^|]*\|[^|]*\|[^|]*\|\s*\n'
            updated_content = re.sub(table_row_pattern, '', updated_content)
            
            # Remove details section
            details_pattern = rf'<details>.*?{escaped_url}.*?</details>\s*\n*'
            updated_content = re.sub(details_pattern, '', updated_content, flags=re.DOTALL)
        
        # Update metadata at the top
        today = datetime.now().strftime("%Y-%m-%d %H:%M")
        updated_content = re.sub(
            r'- \*\*Дата генерації:\*\* [^\n]+',
            f'- **Дата генерації:** {today} UTC',
            updated_content
        )
        
        active_products = len(self.updated_products)
        updated_content = re.sub(
            r'- \*\*Загальна кількість товарів:\*\* \d+',
            f'- **Загальна кількість товарів:** {active_products}',
            updated_content
        )
        
        print(f"✅ Оновлено {update_count} записів у таблицях")
        
        return updated_content
    
    async def run(self):
        """Run full update process."""
        print("="*60)
        print("🔄 ОНОВЛЕННЯ КАТАЛОГУ KNR AUTO")
        print("="*60)
        print(f"📅 Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        
        # Step 1: Fetch fresh data
        await self.update_all_products()
        
        # Step 2: Update markdown
        updated_content = self.update_markdown_content()
        
        # Step 3: Backup old file
        backup_path = self.catalog_path.with_suffix(f'.backup.{datetime.now().strftime("%Y%m%d_%H%M%S")}.md')
        with open(self.catalog_path, 'r', encoding='utf-8') as f:
            old_content = f.read()
        
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(old_content)
        
        print(f"💾 Backup збережено: {backup_path.name}")
        
        # Step 4: Save updated file
        with open(self.catalog_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        print(f"✅ Оновлений каталог збережено: {self.catalog_path}")
        
        # Step 5: Save update report
        report = {
            'updated_at': datetime.now().isoformat(),
            'total_products': len(self.updated_products),
            'deleted_products': len(self.deleted_urls),
            'errors': len(self.errors),
            'deleted_urls': self.deleted_urls,
            'error_samples': self.errors[:20],
        }
        
        report_path = Path('data/catalog_update_report.json')
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"📋 Звіт збережено: {report_path}")
        
        print("\n" + "="*60)
        print("✅ ОНОВЛЕННЯ ЗАВЕРШЕНО!")
        print("="*60)
        print(f"📦 Активних товарів: {len(self.updated_products)}")
        print(f"🗑️  Видалено: {len(self.deleted_urls)}")
        print(f"⚠️  Помилок: {len(self.errors)}")
        print("="*60)


async def main():
    updater = CatalogUpdater()
    await updater.run()


if __name__ == "__main__":
    asyncio.run(main())
