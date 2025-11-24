from app.agents.message_agents import CheckMessageAgent

async def check_message(text: str) -> bool:
    # In a real app, we'd run the agent.
    # Here, simple heuristic to match the prompt logic without calling LLM.
    # "offtopic" if completely unrelated.
    # For now, assume everything is valid unless it's obviously spam (not implemented).
    return True
