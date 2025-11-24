from typing import TypedDict, List, Optional, Dict, Any, Literal

class Customer(TypedDict, total=False):
    name: str
    phone: str

class Product(TypedDict, total=False):
    sku: Optional[str]
    url: Optional[str]
    price: Optional[float]
    product_name: Optional[str]

class Vehicle(TypedDict, total=False):
    brand: Optional[str]
    model: Optional[str]
    year: Optional[int]

class Metadata(TypedDict, total=False):
    customer: Optional[Customer]
    product: Optional[Product]
    vehicle: Optional[Vehicle]

class GState(TypedDict):
    # Base fields from architecture
    history: List[str] # Or List[Dict] for chat history
    reply: Optional[str]
    
    # KNR Specific Memory Slots
    greeted: bool
    brand: Optional[str]
    model: Optional[str]
    year: Optional[int]
    part_name: Optional[str]
    is_universal: bool
    is_id_search: bool
    clarifications_used: int
    lookups: int
    year_asked: bool
    last_query_norm: Optional[str]
    last_answer_hash: Optional[str]
    last_answer_time: Optional[float]
    last_brand: Optional[str]
    last_model: Optional[str]
    
    # Internal
    current_input: str
    pinecone_results: Optional[List[Dict[str, Any]]]
    current_stage: str
    
    # Output carrier (for service to pick up)
    output_event: Optional[str]
    output_metadata: Optional[Metadata]
