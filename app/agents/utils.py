import os
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

# Load env vars
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "x-ai/grok-4.1-fast")

class AgentResult(BaseModel):
    output: str
    usage: Dict[str, int] = {"prompt_tokens": 0, "completion_tokens": 0}

class LLMAgent:
    def __init__(self, system_prompt: str, name: str):
        self.system_prompt = system_prompt
        self.name = name
        
        # Initialize LangChain ChatOpenAI with OpenRouter config
        self.llm = ChatOpenAI(
            model=LLM_MODEL,
            openai_api_key=OPENROUTER_API_KEY,
            openai_api_base="https://openrouter.ai/api/v1",
            temperature=0.3,
            max_tokens=1000,
            model_kwargs={
                "extra_body": {"reasoning": {"enabled": True}}
            }
        )

    async def run(self, deps: Any, user_prompt: str) -> AgentResult:
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            content = response.content
            
            # Extract usage if available (OpenRouter usually sends it)
            usage = response.response_metadata.get("token_usage", {})
            
            return AgentResult(
                output=content, 
                usage={
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0)
                }
            )
        except Exception as e:
            print(f"LLM Error: {e}")
            return AgentResult(output="Вибачте, сталася помилка з'єднання. Спробуйте ще раз.", usage={})

def _build_agent(system_prompt: str, name: str = "agent") -> LLMAgent:
    return LLMAgent(system_prompt, name)
