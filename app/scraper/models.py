"""Data models for scraped products."""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class Product(BaseModel):
    """Product model."""
    id: str = Field(..., description="Unique product ID from site")
    sku: Optional[str] = Field(None, description="Product SKU/Article")
    name: str = Field(..., description="Product name in Ukrainian")
    url: str = Field(..., description="Product page URL")
    price: float = Field(..., description="Current price in UAH")
    price_old: Optional[float] = Field(None, description="Old price if discount")
    stock_status: str = Field(..., description="Stock status text")
    stock_available: bool = Field(..., description="Is in stock")
    stock_updated_at: Optional[str] = Field(None, description="Stock update timestamp")
    images: List[str] = Field(default_factory=list, description="Image URLs")
    description: str = Field(default="", description="Product description")
    attributes: Dict[str, str] = Field(default_factory=dict, description="Product attributes")
    category_path: List[str] = Field(default_factory=list, description="Category breadcrumb")
    brand: Optional[str] = Field(None, description="Vehicle brand")
    model: Optional[str] = Field(None, description="Vehicle model")
    scraped_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Scraping timestamp")


class Category(BaseModel):
    """Category model."""
    name: str
    url: str
    parent: Optional[str] = None
    product_count: int = 0
    scraped_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ScrapeMeta(BaseModel):
    """Metadata about scraping session."""
    last_updated: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    total_products: int = 0
    categories: Dict[str, int] = Field(default_factory=dict)
    scrape_duration_seconds: float = 0.0
    errors: List[str] = Field(default_factory=list)
