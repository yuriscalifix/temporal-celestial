"""Manual verification of 404s and working links."""
import asyncio
import aiohttp
from bs4 import BeautifulSoup

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

# 404 URLs from report
URLS_404 = [
    "https://knr.net.ua/ua/zapchastini-do-vantazhivok/jac1/dzerkalo-nizhnye-u-zbori-jac-n120",
    "https://knr.net.ua/ua/zapchastini-do-vantazhivok/jac1/filtr-olivnij-jac-n75120",
    "https://knr.net.ua/ua/shiny-i-diski/avtoshina-21575r16c-kormoran-universalnaya",
]

# Random working URLs to verify
URLS_WORKING = [
    "https://knr.net.ua/ua/rashodniki/avtohimiya/antifriz-temol-extra-g11-sinij-1kg1",
    "https://knr.net.ua/ua/zapchastini-do-vantazhivok/jac1/zapchastini-jac-n56/val-vilok-kpp-v-zbori-z-vilkami-jac-n56",
    "https://knr.net.ua/ua/zapchastini-do-vantazhivok/faw1/amortizator-zadnij-faw-10111",
]

async def check_url(session, url, expected_status):
    """Check URL and extract product info."""
    try:
        async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as response:
            status = response.status
            
            if status == expected_status:
                result = f"✅ {status}"
            else:
                result = f"❌ {status} (очікували {expected_status})"
            
            if status == 200:
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract product name
                h1 = soup.select_one('h1.product-title, h1')
                name = h1.get_text(strip=True) if h1 else "Без назви"
                
                # Extract price
                price_elem = soup.select_one('.product-price, .price-new, [itemprop="price"]')
                price = price_elem.get_text(strip=True) if price_elem else "—"
                
                # Extract stock
                stock_elem = soup.select_one('.stock-status, .availability')
                stock = stock_elem.get_text(strip=True) if stock_elem else "—"
                
                return f"{result}\n   📦 {name}\n   💰 {price}\n   📊 {stock}"
            else:
                return result
                
    except Exception as e:
        return f"⚠️  Error: {str(e)[:50]}"


async def main():
    print("="*70)
    print("🔍 ПЕРЕВІРКА ВАЛІДНОСТІ ПОСИЛАНЬ")
    print("="*70)
    
    async with aiohttp.ClientSession() as session:
        
        print("\n🗑️  ПЕРЕВІРКА 404 ПОСИЛАНЬ (мають бути видалені):\n")
        for i, url in enumerate(URLS_404, 1):
            print(f"{i}. {url}")
            result = await check_url(session, url, 404)
            print(f"   {result}\n")
        
        print("\n" + "="*70)
        print("✅ ПЕРЕВІРКА РОБОЧИХ ПОСИЛАНЬ (мають показувати правильні дані):\n")
        for i, url in enumerate(URLS_WORKING, 1):
            print(f"{i}. {url}")
            result = await check_url(session, url, 200)
            print(f"   {result}\n")
    
    print("="*70)
    print("✅ ВИСНОВОК:")
    print("   • 404 посилання - ВИДАЛЕНІ товари (треба прибрати з каталогу)")
    print("   • 200 посилання - АКТИВНІ товари з правильними даними")
    print("="*70)


if __name__ == "__main__":
    asyncio.run(main())
