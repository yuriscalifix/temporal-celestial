"""Count total products on KNR website."""
import asyncio
import sys
sys.path.insert(0, 'app')

from scraper.crawler import KNRCrawler

async def count_products():
    print("🔍 Збір всіх URL продуктів (без парсингу)...")
    
    import aiohttp
    crawler = KNRCrawler()
    
    async with aiohttp.ClientSession() as session:
        crawler.session = session
        
        # Phase 1: Discover categories
        print("📂 Виявлення категорій...")
        await crawler.discover_categories()
        print(f"   Знайдено категорій: {len(crawler.category_urls)}")
        
        # Phase 2: Crawl ALL categories
        print("🕸️  Збір URL продуктів з усіх категорій...")
        category_list = list(crawler.category_urls)  # NO LIMIT - all categories
        
        from tqdm.asyncio import tqdm
        tasks = [crawler.crawl_category(url) for url in category_list]
        await tqdm.gather(*tasks, desc="Categories")
        
        print(f"\n✅ ТОЧНА кількість продуктів: {len(crawler.product_urls)}")
        print(f"📊 Унікальних URL: {len(set(crawler.product_urls))}")
        
        # Save URLs to file
        with open('data/all_product_urls.txt', 'w', encoding='utf-8') as f:
            for url in sorted(set(crawler.product_urls)):
                f.write(url + '\n')
        
        print(f"💾 Збережено в: data/all_product_urls.txt")
        
        return len(set(crawler.product_urls))

if __name__ == "__main__":
    total = asyncio.run(count_products())
    print(f"\n{'='*60}")
    print(f"🎯 ПІДСУМОК: На сайті {total} унікальних товарів")
    print(f"{'='*60}")
