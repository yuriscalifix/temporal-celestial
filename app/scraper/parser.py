"""Enhanced HTML parsing with JSON-LD support."""
import re
import json
from typing import Dict, List, Optional, Tuple
from bs4 import BeautifulSoup
from .models import Product
import logging
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

HOME_LABELS = {"", "головна", "головна сторінка", "главная", "home", "старт", "catalog", "каталог"}

AVAILABILITY_MAP = {
    "https://schema.org/instock": "✅ В наявності",
    "https://schema.org/preorder": "Під замовлення",
    "https://schema.org/outofstock": "Немає на складі",
    "https://schema.org/discontinued": "Знято з виробництва",
}


def _clean_spaces(text: str) -> str:
    """Remove extra whitespace."""
    return re.sub(r'\s+', ' ', text).strip()


def _to_float(value: Optional[str]) -> Optional[float]:
    """Convert string to float, handling various formats."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    normalized = str(value).replace('\xa0', ' ')
    match = re.search(r'[-+]?\d+(?:[.,]\d+)?', normalized)
    if not match:
        return None
    number = match.group(0).replace(',', '.')
    try:
        return float(number)
    except ValueError:
        return None


def parse_price(text: str) -> Optional[float]:
    """Extract price from text like '15 530 UAH' or '151,00 грн'."""
    return _to_float(text)


def _extract_json_ld(soup: BeautifulSoup) -> Optional[Dict]:
    """Extract JSON-LD structured data from page."""
    for script in soup.find_all("script", type="application/ld+json"):
        content = script.string
        if not content:
            continue
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            if data.get("@type") == "Product":
                return data
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and item.get("@type") == "Product":
                    return item
    return None


def _extract_breadcrumbs(soup: BeautifulSoup) -> List[str]:
    """Extract breadcrumb navigation."""
    crumbs: List[str] = []
    for selector in ("ul.breadcrumb a", "nav.breadcrumb a", ".breadcrumb a", "div.bread-crumbs a"):
        for a in soup.select(selector):
            text = _clean_spaces(a.get_text(" ", strip=True))
            if text and text.lower() not in HOME_LABELS:
                crumbs.append(text)
    
    # Current page often in <li class="active">
    for li in soup.select("ul.breadcrumb li.active, nav.breadcrumb li.active, .breadcrumb li.active"):
        text = _clean_spaces(li.get_text(" ", strip=True))
        if text and text.lower() not in HOME_LABELS:
            if text not in crumbs:
                crumbs.append(text)
    
    return list(dict.fromkeys(crumbs))


def _extract_description(soup: BeautifulSoup) -> str:
    """Extract product description."""
    description_candidates = [
        soup.select_one("div#tab-description"),
        soup.select_one("div#description"),
        soup.select_one("div.product-description"),
        soup.select_one("div.ds-product-description"),
    ]
    for candidate in description_candidates:
        if candidate:
            text = _clean_spaces(candidate.get_text(" ", strip=True))
            if len(text) > 20:
                return text
    
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc and meta_desc.get("content"):
        return _clean_spaces(meta_desc["content"])
    
    paragraphs = soup.select("div.product-description p, div#tab-description p, article p")
    for p in paragraphs:
        text = _clean_spaces(p.get_text(" ", strip=True))
        if len(text) > 20:
            return text
    
    return ""


def _collect_images(json_ld: Optional[Dict], soup: BeautifulSoup, page_url: str) -> List[str]:
    """Collect all product images."""
    images: List[str] = []
    
    # From JSON-LD
    if json_ld and json_ld.get("image"):
        img_data = json_ld["image"]
        if isinstance(img_data, str):
            images.append(urljoin(page_url, img_data))
        elif isinstance(img_data, list):
            for entry in img_data:
                if isinstance(entry, str):
                    images.append(urljoin(page_url, entry))
                elif isinstance(entry, dict) and entry.get("url"):
                    images.append(urljoin(page_url, entry["url"]))
    
    # From HTML
    for img in soup.select(
        "div.product-images img, div.ds-product-gallery img, div.product_gallery img, "
        "div.avg-item img, .ds-image-additional img, img[itemprop='image']"
    ):
        src = img.get("data-src") or img.get("src")
        if src and 'catalog' in src:
            images.append(urljoin(page_url, src))
    
    return list(dict.fromkeys(images))


def parse_product_page(html: str, url: str) -> Optional[Product]:
    """Parse full product page with JSON-LD support."""
    soup = BeautifulSoup(html, 'html.parser')
    json_ld = _extract_json_ld(soup)
    
    # Extract product ID from URL (last part of slug)
    product_id = url.rstrip('/').split('/')[-1]
    if not product_id:
        logger.warning(f"Could not extract product ID from {url}")
        return None
    
    # Name - from JSON-LD or H1
    name = None
    if json_ld:
        name = json_ld.get("name")
    if not name:
        h1 = soup.find("h1")
        name = _clean_spaces(h1.get_text(" ", strip=True)) if h1 else ""
    
    if not name:
        logger.warning(f"Missing name for {url}")
        return None
    
    # Price - from JSON-LD or HTML
    price = None
    price_currency = "UAH"
    if json_ld and json_ld.get("offers"):
        offers = json_ld["offers"]
        price = _to_float(offers.get("price"))
        price_currency = offers.get("priceCurrency", "UAH")
    
    if price is None:
        price_selectors = [
            ".ds-price-new", ".product-price", ".price-new",
            "span.price", "[itemprop='price']", "[data-price]"
        ]
        for selector in price_selectors:
            price_el = soup.select_one(selector)
            if price_el:
                price = parse_price(price_el.get_text())
                if price and price > 0:
                    break
    
    if not price:
        price = 0.0
    
    # SKU - multiple sources
    sku = None
    if json_ld:
        sku = json_ld.get("productID") or json_ld.get("sku") or json_ld.get("model")
    
    if not sku:
        sku_selectors = [
            "span[itemprop='sku']", ".product-sku", ".sku",
            ".article b", ".product-article", ".goods-article b"
        ]
        for selector in sku_selectors:
            sku_el = soup.select_one(selector)
            if sku_el:
                sku_text = _clean_spaces(sku_el.get_text())
                sku_text = re.sub(r'^(SKU|Код|Артикул|Модель):\s*', '', sku_text, flags=re.IGNORECASE)
                if sku_text and len(sku_text) > 2:
                    sku = sku_text
                    break
    
    # Try from hidden input
    if not sku:
        pid_input = soup.select_one("input[name='product_id']")
        if pid_input and pid_input.get("value"):
            sku = pid_input["value"].strip()
    
    # Description
    description = _extract_description(soup)
    
    # Try extracting SKU from first part of description if still missing
    if not sku and description:
        desc_first = description[:200]
        sku_pattern = re.search(r'\b([A-Z0-9]{5,}[-]?[A-Z0-9]*)\b', desc_first, re.IGNORECASE)
        if sku_pattern:
            potential_sku = sku_pattern.group(1)
            if len(potential_sku) > 4 and potential_sku.upper() not in ['КИТАЙ', 'CHINA', 'ORIGINAL']:
                sku = potential_sku
    
    # Stock/Availability - from JSON-LD or HTML
    stock_available = False
    stock_status = "Статус не вказано"
    
    if json_ld and json_ld.get("offers"):
        availability_url = json_ld["offers"].get("availability")
        if availability_url:
            stock_status = AVAILABILITY_MAP.get(availability_url, "Невідомо")
            stock_available = "наявності" in stock_status.lower()
    
    if stock_status == "Статус не вказано":
        stock_selectors = [
            ".ds-product-main-stock", ".product-stock", ".ib-stock",
            "[data-stock-status]", ".stock", "[itemprop='availability']"
        ]
        for selector in stock_selectors:
            stock_el = soup.select_one(selector)
            if stock_el:
                stock_text = _clean_spaces(stock_el.get_text())
                if stock_text:
                    stock_status = stock_text
                    if "наявності" in stock_text.lower():
                        stock_available = True
                        stock_status = "✅ В наявності"
                    break
    
    # Images
    images = _collect_images(json_ld, soup, url)
    
    # Category breadcrumbs
    category_path = _extract_breadcrumbs(soup)
    
    # Brand from JSON-LD or parsing
    brand = None
    if json_ld:
        brand_data = json_ld.get("brand")
        if isinstance(brand_data, dict):
            brand = brand_data.get("name")
        elif isinstance(brand_data, str):
            brand = brand_data
    
    if not brand:
        brands = ['JAC', 'FAW', 'Foton', 'DF', 'Dongfeng', 'Great Wall', 'Haval', 'BYD', 'YUEJIN', 'BAW']
        combined_text = ' '.join(category_path + [name]).lower()
        for b in brands:
            if b.lower() in combined_text:
                brand = b
                break
    
    # Model from categories or name
    model = None
    if json_ld:
        model = json_ld.get("model")
    
    if not model:
        for cat in category_path:
            model_match = re.search(
                r'(1020K?|1045K?|N\d+|J\d+|S\d+|H\d+|T\d+|X\d+|Besturn|Jolion)',
                cat, re.IGNORECASE
            )
            if model_match:
                model = model_match.group(1).upper()
                break
    
    if not model:
        model_match = re.search(
            r'(1020K?|1045K?|N\d+|J\d+|S\d+|H\d+|T\d+|X\d+)',
            name, re.IGNORECASE
        )
        if model_match:
            model = model_match.group(1).upper()
    
    # If still no model, use last category
    if not model and category_path:
        model = category_path[-1]
    
    return Product(
        id=product_id,
        sku=sku,
        name=name,
        url=url,
        price=price,
        price_old=None,
        stock_status=stock_status,
        stock_available=stock_available,
        images=images,
        description=description,
        attributes={},
        category_path=category_path,
        brand=brand,
        model=model
    )


def parse_pagination(html: str, current_url: str) -> List[str]:
    """Extract pagination URLs."""
    soup = BeautifulSoup(html, 'html.parser')
    urls = []
    
    for link in soup.select('.pagination a'):
        href = link.get('href', '')
        if href and 'page=' in href:
            if href.startswith('http'):
                urls.append(href)
            else:
                base = current_url.split('?')[0]
                urls.append(base + '?' + href.split('?')[1])
    
    return list(set(urls))


def parse_category_links(html: str, base_url: str) -> List[Tuple[str, str]]:
    """Extract ALL category links from site - cars, trucks, buses, consumables, tires."""
    soup = BeautifulSoup(html, 'html.parser')
    categories = []
    
    # Broader patterns to catch ALL categories
    category_patterns = [
        'zapchastini',      # parts
        'rashodniki',       # consumables
        'shini',            # tires
        'diski',            # wheels
        'aksesuary',        # accessories
    ]
    
    # Find all links
    for link in soup.find_all('a', href=True):
        href = link['href']
        name = link.get_text(strip=True)
        
        # Check if URL matches any category pattern
        if name and any(pattern in href.lower() for pattern in category_patterns):
            # Make absolute URL
            if not href.startswith('http'):
                url = base_url.rstrip('/') + href
            else:
                url = href
            
            # Avoid duplicates and homepage
            if url not in [c[1] for c in categories] and url != base_url:
                categories.append((name, url))
                logger.debug(f"Found category: {name} -> {url}")
    
    return categories
