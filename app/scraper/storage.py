"""Storage logic for scraped data."""
import json
from pathlib import Path
from .models import Product, ScrapeMeta
from .config import OUTPUT_DIR
import logging

logger = logging.getLogger(__name__)


def ensure_output_dir():
    """Create output directory if it doesn't exist."""
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    Path(OUTPUT_DIR, "categories").mkdir(exist_ok=True)


def save_product(product: Product):
    """Save product to JSONL file."""
    ensure_output_dir()
    
    # Save to main file
    main_file = Path(OUTPUT_DIR) / "all_products.jsonl"
    with open(main_file, 'a', encoding='utf-8') as f:
        f.write(product.model_dump_json() + '\n')
    
    # Save to category file if brand is known
    if product.brand:
        category_dir = Path(OUTPUT_DIR) / "categories" / product.brand.lower().replace(' ', '_')
        category_dir.mkdir(parents=True, exist_ok=True)
        
        category_file = category_dir / f"{product.model or 'general'}.jsonl".replace(' ', '_').lower()
        with open(category_file, 'a', encoding='utf-8') as f:
            f.write(product.model_dump_json() + '\n')


def save_meta(meta: ScrapeMeta):
    """Save scraping metadata."""
    ensure_output_dir()
    meta_file = Path(OUTPUT_DIR) / "meta.json"
    with open(meta_file, 'w', encoding='utf-8') as f:
        json.dump(meta.model_dump(), f, ensure_ascii=False, indent=2)
    logger.info(f"Metadata saved to {meta_file}")


def clear_output():
    """Clear all previous scraping results."""
    ensure_output_dir()
    
    # Clear main file
    main_file = Path(OUTPUT_DIR) / "all_products.jsonl"
    if main_file.exists():
        main_file.unlink()
    
    # Clear categories
    categories_dir = Path(OUTPUT_DIR) / "categories"
    if categories_dir.exists():
        import shutil
        shutil.rmtree(categories_dir)
        categories_dir.mkdir()
    
    logger.info("Output directory cleared")
