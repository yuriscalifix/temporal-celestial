"""Validate catalog.md - check for duplicates and 404 errors."""
import re
import asyncio
import aiohttp
from collections import Counter
from typing import Set, List, Tuple

async def check_url(session: aiohttp.ClientSession, url: str, semaphore: asyncio.Semaphore) -> Tuple[str, int]:
    """Check if URL is valid (returns status code)."""
    async with semaphore:
        try:
            async with session.head(url, timeout=aiohttp.ClientTimeout(total=10), allow_redirects=True) as response:
                return (url, response.status)
        except Exception as e:
            return (url, 0)  # 0 = error

async def validate_catalog():
    """Validate all URLs in catalog.md."""
    print("📖 Читання catalog.md...")
    
    with open('app/repositories/catalog.md', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract all URLs using regex
    # Pattern: https://knr.net.ua/ua/...
    url_pattern = r'https://knr\.net\.ua/ua/[^\s\)\]">]+'
    all_urls = re.findall(url_pattern, content)
    
    print(f"🔗 Знайдено посилань: {len(all_urls)}")
    
    # Check for duplicates
    url_counts = Counter(all_urls)
    duplicates = {url: count for url, count in url_counts.items() if count > 1}
    unique_urls = list(url_counts.keys())
    
    print(f"✨ Унікальних URL: {len(unique_urls)}")
    
    if duplicates:
        print(f"\n⚠️  ДУБЛІКАТИ знайдено: {len(duplicates)}")
        print(f"   Топ-10 дублікатів:")
        for url, count in sorted(duplicates.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"   - {count}x: {url}")
    else:
        print("✅ Дублікатів немає!")
    
    # Check for 404s
    print(f"\n🔍 Перевірка {len(unique_urls)} URL на 404 (це займе ~5-10 хвилин)...")
    
    semaphore = asyncio.Semaphore(20)  # 20 concurrent requests
    
    async with aiohttp.ClientSession() as session:
        tasks = [check_url(session, url, semaphore) for url in unique_urls]
        
        # Process with progress
        from tqdm.asyncio import tqdm
        results = []
        for f in tqdm.as_completed(tasks, total=len(tasks), desc="Checking URLs", unit="url"):
            result = await f
            results.append(result)
    
    # Analyze results
    status_counts = Counter(status for _, status in results)
    errors_404 = [url for url, status in results if status == 404]
    errors_other = [url for url, status in results if status not in [200, 301, 302, 404] and status != 0]
    network_errors = [url for url, status in results if status == 0]
    
    print(f"\n📊 РЕЗУЛЬТАТИ ПЕРЕВІРКИ:")
    print(f"{'='*60}")
    print(f"✅ 200 OK: {status_counts.get(200, 0)}")
    print(f"🔀 301/302 Redirect: {status_counts.get(301, 0) + status_counts.get(302, 0)}")
    print(f"❌ 404 Not Found: {len(errors_404)}")
    print(f"⚠️  Інші помилки: {len(errors_other)}")
    print(f"🌐 Мережеві помилки: {len(network_errors)}")
    print(f"{'='*60}")
    
    if errors_404:
        print(f"\n🗑️  404 ПОМИЛКИ ({len(errors_404)} товарів видалено):")
        for url in errors_404[:20]:
            print(f"   - {url}")
        if len(errors_404) > 20:
            print(f"   ... та ще {len(errors_404) - 20}")
    
    # Final summary
    print(f"\n{'='*60}")
    print(f"📈 ПІДСУМОК:")
    print(f"{'='*60}")
    print(f"Всього посилань у catalog.md: {len(all_urls)}")
    print(f"Унікальних URL: {len(unique_urls)}")
    print(f"Дублікатів: {len(all_urls) - len(unique_urls)}")
    print(f"Видалених товарів (404): {len(errors_404)}")
    print(f"Актуальних товарів: {len(unique_urls) - len(errors_404)}")
    print(f"{'='*60}")
    
    # Save report
    with open('data/catalog_validation_report.txt', 'w', encoding='utf-8') as f:
        f.write(f"Catalog Validation Report\n")
        f.write(f"{'='*60}\n\n")
        f.write(f"Total URLs: {len(all_urls)}\n")
        f.write(f"Unique URLs: {len(unique_urls)}\n")
        f.write(f"Duplicates: {len(all_urls) - len(unique_urls)}\n")
        f.write(f"404 Errors: {len(errors_404)}\n")
        f.write(f"Active products: {len(unique_urls) - len(errors_404)}\n\n")
        
        if duplicates:
            f.write(f"\nDUPLICATES:\n")
            for url, count in sorted(duplicates.items(), key=lambda x: x[1], reverse=True):
                f.write(f"{count}x: {url}\n")
        
        if errors_404:
            f.write(f"\n404 ERRORS:\n")
            for url in errors_404:
                f.write(f"{url}\n")
    
    print(f"\n💾 Звіт збережено: data/catalog_validation_report.txt")

if __name__ == "__main__":
    asyncio.run(validate_catalog())
