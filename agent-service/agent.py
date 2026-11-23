
import os
import json
import base64
import urllib.request
import urllib.error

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
from langchain_core.runnables import RunnableConfig

from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from documents import extract_text_from_file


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

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

if not INTERNAL_API_KEY:
    raise ValueError(
        "La clé INTERNAL_API_KEY est absente du fichier .env"
    )

DJANGO_API_URL = os.getenv(
    "DJANGO_API_URL",
    "http://127.0.0.1:8001"
).rstrip("/")


# ==========================================
# 2. VERIFICATION DES AUTORISATIONS DJANGO
# ==========================================

def authorize_tool_execution(
    tool_name: str,
    session_id: str
) -> None:
    """
    Demande à Django si l'outil peut être exécuté
    pour la conversation concernée.

    En cas d'erreur ou de refus, l'exécution est bloquée.
    """

    url = (
        f"{DJANGO_API_URL}/api/agent/internal/authorize-tool/"
    )

    payload = {
        "session_id": str(session_id),
        "tool_name": tool_name
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Internal-API-Key": INTERNAL_API_KEY
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=10
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

            if (
                response.status != 200
                or result.get("authorized") is not True
            ):
                raise PermissionError(
                    "Django a refusé l'exécution de cet outil."
                )

    except urllib.error.HTTPError as error:
        raise PermissionError(
            f"Autorisation refusée par Django "
            f"(HTTP {error.code})."
        ) from error

    except (
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError
    ) as error:
        raise RuntimeError(
            "Impossible de vérifier les autorisations auprès de Django. "
            "L'exécution de l'outil est bloquée."
        ) from error


# ==========================================
# 3. CREATION DES TOOLS
# ==========================================

@tool
def calculer_moyenne(
    notes: list[float],
    config: RunnableConfig
) -> float:
    """
    Calcule la moyenne arithmétique d'une liste de notes.
    Utilise cet outil lorsque l'étudiant demande de calculer
    une moyenne à partir de plusieurs notes.
    """

    # Récupération de l'identifiant de conversation
    configurable = config.get("configurable", {})
    session_id = configurable.get("thread_id")

    if not session_id:
        raise PermissionError(
            "Aucune conversation valide n'est associée à cet outil."
        )

    # Vérification obligatoire auprès de Django
    authorize_tool_execution(
        tool_name="calculer_moyenne",
        session_id=str(session_id)
    )

    # Le calcul est effectué uniquement après autorisation
    if not notes:
        raise ValueError("La liste des notes est vide.")

    moyenne = sum(notes) / len(notes)

    return round(moyenne, 2)



def _get_session_id(config: RunnableConfig) -> str:
    session_id = config.get("configurable", {}).get("thread_id")
    if not session_id:
        raise PermissionError("Aucune conversation valide n'est associée à cet outil.")
    return str(session_id)


def call_django_tool(session_id: str, tool_name: str, arguments: dict | None = None) -> dict:
    """
    Fait exécuter une action métier par Django.

    Django vérifie la clé interne, retrouve l'utilisateur propriétaire de la
    conversation, contrôle son groupe (Admin / Reader) puis exécute l'action
    pour CET utilisateur uniquement. L'agent n'accède jamais à la base.
    """
    url = f"{DJANGO_API_URL}/api/agent/internal/execute-tool/"
    data = json.dumps({
        "session_id": session_id,
        "tool_name": tool_name,
        "arguments": arguments or {},
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Internal-API-Key": INTERNAL_API_KEY,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read().decode("utf-8")).get("error", "")
        except Exception:
            detail = ""
        if error.code in (401, 403):
            raise PermissionError(detail or "Action refusée par Django.") from error
        raise ValueError(detail or f"Erreur Django (HTTP {error.code}).") from error

    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError("Impossible de joindre Django.") from error


@tool
def lister_taches(config: RunnableConfig) -> list[dict]:
    """Liste toutes les tâches de l'utilisateur (id, titre, description, terminée ou non)."""
    return call_django_tool(_get_session_id(config), "lister_taches")["tasks"]


@tool
def ajouter_tache(title: str, config: RunnableConfig, description: str = "") -> dict:
    """Ajoute une nouvelle tâche. 'title' est obligatoire, 'description' est optionnelle."""
    return call_django_tool(
        _get_session_id(config),
        "ajouter_tache",
        {"title": title, "description": description},
    )["task"]


@tool
def supprimer_tache(task_id: int, config: RunnableConfig) -> str:
    """
    Supprime une tâche à partir de son identifiant numérique.
    Si l'utilisateur ne donne que le titre, appelle d'abord lister_taches
    pour retrouver l'identifiant.
    """
    call_django_tool(_get_session_id(config), "supprimer_tache", {"task_id": task_id})
    return f"Tâche {task_id} supprimée."


@tool
def lister_fichiers(config: RunnableConfig) -> list[dict]:
    """Liste les fichiers importés par l'utilisateur (id, nom). Sert à choisir la source d'un quiz ou d'une carte mentale."""
    return call_django_tool(_get_session_id(config), "lister_fichiers")["files"]


def _load_file_text(session_id: str, file_id: int) -> tuple[str, str]:
    result = call_django_tool(session_id, "lire_fichier", {"file_id": file_id})
    name = result["name"]
    raw = base64.b64decode(result["content_base64"])
    text = extract_text_from_file(name, raw)
    if not text.strip():
        raise ValueError("Aucun texte n'a été trouvé dans ce fichier.")
    return name, text


@tool
def creer_quiz(
    config: RunnableConfig,
    file_id: int | None = None,
    texte: str | None = None,
    question_count: int = 10,
    question_type: str = "mixte",
) -> dict:
    """
    Crée et enregistre un quiz à partir d'un fichier importé (file_id, voir
    lister_fichiers) OU d'un texte collé par l'utilisateur (texte).
    question_type : qcm, multiple, vrai-faux ou mixte. question_count : 1 à 30.
    """
    session_id = _get_session_id(config)
    authorize_tool_execution("creer_quiz", session_id)

    if file_id is None and not (texte and texte.strip()):
        raise ValueError("Précisez un fichier (file_id) ou un texte.")

    source = texte
    if file_id is not None:
        _, source = _load_file_text(session_id, file_id)

    quiz = generate_quiz(source, question_count, question_type)
    saved = call_django_tool(
        session_id,
        "enregistrer_quiz",
        {"title": quiz["title"], "content": quiz, "file_id": file_id},
    )
    return {"quiz_id": saved["id"], "title": quiz["title"], "questions": len(quiz["questions"])}


@tool
def creer_carte_mentale(
    config: RunnableConfig,
    file_id: int | None = None,
    texte: str | None = None,
    levels: int = 3,
) -> dict:
    """
    Crée et enregistre une carte mentale à partir d'un fichier importé
    (file_id, voir lister_fichiers) OU d'un texte (texte). levels : 2 à 5.
    """
    session_id = _get_session_id(config)
    authorize_tool_execution("creer_carte_mentale", session_id)

    if file_id is None and not (texte and texte.strip()):
        raise ValueError("Précisez un fichier (file_id) ou un texte.")

    source = texte
    if file_id is not None:
        _, source = _load_file_text(session_id, file_id)

    mindmap = generate_mindmap(source, levels)
    saved = call_django_tool(
        session_id,
        "enregistrer_carte_mentale",
        {"title": mindmap["title"], "content": mindmap, "file_id": file_id},
    )
    return {"mindmap_id": saved["id"], "title": mindmap["title"]}


tools = [
    calculer_moyenne,
    lister_taches,
    ajouter_tache,
    supprimer_tache,
    lister_fichiers,
    creer_quiz,
    creer_carte_mentale,
]


# ==========================================
# 4. INITIALISATION DU LLM
# ==========================================

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=api_key
)

llm_with_tools = llm.bind_tools(tools)


# ==========================================
# 5. DEFINITION DE L'ETAT
# ==========================================

class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


# ==========================================
# 6. NOEUD LLM
# ==========================================

def llm_node(state: AgentState):

    system_message = SystemMessage(
        content=(
            "Tu es StudyMate, un assistant intelligent destiné aux étudiants. "
            "Réponds toujours en français de manière claire et pédagogique. "
            "Tu disposes d'outils : gérer les tâches (lister_taches, "
            "ajouter_tache, supprimer_tache), consulter les fichiers importés "
            "(lister_fichiers), créer un quiz (creer_quiz) et créer une carte "
            "mentale (creer_carte_mentale). Utilise-les dès que l'étudiant le "
            "demande, sans inventer de données. Pour supprimer une tâche par son "
            "titre, appelle d'abord lister_taches. Pour un fichier, appelle "
            "lister_fichiers et demande lequel si plusieurs conviennent. "
            "Si un outil est refusé, explique simplement que l'utilisateur n'a "
            "pas les droits. Utilise calculer_moyenne pour les moyennes. "
            "Le quiz et la carte mentale créés sont consultables dans leurs pages."
        )
    )

    response = llm_with_tools.invoke(
        [system_message] + state["messages"]
    )

    return {
        "messages": [response]
    }


# ==========================================
# 7. CONSTRUCTION DU GRAPHE LANGGRAPH
# ==========================================

workflow = StateGraph(AgentState)

workflow.add_node("llm", llm_node)
workflow.add_node("tools", ToolNode(tools, handle_tool_errors=True))

workflow.add_edge(START, "llm")

workflow.add_conditional_edges(
    "llm",
    tools_condition
)

workflow.add_edge("tools", "llm")


# ==========================================
# 8. COMPILATION DU GRAPHE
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
# 9. FONCTION POUR INTERROGER L'AGENT
# ==========================================

def ask_agent(question: str, session_id: str) -> str:
    """
    Interroge l'agent en associant la conversation
    à son identifiant Django.
    """

    if not session_id:
        raise ValueError(
            "L'identifiant de conversation est obligatoire."
        )

    result = agent.invoke(
        {
            "messages": [
                HumanMessage(content=question)
            ]
        },
        config={
            "configurable": {
                "thread_id": str(session_id)
            }
        }
    )

    return str(result["messages"][-1].content)


# ==========================================
# 10. GENERATION DE QUIZ AVEC GROQ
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
# 10 bis. GENERATION DE CARTE MENTALE AVEC GROQ
# ==========================================

def _validate_node(node, depth=0):
    if depth > 8 or not isinstance(node, dict):
        raise ValueError("Structure de carte mentale invalide.")
    label = node.get("label")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("Un nœud de la carte mentale n'a pas de libellé.")
    children = node.get("children", [])
    if not isinstance(children, list):
        raise ValueError("Les enfants d'un nœud doivent être une liste.")
    node["children"] = [_validate_node(c, depth + 1) for c in children]
    return node


def _extract_json_object(raw: str) -> dict:
    """Nettoie et extrait le premier objet JSON valide depuis la sortie du LLM."""
    text = raw.strip()

    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]

    return json.loads(text)


def generate_mindmap(content: str, levels: int = 3) -> dict:
    """Génère une carte mentale (arbre JSON) à partir d'un cours."""

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Le contenu du cours est obligatoire.")

    if not isinstance(levels, int) or not 2 <= levels <= 5:
        raise ValueError("Le nombre de niveaux doit être compris entre 2 et 5.")

    system_prompt = """
Tu es un expert en pédagogie. Tu transformes un cours en carte mentale.

REGLES :
- Utilise uniquement les informations du cours fourni.
- Libellés courts (2 à 8 mots).
- 3 à 7 branches principales, 2 à 5 enfants par branche.
- Respecte exactement la profondeur demandée (le centre est le niveau 0).

FORMAT : retourne uniquement du JSON valide, sans Markdown ni texte autour :

{
  "title": "Titre de la carte",
  "root": {
    "label": "Sujet central",
    "children": [
      {"label": "Branche", "children": [{"label": "Détail", "children": []}]}
    ]
  }
}
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Profondeur : {levels} niveaux\n\nCours :\n\n{content}"),
    ]

    try:
        json_llm = llm.bind(response_format={"type": "json_object"})
        response = json_llm.invoke(messages)
    except Exception:
        response = llm.invoke(messages)

    raw = response.content
    if not isinstance(raw, str):
        raise ValueError("La réponse du modèle est invalide.")

    try:
        data = _extract_json_object(raw)
    except json.JSONDecodeError as error:
        raise ValueError("Impossible de lire la carte mentale générée par l'IA.") from error

    if not isinstance(data, dict) or "root" not in data:
        raise ValueError("Le format de la carte mentale est invalide.")

    return {
        "title": str(data.get("title", "Carte mentale StudyMate")),
        "root": _validate_node(data["root"]),
    }


# ==========================================
# 10 ter. CORRECTION DE QUIZ ET EVALUATION DE CARTE MENTALE
# (recréées pour main.py : /agent/quiz/correct et /agent/mind-map/evaluate)
# ==========================================

def _parse_json_response(raw) -> dict:
    """Extrait un objet JSON de la réponse du modèle (avec ou sans Markdown)."""
    if not isinstance(raw, str):
        raise ValueError("La réponse du modèle est invalide.")

    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("Impossible de lire la réponse générée par l'IA.") from error

    if not isinstance(data, dict):
        raise ValueError("Le format de la réponse de l'IA est invalide.")

    return data


def _normalize(value) -> str:
    return " ".join(str(value).strip().lower().split())


def _as_answer_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(v) for v in value if str(v).strip()]
    return [str(value)] if str(value).strip() else []


def _find_student_answer(student_answers: dict, index: int, question: dict):
    """Accepte une clé = numéro de question (0 ou 1, en texte ou entier) ou texte de la question."""
    for key in (str(index), index, str(index + 1), question.get("question")):
        if key in student_answers:
            return student_answers[key]
    return None


def correct_quiz(
    quiz: dict,
    student_answers: dict,
    course_content: str | None = None,
) -> dict:
    """
    Corrige les réponses d'un étudiant.

    - qcm / multiple / vrai-faux : comparaison avec la clé du quiz.
    - autres types (réponse ouverte) : évaluation par le modèle.
    """

    if not isinstance(quiz, dict) or not isinstance(quiz.get("questions"), list):
        raise ValueError("Le quiz fourni est invalide.")

    if not isinstance(student_answers, dict):
        raise ValueError("Les réponses de l'étudiant sont invalides.")

    questions = quiz["questions"]
    if not questions:
        raise ValueError("Le quiz ne contient aucune question.")

    results = []
    open_items = []

    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            raise ValueError("Une question du quiz est invalide.")

        kind = question.get("type", "qcm")
        student = _find_student_answer(student_answers, index, question)
        expected = question.get("correct_answer")

        item = {
            "index": index,
            "question": question.get("question", ""),
            "type": kind,
            "student_answer": student,
            "correct_answer": expected,
            "explanation": question.get("explanation", ""),
            "is_correct": False,
            "score": 0.0,
            "feedback": "",
        }

        if kind in ("qcm", "vrai-faux", "multiple"):
            given = {_normalize(a) for a in _as_answer_list(student)}
            wanted = {_normalize(a) for a in _as_answer_list(expected)}

            if not given:
                item["feedback"] = "Aucune réponse donnée."
            elif given == wanted:
                item["is_correct"] = True
                item["score"] = 1.0
                item["feedback"] = "Bonne réponse."
            else:
                item["feedback"] = "Réponse incorrecte ou incomplète."

        else:
            open_items.append(item)

        results.append(item)

    # Questions ouvertes : correction par le modèle en un seul appel
    if open_items:
        payload = [
            {
                "index": i["index"],
                "question": i["question"],
                "reference_answer": i["correct_answer"],
                "student_answer": i["student_answer"],
            }
            for i in open_items
        ]

        system_prompt = (
            "Tu es un professeur qui corrige des réponses ouvertes. "
            "Compare la réponse de l'étudiant à la réponse de référence "
            "(et au cours si fourni). Donne pour chaque question un score "
            "entre 0 et 1 et un feedback court en français. "
            "Retourne uniquement du JSON : "
            '{"evaluations": [{"index": 0, "score": 0.5, "feedback": "..."}]}'
        )
        user_prompt = json.dumps(payload, ensure_ascii=False)
        if course_content and course_content.strip():
            user_prompt = f"Cours :\n{course_content[:12000]}\n\nRéponses :\n{user_prompt}"

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ])
        evaluations = _parse_json_response(response.content).get("evaluations", [])

        by_index = {
            e.get("index"): e for e in evaluations if isinstance(e, dict)
        }
        for item in open_items:
            evaluation = by_index.get(item["index"], {})
            try:
                score = max(0.0, min(1.0, float(evaluation.get("score", 0))))
            except (TypeError, ValueError):
                score = 0.0
            item["score"] = score
            item["is_correct"] = score >= 0.5
            item["feedback"] = str(evaluation.get("feedback", ""))

    total = len(results)
    points = sum(r["score"] for r in results)

    return {
        "title": quiz.get("title", "Quiz"),
        "total_questions": total,
        "score": round(points, 2),
        "percentage": round(points / total * 100, 1),
        "results": results,
    }


def evaluate_mind_map(
    mind_map: dict,
    subject: str | None = None,
    course_content: str | None = None,
    expected_structure: dict | None = None,
) -> dict:
    """Évalue une carte mentale : pertinence, structure, complétude, améliorations."""

    if not isinstance(mind_map, dict) or not mind_map:
        raise ValueError("La carte mentale fournie est invalide.")

    system_prompt = """
Tu es un professeur qui évalue une carte mentale d'étudiant.

Analyse : la pertinence des concepts, la structure, les relations,
la complétude, les concepts manquants et les améliorations possibles.
Si un cours ou une structure attendue est fourni, base-toi dessus
et n'invente pas d'informations.

Retourne uniquement du JSON valide :
{
  "score": 0 à 100,
  "summary": "Appréciation générale",
  "strengths": ["..."],
  "weaknesses": ["..."],
  "missing_concepts": ["..."],
  "suggestions": ["..."]
}
"""

    parts = []
    if subject:
        parts.append(f"Sujet : {subject}")
    if course_content and course_content.strip():
        parts.append(f"Cours :\n{course_content[:12000]}")
    if expected_structure:
        parts.append(
            "Structure attendue :\n"
            + json.dumps(expected_structure, ensure_ascii=False)
        )
    parts.append(
        "Carte mentale de l'étudiant :\n"
        + json.dumps(mind_map, ensure_ascii=False)
    )

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content="\n\n".join(parts)),
    ])

    data = _parse_json_response(response.content)

    try:
        score = max(0.0, min(100.0, float(data.get("score", 0))))
    except (TypeError, ValueError):
        score = 0.0

    def as_list(key):
        value = data.get(key, [])
        return [str(v) for v in value] if isinstance(value, list) else []

    return {
        "score": score,
        "summary": str(data.get("summary", "")),
        "strengths": as_list("strengths"),
        "weaknesses": as_list("weaknesses"),
        "missing_concepts": as_list("missing_concepts"),
        "suggestions": as_list("suggestions"),
    }


# ==========================================
# 11. TEST ET VERIFICATION
# ==========================================

if __name__ == "__main__":

    test_session_id = os.getenv(
        "STUDYMATE_TEST_SESSION_ID"
    )

    if not test_session_id:
        print(
            "Pour tester l'agent, utilise une conversation créée "
            "par Django. La variable STUDYMATE_TEST_SESSION_ID "
            "n'est pas définie."
        )

    else:
        question = (
            "Utilise obligatoirement l'outil calculer_moyenne "
            "pour calculer ma moyenne avec les notes 14, 16 et 12. "
            "Explique-moi le résultat."
        )

        result = agent.invoke(
            {
                "messages": [
                    HumanMessage(content=question)
                ]
            },
            config={
                "configurable": {
                    "thread_id": str(test_session_id)
                }
            }
        )

        print("\n========== TRACE DE L'AGENT ==========")

        for message in result["messages"]:

            print("\nType :", type(message).__name__)

            if hasattr(message, "tool_calls") and message.tool_calls:
                print("Appels des outils :", message.tool_calls)

            if message.content:
                print("Contenu :", message.content)

        print("\n========== REPONSE FINALE ==========")
        print(result["messages"][-1].content)
