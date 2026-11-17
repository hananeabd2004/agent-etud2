
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="StudyMate API",
    description="Backend du projet Assistant Étudiant",
    version="1.0.0"
)

# Autoriser la communication avec le frontend Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Compteur initial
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
