
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import ask_agent


app = FastAPI(
    title="StudyMate API",
    description="Backend de l'application Assistant Étudiant avec agent IA",
    version="1.0.0"
)


# Autoriser la communication avec Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 1. COMPTEUR FASTAPI
# ==========================================

counter = 0


@app.get("/")
def home():
    return {
        "message": "Bienvenue dans StudyMate API"
    }


@app.get("/counter")
def get_counter():
    return {
        "counter": counter
    }


@app.post("/counter/increment")
def increment_counter():
    global counter
    counter += 1

    return {
        "counter": counter,
        "message": "Compteur incrémenté"
    }


@app.post("/counter/decrement")
def decrement_counter():
    global counter
    counter -= 1

    return {
        "counter": counter,
        "message": "Compteur décrémenté"
    }


# ==========================================
# 2. AGENT IA STUDYMATE
# ==========================================

class AgentRequest(BaseModel):
    question: str


@app.post("/agent/chat")
def chat_with_agent(request: AgentRequest):

    answer = ask_agent(request.question)

    return {
        "question": request.question,
        "answer": answer
    }
