from app.graphs.messages.state import GState
from app.services.messages.helpers import normalize_text, detect_id_search

async def intake_node(state: GState) -> GState:
    text = state["current_input"]
    
    # ID Search
    id_token = detect_id_search(text)
    if id_token:
        state["is_id_search"] = True
        state["part_name"] = id_token
        state["current_stage"] = "LOOKUP"
        return state

    # Brand extraction
    brands = ["jac", "faw", "foton", "df", "dongfeng", "great wall", "haval", "byd"]
    found_brand = next((b for b in brands if b in text.lower()), None)
    
    # Universal check
    universals = ["масло", "фільтр", "антифриз", "рідин", "омивач"]
    is_universal = any(u in text.lower() for u in universals)
    
    # Tire check
    tires = ["шина", "колесо", "гума", "резина"]
    is_tire = any(t in text.lower() for t in tires)
    
    if found_brand:
        state["brand"] = found_brand.title()
        state["last_brand"] = found_brand.title()
    elif state.get("last_brand") and not state.get("brand"):
        state["brand"] = state["last_brand"]
        state["model"] = state.get("last_model")

    if is_universal:
        state["is_universal"] = True
    
    state["part_name"] = text # Simplified
    
    current_brand = state.get("brand")
    
    if current_brand:
        if is_universal:
            state["current_stage"] = "LOOKUP"
        else:
            state["current_stage"] = "YEAR_CHECK"
        return state
    
    if state.get("clarifications_used", 0) < 1:
        state["clarifications_used"] = 1
        state["reply"] = "Напишіть марку, модель і деталь або код."
        state["output_event"] = "simple_answer"
    else:
        state["current_stage"] = "ADVISE"
        
    return state
