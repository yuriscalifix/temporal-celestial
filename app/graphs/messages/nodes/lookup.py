from app.graphs.messages.state import GState
from app.services.messages.helpers import normalize_text

async def lookup_node(state: GState) -> GState:
    if state.get("lookups", 0) >= 2:
        state["current_stage"] = "ADVISE"
        return state
        
    query = f"{state.get('brand', '')} {state.get('model', '')} {state.get('year', '')} {state.get('part_name', '')}"
    norm_query = normalize_text(query)
    
    if state.get("last_query_norm") == norm_query and state.get("lookups", 0) >= 1:
        state["current_stage"] = "ADVISE"
        return state

    # Use Catalog Repository
    from app.repositories.catalog import catalog_repo
    
    filter_dict = {}
    if state.get("brand"):
        filter_dict["brand"] = {"$eq": state["brand"]}
        
    citations = await catalog_repo.search(query, filter=filter_dict)
    
    state["lookups"] = state.get("lookups", 0) + 1
    state["last_query_norm"] = norm_query
    state["pinecone_results"] = citations
    
    if not citations:
        state["current_stage"] = "ADVISE"
    else:
        state["current_stage"] = "PARTS_LINK"
        
    return state
