import time
import hashlib
from app.graphs.messages.state import GState, Metadata, Product, Vehicle
from app.services.messages.helpers import extract_price, extract_url

async def parts_link_node(state: GState) -> GState:
    citations = state.get("pinecone_results", [])
    if not citations:
        state["current_stage"] = "ADVISE"
        return state
        
    top_hit = citations[0]
    meta = top_hit.get("metadata", {})
    text = top_hit.get("text", "")
    
    product_name = meta.get("product_name")
    sku = meta.get("sku")
    
    price = meta.get("actual_price") or meta.get("current_price") or meta.get("price")
    if not isinstance(price, (int, float)) or price <= 0:
        price = extract_price(str(meta.get("price", ""))) or extract_price(text)
        
    url = meta.get("url")
    if not url:
        url = extract_url(text)
        
    valid_price = price and 2 < price < 100000
    valid_url = url and ("knr.net.ua" in url or "cdn.knr.net.ua" in url)
    
    if not product_name or not valid_url or not valid_price:
        state["current_stage"] = "ADVISE"
        return state
        
    stock_avail = meta.get("stock_available")
    is_in_stock = stock_avail is True
    
    price_text = f"{price} грн"
    if is_in_stock:
        price_text += ", ✅ в наявності"
        
    brand_str = f"{state.get('brand', '')}"
    if state.get('model'): brand_str += f" {state['model']}"
    if state.get('year'): brand_str += f" {state['year']}"
        
    msg_text = f"Для {brand_str}: {product_name} - {price_text}. Посилання: {url}. Беремо?"
    
    current_hash = hashlib.md5(msg_text.encode()).hexdigest()
    if state.get("last_answer_hash") == current_hash and state.get("last_answer_time") and (time.time() - state["last_answer_time"] < 60):
        msg_text = "Дані ті самі. Підтвердити?"
        
    state["last_answer_hash"] = current_hash
    state["last_answer_time"] = time.time()
    state["current_stage"] = "CONFIRM"
    state["reply"] = msg_text
    state["output_event"] = "simple_answer"
    state["output_metadata"] = Metadata(
        product=Product(sku=sku, url=url, price=price, product_name=product_name),
        vehicle=Vehicle(brand=state.get("brand"), model=state.get("model"), year=state.get("year"))
    )
    return state
