from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from app.services.messages.langgraph import MessageService

app = FastAPI()
service = MessageService()

class MessageRequest(BaseModel):
    user_id: int
    text: str

@app.post("/api/v1/messages")
async def send_message(req: MessageRequest, x_api_key: str = Header(None)):
    # Simple mock auth
    if x_api_key != "secret":
        raise HTTPException(status_code=401, detail="Invalid API Key")
        
    result = await service.process_message(req.user_id, req.text)
    return result
