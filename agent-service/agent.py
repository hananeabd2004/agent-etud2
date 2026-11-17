
import os
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END


# Charger le fichier .env situé à la racine du projet
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


# Vérifier la présence de la clé API
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("La clé GROQ_API_KEY est absente du fichier .env")


# Initialiser le modèle LLM
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=api_key
)


# Définir l'état de l'agent
class AgentState(TypedDict):
    question: str
    answer: str


# Créer le nœud LLM
def llm_node(state: AgentState):
    messages = [
        SystemMessage(
            content=(
                "Tu es StudyMate, un assistant intelligent "
                "destiné aux étudiants. "
                "Réponds clairement en français et aide "
                "l'étudiant dans son apprentissage."
            )
        ),
        HumanMessage(content=state["question"])
    ]

    response = llm.invoke(messages)

    return {
        "answer": str(response.content)
    }


# Construire le graphe LangGraph
workflow = StateGraph(AgentState)

workflow.add_node("llm", llm_node)

workflow.add_edge(START, "llm")
workflow.add_edge("llm", END)

# Compiler l'agent
agent = workflow.compile()


# Fonction pour interroger l'agent
def ask_agent(question: str) -> str:
    result = agent.invoke({
        "question": question,
        "answer": ""
    })

    return result["answer"]


# Test indépendant de l'agent
if __name__ == "__main__":
    question = "Explique simplement ce qu'est le Machine Learning."
    answer = ask_agent(question)

    print("\nStudyMate Agent :")
    print(answer)
