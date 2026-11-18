
import os
from pathlib import Path
from typing import Annotated, TypedDict

from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.tools import tool

from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


# ==========================================
# 1. CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError(
        "La clé GROQ_API_KEY est absente du fichier .env"
    )


# ==========================================
# 2. CREATION DES TOOLS
# ==========================================

@tool
def calculer_moyenne(notes: list[float]) -> float:
    """
    Calcule la moyenne arithmétique d'une liste de notes.
    Utilise cet outil lorsque l'étudiant demande de calculer
    une moyenne à partir de plusieurs notes.
    """

    if not notes:
        raise ValueError("La liste des notes est vide.")

    moyenne = sum(notes) / len(notes)

    return round(moyenne, 2)


# Liste des outils disponibles pour l'agent
tools = [calculer_moyenne]


# ==========================================
# 3. INITIALISATION DU LLM
# ==========================================

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=api_key
)

# Autoriser le LLM à appeler les outils
llm_with_tools = llm.bind_tools(tools)


# ==========================================
# 4. DEFINITION DE L'ETAT
# ==========================================

class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


# ==========================================
# 5. NOEUD LLM
# ==========================================

def llm_node(state: AgentState):

    system_message = SystemMessage(
        content=(
            "Tu es StudyMate, un assistant intelligent destiné aux étudiants. "
            "Réponds toujours en français de manière claire et pédagogique. "
            "Lorsque l'étudiant demande de calculer une moyenne à partir "
            "de plusieurs notes, utilise obligatoirement l'outil "
            "calculer_moyenne. "
            "Explique ensuite le résultat obtenu."
        )
    )

    response = llm_with_tools.invoke(
        [system_message] + state["messages"]
    )

    return {
        "messages": [response]
    }


# ==========================================
# 6. CONSTRUCTION DU GRAPHE LANGGRAPH
# ==========================================

workflow = StateGraph(AgentState)

workflow.add_node("llm", llm_node)
workflow.add_node("tools", ToolNode(tools))

workflow.add_edge(START, "llm")

workflow.add_conditional_edges(
    "llm",
    tools_condition
)

workflow.add_edge("tools", "llm")

agent = workflow.compile()


# ==========================================
# 7. FONCTION POUR INTERROGER L'AGENT
# ==========================================

def ask_agent(question: str) -> str:

    result = agent.invoke({
        "messages": [
            HumanMessage(content=question)
        ]
    })

    return str(result["messages"][-1].content)


# ==========================================
# 8. TEST ET VERIFICATION DES TOOLS
# ==========================================

if __name__ == "__main__":

    question = (
        "Utilise obligatoirement l'outil calculer_moyenne "
        "pour calculer ma moyenne avec les notes 14, 16 et 12. "
        "Explique-moi le résultat."
    )

    result = agent.invoke({
        "messages": [
            HumanMessage(content=question)
        ]
    })

    print("\n========== TRACE DE L'AGENT ==========")

    for message in result["messages"]:

        print("\nType :", type(message).__name__)

        if hasattr(message, "tool_calls") and message.tool_calls:
            print("Appels des outils :", message.tool_calls)

        if message.content:
            print("Contenu :", message.content)

    print("\n========== REPONSE FINALE ==========")
    print(result["messages"][-1].content)
