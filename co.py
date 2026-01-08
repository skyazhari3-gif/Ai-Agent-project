import sys
import os
from fastapi.middleware.cors import CORSMiddleware
sys.path.append(os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from rag import rag_answer
import httpx
from typing import Optional

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Main API URL
MAIN_API_URL = "http://localhost:8080"

class Question(BaseModel):
    question: str
    conversation_id: Optional[int] = None

@app.post("/ask")
async def ask_question(data: Question):
    """
    Handle question, get RAG answer, then save to main API
    """
    try:
        # 1. Get answer from RAG
        answer = rag_answer(data.question)
        
        # 2. Send to main API to save in database
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Get token from headers would be better, but for now we'll handle it differently
            # The main API will create conversation and messages
            response = await client.post(
                f"{MAIN_API_URL}/student/chat",
                json={
                    "message": data.question,
                    "conversation_id": data.conversation_id
                },
                # In real scenario, we'd pass the token here
                # headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == 200:
                api_data = response.json()
                # Return both RAG answer and the message IDs from API
                return {
                    "answer": answer,  # Use RAG answer instead of API answer
                    "conversation_id": api_data.get("conversation_id"),
                    "message_id": api_data.get("message_id")
                }
            else:
                # If API fails, still return RAG answer but without IDs
                print(f"Warning: Main API returned {response.status_code}")
                return {
                    "answer": answer,
                    "conversation_id": data.conversation_id,
                    "message_id": None
                }
                
    except Exception as e:
        print(f"Error in ask_question: {e}")
        # Return RAG answer even if saving fails
        return {
            "answer": rag_answer(data.question),
            "conversation_id": data.conversation_id,
            "message_id": None
        }