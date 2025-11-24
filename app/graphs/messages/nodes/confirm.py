from app.graphs.messages.state import GState, Metadata, Customer
from app.services.messages.helpers import extract_phone

async def confirm_node(state: GState) -> GState:
    text = state["current_input"].lower()
    buy_intents = ["беру", "замовляю", "оформити", "купити", "хочу", "давай", "так", "ок", "підтверджую"]
    has_intent = any(w in text for w in buy_intents)
    phone = extract_phone(state["current_input"])
    
    if phone and has_intent:
        state["current_stage"] = "END"
        state["reply"] = "Прийняв. Передаю менеджеру, він уточнить деталі й наявність."
        state["output_event"] = "assign_to_manager"
        
        # Preserve existing product metadata if available
        existing_meta = state.get("output_metadata", {})
        state["output_metadata"] = Metadata(
            customer=Customer(name=text[:20], phone=phone),
            product=existing_meta.get("product"),
            vehicle=existing_meta.get("vehicle")
        )
        return state
    
    if not phone and has_intent:
        state["reply"] = "Надішліть номер телефону у форматі +380XXXXXXXXX або 0XXXXXXXXX."
        state["output_event"] = "simple_answer"
        return state
        
    if "?" in text or len(text.split()) > 2:
        state["current_stage"] = "INTAKE"
        return state
        
    state["current_stage"] = "END"
    state["reply"] = "Дякую. Менеджер зв’яжеться найближчим часом."
    state["output_event"] = "simple_answer"
    return state
