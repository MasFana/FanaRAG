from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
import api_documents
import api_chat

app = FastAPI(title="RAG Chatbot ID Backend", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_documents.router)
app.include_router(api_chat.router)

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/health")
def health_check():
    return {"status": "ok"}