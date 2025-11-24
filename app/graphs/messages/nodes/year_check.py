from app.graphs.messages.state import GState
from app.services.messages.helpers import extract_year

async def year_check_node(state: GState) -> GState:
    found_year = extract_year(state["current_input"])
    if found_year:
        state["year"] = found_year
        state["current_stage"] = "LOOKUP"
        return state
    
    if state.get("year"):
        state["current_stage"] = "LOOKUP"
        return state
        
    if state.get("year_asked"):
        state["year"] = None
        state["current_stage"] = "LOOKUP"
        return state

    state["year_asked"] = True
    state["reply"] = f"Який рік випуску вашого {state.get('brand', 'авто')}?"
    state["output_event"] = "simple_answer"
    return state
