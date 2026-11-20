
import os
import json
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


tools = [calculer_moyenne]


# ==========================================
# 3. INITIALISATION DU LLM
# ==========================================

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=api_key
)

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


# ==========================================
# 7. COMPILATION DU GRAPHE
# ==========================================

def create_agent(checkpointer=None):
    """
    Crée le graphe StudyMate.

    Sans checkpointer : utilisation classique.
    Avec checkpointer : persistance PostgreSQL pour AG-UI.
    """

    return workflow.compile(
        checkpointer=checkpointer
    )


# Graphe classique conservé pour l'endpoint /agent/chat
agent = create_agent()


# ==========================================
# 8. FONCTION POUR INTERROGER L'AGENT
# ==========================================

def ask_agent(question: str) -> str:

    result = agent.invoke({
        "messages": [
            HumanMessage(content=question)
        ]
    })

    return str(result["messages"][-1].content)


# ==========================================
# 9. GENERATION DE QUIZ AVEC GROQ
# ==========================================

def generate_quiz(
    content: str,
    question_count: int = 10,
    question_type: str = "mixte"
) -> dict:
    """
    Génère un quiz à partir d'un cours ou d'un texte.

    Types disponibles :
    - qcm : une seule bonne réponse
    - multiple : plusieurs bonnes réponses
    - vrai-faux : Vrai ou Faux
    - mixte : mélange des types
    """

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Le contenu du cours est obligatoire.")

    if not isinstance(question_count, int) or not 1 <= question_count <= 30:
        raise ValueError(
            "Le nombre de questions doit être compris entre 1 et 30."
        )

    allowed_types = ["qcm", "multiple", "vrai-faux", "mixte"]

    if question_type not in allowed_types:
        raise ValueError("Type de questions invalide.")

    system_prompt = """
Tu es un professeur spécialisé dans la création de quiz pédagogiques.

Tu dois créer un quiz uniquement à partir du cours fourni.

REGLES GENERALES :
- Les questions doivent être claires et sans ambiguïté.
- Ne crée aucune information qui n'existe pas dans le cours.
- Respecte exactement le nombre de questions demandé.
- Chaque question doit avoir une explication pédagogique.
- Les propositions doivent être distinctes et pertinentes.
- N'inclus jamais la réponse correcte dans le texte de la question.

REGLES SELON LE TYPE :

1. Pour "qcm" :
- Une seule bonne réponse.
- correct_answer doit être une chaîne de caractères.
- Exemple : "correct_answer": "Apprentissage supervisé"

2. Pour "multiple" :
- Il doit y avoir au moins deux bonnes réponses.
- correct_answer doit obligatoirement être une liste de chaînes.
- Exemple :
  "correct_answer": [
    "Recommandations de films",
    "Reconnaissance vocale"
  ]

3. Pour "vrai-faux" :
- Les deux propositions sont exactement "Vrai" et "Faux".
- Une seule réponse correcte.
- correct_answer doit être une chaîne.

4. Pour "mixte" :
- Mélange les questions QCM, réponses multiples et vrai-faux.
- Respecte le format correct_answer correspondant au type de chaque question.

FORMAT DE SORTIE :
Retourne uniquement un objet JSON valide.
Pas de Markdown, pas d'introduction, pas de texte supplémentaire.

Structure obligatoire :

{
  "title": "Titre du quiz",
  "questions": [
    {
      "question": "Texte de la question",
      "type": "qcm",
      "options": [
        "Réponse A",
        "Réponse B",
        "Réponse C",
        "Réponse D"
      ],
      "correct_answer": "Réponse A",
      "explanation": "Explication de la bonne réponse"
    },
    {
      "question": "Texte de la question",
      "type": "multiple",
      "options": [
        "Réponse A",
        "Réponse B",
        "Réponse C",
        "Réponse D"
      ],
      "correct_answer": [
        "Réponse A",
        "Réponse C"
      ],
      "explanation": "Explication des bonnes réponses"
    }
  ]
}
"""

    user_prompt = f"""
Nombre de questions : {question_count}
Type demandé : {question_type}

Cours à utiliser :

{content}
"""

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ])

    raw_content = response.content

    if not isinstance(raw_content, str):
        raise ValueError("La réponse du modèle est invalide.")

    raw_content = raw_content.strip()

    # Retirer les éventuelles balises Markdown
    if raw_content.startswith("```"):
        raw_content = raw_content.split("\n", 1)[-1]
        raw_content = raw_content.rsplit("```", 1)[0].strip()

    try:
        quiz_data = json.loads(raw_content)
    except json.JSONDecodeError as error:
        raise ValueError(
            "Impossible de lire le quiz généré par l'IA."
        ) from error

    if not isinstance(quiz_data, dict):
        raise ValueError("Le format du quiz est invalide.")

    questions = quiz_data.get("questions")

    if not isinstance(questions, list) or len(questions) != question_count:
        raise ValueError(
            "Le nombre de questions générées ne correspond pas à la demande."
        )

    for question in questions:

        if not isinstance(question, dict):
            raise ValueError("Une question possède un format invalide.")

        if not isinstance(question.get("question"), str):
            raise ValueError("Le texte d'une question est manquant.")

        if not isinstance(question.get("options"), list):
            raise ValueError("Les propositions d'une question sont invalides.")

        if not question["options"] or not all(
            isinstance(option, str) and option.strip()
            for option in question["options"]
        ):
            raise ValueError("Les propositions d'une question sont invalides.")

        if not isinstance(question.get("explanation"), str):
            raise ValueError("L'explication d'une question est manquante.")

        answer = question.get("correct_answer")
        question_kind = question.get("type", "qcm")

        if question_kind == "multiple":
            if (
                not isinstance(answer, list)
                or len(answer) < 2
                or not all(isinstance(item, str) for item in answer)
            ):
                raise ValueError(
                    "Une question à réponses multiples doit avoir "
                    "au moins deux bonnes réponses sous forme de liste."
                )

        else:
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError(
                    "La bonne réponse d'une question est invalide."
                )

    return {
        "title": str(quiz_data.get("title", "Quiz StudyMate")),
        "questions": questions
    }


# ==========================================
# 10. TEST ET VERIFICATION DES TOOLS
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
