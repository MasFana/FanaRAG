from pydantic import BaseModel
from typing import List

class ChatOptions(BaseModel):
    temperature: float = 0.3
    max_tokens: int = 512
    top_k_retrieval: int = 5
    thinking_mode: bool = True

class ChatRequest(BaseModel):
    session_id: str
    message: str
    document_ids: List[str]
    options: ChatOptions = ChatOptions()