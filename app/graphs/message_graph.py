from langgraph.graph import START, END, StateGraph
from app.graphs.messages.state import GState
from app.graphs.messages.nodes.greeting import greeting_node
from app.graphs.messages.nodes.intake import intake_node
from app.graphs.messages.nodes.year_check import year_check_node
from app.graphs.messages.nodes.lookup import lookup_node
from app.graphs.messages.nodes.parts_link import parts_link_node
from app.graphs.messages.nodes.advise import advise_node
from app.graphs.messages.nodes.confirm import confirm_node

def router(state: GState) -> str:
    if state.get("output_event"):
        return END
    return state.get("current_stage", "greeting").lower()

def build_message_graph():
    g = StateGraph(GState)
    
    g.add_node("greeting", greeting_node)
    g.add_node("intake", intake_node)
    g.add_node("year_check", year_check_node)
    g.add_node("lookup", lookup_node)
    g.add_node("parts_link", parts_link_node)
    g.add_node("advise", advise_node)
    g.add_node("confirm", confirm_node)
    
    # Router node to handle initial dispatch based on state
    def router_node(state: GState): return {}
    g.add_node("router_node", router_node)
    
    g.set_entry_point("router_node")
    
    g.add_conditional_edges("router_node", router)
    g.add_conditional_edges("greeting", router)
    g.add_conditional_edges("intake", router)
    g.add_conditional_edges("year_check", router)
    g.add_conditional_edges("lookup", router)
    g.add_conditional_edges("parts_link", router)
    g.add_conditional_edges("advise", router)
    g.add_conditional_edges("confirm", router)
    
    return g.compile()
