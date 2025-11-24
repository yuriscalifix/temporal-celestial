from typing import List, Dict, Any, Optional

# Mock Repository for Messages (Supabase)
class MessagesRepository:
    def __init__(self):
        self._db = []

    async def add_message(self, user_id: int, role: str, content: str):
        self._db.append({"user_id": user_id, "role": role, "content": content})

    async def get_history(self, user_id: int) -> List[Dict[str, str]]:
        return [m for m in self._db if m["user_id"] == user_id]

messages_repo = MessagesRepository()
