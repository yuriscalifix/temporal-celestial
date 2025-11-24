from typing import Dict, Any
from app.graphs.message_graph import build_message_graph
from app.graphs.messages.state import GState

# In-memory storage for demo purposes (Mocking Supabase)
# user_id -> GState
_storage: Dict[int, GState] = {}

class MessageService:
    def __init__(self):
        self.graph = build_message_graph()
        
    async def process_message(self, user_id: int, text: str) -> Dict[str, Any]:
        # Load state
        state = _storage.get(user_id, GState(
            history=[], reply=None, greeted=False, brand=None, model=None, year=None,
            part_name=None, is_universal=False, is_id_search=False, clarifications_used=0,
            lookups=0, year_asked=False, last_query_norm=None, last_answer_hash=None,
            last_answer_time=None, last_brand=None, last_model=None, current_input="",
            pinecone_results=None, current_stage="GREETING", output_event=None, output_metadata=None
        ))
        
        # Update input
        state["current_input"] = text
        state["output_event"] = None # Clear previous output trigger
        
        # If greeted and stage is GREETING, move to INTAKE
        if state["greeted"] and state["current_stage"] == "GREETING":
            state["current_stage"] = "INTAKE"
            
        # Run graph
        result = await self.graph.ainvoke(state)
        
        # Save state
        _storage[user_id] = result
        
        return {
            "reply": result.get("reply"),
            "event": result.get("output_event"),
            "metadata": result.get("output_metadata")
        }
