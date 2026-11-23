
import os
import secrets
from io import BytesIO
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Any, Literal

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Form,
    Request,
)
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from pypdf import PdfReader
from docx import Document
from pptx import Presentation

from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from ag_ui_langgraph import (
    LangGraphAgent,
    add_langgraph_fastapi_endpoint,
)

from agent import (
    create_agent,
    ask_agent,
    generate_quiz,
    generate_mindmap,
    correct_quiz,
    evaluate_mind_map,
)


# ============================================================
# 1. CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".pptx",
    ".txt",
}

ALLOWED_QUIZ_TYPES = {
    "qcm",
    "multiple",
    "vrai-faux",
    "mixte",
}

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000",
    ).split(",")
    if origin.strip()
]


# ============================================================
# 2. CONFIGURATION POSTGRESQL
# ============================================================

def build_postgres_connection_string() -> str:
    """
    Construit la chaîne de connexion PostgreSQL
    à partir des variables d'environnement.
    """

    postgres_password = os.getenv("POSTGRES_PASSWORD")

    if not postgres_password:
        raise RuntimeError(
            "POSTGRES_PASSWORD est absent du fichier .env."
        )

    return make_conninfo(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "studymate_db"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=postgres_password,
    )


# ============================================================
# 3. CYCLE DE VIE FASTAPI ET CHECKPOINTER
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialise les ressources asynchrones au démarrage :
    - Pool PostgreSQL
    - Checkpointer LangGraph
    - Graphe de l'agent
    - Agent AG-UI

    Ferme proprement le pool à l'arrêt.
    """

    if not INTERNAL_API_KEY:
        raise RuntimeError(
            "INTERNAL_API_KEY est absente du fichier .env."
        )

    pool = None

    try:
        connection_string = build_postgres_connection_string()

        pool = AsyncConnectionPool(
            conninfo=connection_string,
            min_size=1,
            max_size=10,
            kwargs={
                "autocommit": True,
                "row_factory": dict_row,
                "prepare_threshold": 0,
            },
            open=False,
        )

        await pool.open(wait=True)

        checkpointer = AsyncPostgresSaver(pool)

        await checkpointer.setup()

        # create_agent construit le graphe LangGraph.
        # Le checkpointer est asynchrone et gère la persistance
        # des conversations dans PostgreSQL.
        langgraph_graph = create_agent(
            checkpointer=checkpointer
        )

        agui_agent = LangGraphAgent(
            name="studymate",
            graph=langgraph_graph,
            description=(
                "Agent IA StudyMate pour accompagner les étudiants."
            ),
        )

        add_langgraph_fastapi_endpoint(
            app,
            agui_agent,
            path="/agent/ag-ui",
        )

        app.state.postgres_pool = pool
        app.state.checkpointer = checkpointer
        app.state.langgraph_graph = langgraph_graph
        app.state.agui_agent = agui_agent

        print("Connexion PostgreSQL asynchrone réussie.")
        print("Checkpointer LangGraph initialisé.")
        print("Agent AG-UI StudyMate initialisé.")
        print("Protection interne FastAPI activée.")

        yield

    except Exception as error:
        print(
            f"Erreur pendant l'initialisation de StudyMate : {error}"
        )
        raise

    finally:
        if pool is not None:
            await pool.close()
            print("Pool PostgreSQL fermé.")


# ============================================================
# 4. APPLICATION FASTAPI
# ============================================================

app = FastAPI(
    title="StudyMate API",
    description=(
        "Backend de l'application Assistant Étudiant "
        "avec FastAPI, LangGraph et PostgreSQL."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ============================================================
# 5. MIDDLEWARE DE SÉCURITÉ
# ============================================================

@app.middleware("http")
async def verify_internal_api_key(
    request: Request,
    call_next,
):
    """
    Protège toutes les routes commençant par /agent/.

    La clé interne doit être transmise dans :
    X-Internal-API-Key
    """

    if request.url.path.startswith("/agent/"):

        if not INTERNAL_API_KEY:
            return JSONResponse(
                status_code=503,
                content={
                    "detail": (
                        "La clé interne du service "
                        "est mal configurée."
                    )
                },
            )

        received_key = request.headers.get(
            "X-Internal-API-Key"
        )

        if (
            not received_key
            or not secrets.compare_digest(
                received_key,
                INTERNAL_API_KEY,
            )
        ):
            return JSONResponse(
                status_code=401,
                content={
                    "detail": (
                        "Accès refusé : "
                        "authentification interne invalide."
                    )
                },
            )

    return await call_next(request)


# ============================================================
# 6. CONFIGURATION CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# 7. ROUTES DE BASE ET COMPTEUR
# ============================================================

counter = 0


@app.get("/")
async def home():
    return {
        "message": "Bienvenue dans StudyMate API"
    }


@app.get("/counter")
async def get_counter():
    return {
        "counter": counter
    }


@app.post("/counter/increment")
async def increment_counter():
    global counter

    counter += 1

    return {
        "counter": counter,
        "message": "Compteur incrémenté",
    }


@app.post("/counter/decrement")
async def decrement_counter():
    global counter

    counter -= 1

    return {
        "counter": counter,
        "message": "Compteur décrémenté",
    }


# ============================================================
# 8. MODÈLES DE DONNÉES
# ============================================================

class AgentRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=20000,
    )

    session_id: str = Field(
        min_length=1,
        max_length=255,
    )


class QuizRequest(BaseModel):
    content: str = Field(
        min_length=1,
    )

    question_count: int = Field(
        default=10,
        ge=1,
        le=30,
    )

    question_type: Literal[
        "qcm",
        "multiple",
        "vrai-faux",
        "mixte",
    ] = "mixte"


class QuizCorrectionRequest(BaseModel):
    quiz: dict[str, Any]

    student_answers: dict[str, Any]

    course_content: str | None = None


class MindMapEvaluationRequest(BaseModel):
    mind_map: dict[str, Any]

    subject: str | None = None

    course_content: str | None = None

    expected_structure: dict[str, Any] | None = None


# ============================================================
# 9. GESTION CENTRALISÉE DES ERREURS IA
# ============================================================

def raise_agent_http_exception(error: Exception):
    """
    Convertit les erreurs de l'agent en codes HTTP adaptés.
    """

    if isinstance(error, ValueError):
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    if isinstance(error, PermissionError):
        raise HTTPException(
            status_code=403,
            detail=str(error),
        )

    if isinstance(error, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail=str(error),
        )

    raise HTTPException(
        status_code=500,
        detail="Une erreur interne est survenue pendant le traitement IA.",
    )


# ============================================================
# 10. CHAT CLASSIQUE STUDYMATE
# ============================================================

@app.post("/agent/chat")
async def chat_with_agent(request: AgentRequest):
    """
    Appelle ask_agent dans un thread séparé.

    Cela évite de bloquer la boucle événementielle FastAPI
    pendant l'exécution synchrone de LangChain/Groq.
    """

    try:
        answer = await run_in_threadpool(
            ask_agent,
            request.question,
            request.session_id,
        )

        return {
            "question": request.question,
            "answer": answer,
        }

    except (ValueError, PermissionError, RuntimeError) as error:
        raise_agent_http_exception(error)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur interne pendant la conversation avec l'agent.",
        )


# ============================================================
# 11. EXTRACTION DU TEXTE DES DOCUMENTS
# ============================================================

def extract_text_from_file(
    filename: str,
    file_content: bytes,
) -> str:
    """
    Extrait le texte des fichiers PDF, DOCX, PPTX et TXT.
    """

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Format non pris en charge. "
            "Utilisez PDF, DOCX, PPTX ou TXT."
        )

    if not file_content:
        raise ValueError(
            "Le fichier est vide."
        )

    try:

        if extension == ".txt":

            try:
                return file_content.decode("utf-8-sig")

            except UnicodeDecodeError as error:
                raise ValueError(
                    "Le fichier TXT doit être encodé en UTF-8."
                ) from error

        if extension == ".pdf":

            reader = PdfReader(
                BytesIO(file_content),
                strict=False,
            )

            if reader.is_encrypted:
                raise ValueError(
                    "Le PDF est protégé par un mot de passe."
                )

            pages_text = []

            for page in reader.pages:
                pages_text.append(
                    page.extract_text() or ""
                )

            return "\n".join(pages_text)

        if extension == ".docx":

            document = Document(
                BytesIO(file_content)
            )

            paragraphs = [
                paragraph.text
                for paragraph in document.paragraphs
            ]

            return "\n".join(paragraphs)

        if extension == ".pptx":

            presentation = Presentation(
                BytesIO(file_content)
            )

            slides_text = []

            for slide in presentation.slides:

                for shape in slide.shapes:

                    if hasattr(shape, "text"):
                        slides_text.append(shape.text)

                    # Extraction du texte contenu dans les tableaux.
                    if getattr(shape, "has_table", False):

                        for row in shape.table.rows:

                            for cell in row.cells:
                                slides_text.append(cell.text)

            return "\n".join(slides_text)

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "Impossible de lire ce document. "
            "Vérifiez son format et son contenu."
        ) from error

    raise ValueError(
        "Format de fichier non pris en charge."
    )


# ============================================================
# 12. LECTURE SÉCURISÉE DES FICHIERS UPLOADÉS
# ============================================================

async def read_uploaded_file(
    file: UploadFile,
) -> bytes:
    """
    Lit un fichier par blocs afin de ne pas charger
    un fichier de taille illimitée en mémoire.
    """

    content = bytearray()

    while True:

        chunk = await file.read(1024 * 1024)

        if not chunk:
            break

        content.extend(chunk)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=(
                    "Le fichier dépasse la taille maximale "
                    "autorisée de 10 Mo."
                ),
            )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Le fichier est vide.",
        )

    return bytes(content)


# ============================================================
# 13. GÉNÉRATION DE QUIZ À PARTIR D'UN TEXTE
# ============================================================

@app.post("/agent/quiz")
async def create_quiz(
    request: QuizRequest,
):
    """
    Génère un quiz à partir d'un contenu textuel.
    """

    try:

        quiz = await run_in_threadpool(
            generate_quiz,
            request.content,
            request.question_count,
            request.question_type,
        )

        return quiz

    except (ValueError, PermissionError, RuntimeError) as error:
        raise_agent_http_exception(error)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la génération du quiz.",
        )


# ============================================================
# 14. GÉNÉRATION DE QUIZ À PARTIR D'UN FICHIER
# ============================================================

@app.post("/agent/quiz/file")
async def create_quiz_from_file(
    file: UploadFile = File(...),
    question_count: int = Form(
        default=10,
        ge=1,
        le=30,
    ),
    question_type: Literal[
        "qcm",
        "multiple",
        "vrai-faux",
        "mixte",
    ] = Form(default="mixte"),
):
    """
    Extrait le texte du document puis génère un quiz.
    """

    try:

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Aucun fichier sélectionné.",
            )

        extension = Path(file.filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Format non accepté. "
                    "Utilisez PDF, DOCX, PPTX ou TXT."
                ),
            )

        file_content = await read_uploaded_file(file)

        extracted_text = await run_in_threadpool(
            extract_text_from_file,
            file.filename,
            file_content,
        )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail=(
                    "Aucun texte n'a été trouvé dans ce document."
                ),
            )

        quiz = await run_in_threadpool(
            generate_quiz,
            extracted_text,
            question_count,
            question_type,
        )

        return {
            **quiz,
            "source_file": Path(file.filename).name,
        }

    except HTTPException:
        raise

    except (ValueError, PermissionError, RuntimeError) as error:
        raise_agent_http_exception(error)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail=(
                "Erreur lors de la lecture du fichier "
                "ou de la génération du quiz."
            ),
        )

    finally:
        await file.close()


# ============================================================
# 15. CORRECTION DES QUIZ
# ============================================================

@app.post("/agent/quiz/correct")
async def correct_student_quiz(
    request: QuizCorrectionRequest,
):
    """
    Corrige les réponses d'un étudiant.

    Les réponses QCM et multiples sont corrigées
    à partir de la clé du quiz.

    Les réponses ouvertes peuvent être évaluées
    par le modèle IA selon agent.py.
    """

    try:

        result = await run_in_threadpool(
            correct_quiz,
            request.quiz,
            request.student_answers,
            request.course_content,
        )

        return result

    except (ValueError, PermissionError, RuntimeError) as error:
        raise_agent_http_exception(error)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur pendant la correction du quiz.",
        )


# ============================================================
# 16. ÉVALUATION DES CARTES MENTALES
# ============================================================

@app.post("/agent/mind-map/evaluate")
async def evaluate_student_mind_map(
    request: MindMapEvaluationRequest,
):
    """
    Évalue une carte mentale avec l'IA.

    Analyse notamment :
    - La pertinence des concepts
    - La structure
    - Les relations
    - La complétude
    - Les concepts manquants
    - Les améliorations possibles
    """

    try:

        result = await run_in_threadpool(
            evaluate_mind_map,
            request.mind_map,
            request.subject,
            request.course_content,
            request.expected_structure,
        )

        return result

    except (ValueError, PermissionError, RuntimeError) as error:
        raise_agent_http_exception(error)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail=(
                "Erreur pendant l'évaluation de la carte mentale."
            ),
        )


# ============================================================
# 16 bis. GÉNÉRATION DE CARTE MENTALE (FICHIER OU TEXTE)
# ============================================================

@app.post("/agent/mindmap")
async def create_mindmap(
    file: UploadFile | None = File(default=None),
    text: str = Form(default=""),
    levels: int = Form(default=3, ge=2, le=5),
):
    """
    Génère une carte mentale à partir d'un fichier ou d'un texte.
    """

    try:

        if file is not None and file.filename:

            extension = Path(file.filename).suffix.lower()

            if extension not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Format non accepté. "
                        "Utilisez PDF, DOCX, PPTX ou TXT."
                    ),
                )

            file_content = await read_uploaded_file(file)

            source = await run_in_threadpool(
                extract_text_from_file,
                file.filename,
                file_content,
            )

            source_name = Path(file.filename).name

        else:
            source = text
            source_name = None

        if not source.strip():
            raise HTTPException(
                status_code=400,
                detail=(
                    "Aucun texte n'a été trouvé pour créer "
                    "la carte mentale."
                ),
            )

        mindmap = await run_in_threadpool(
            generate_mindmap,
            source,
            levels,
        )

        return {
            **mindmap,
            "source_file": source_name,
        }

    except HTTPException:
        raise

    except (ValueError, PermissionError, RuntimeError) as error:
        raise_agent_http_exception(error)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la génération de la carte mentale.",
        )

    finally:
        if file is not None:
            await file.close()


# ============================================================
# 17. VÉRIFICATION DE L'ÉTAT DU SERVICE
# ============================================================

@app.get("/health")
async def health_check(request: Request):
    """
    Vérifie que le service et son pool PostgreSQL
    sont initialisés.
    """

    pool = getattr(
        request.app.state,
        "postgres_pool",
        None,
    )

    if pool is None:
        raise HTTPException(
            status_code=503,
            detail="Le pool PostgreSQL n'est pas initialisé.",
        )

    if not pool.open:
        raise HTTPException(
            status_code=503,
            detail="Le pool PostgreSQL est fermé.",
        )

    return {
        "status": "ok",
        "service": "StudyMate API",
        "database": "connected",
        "agent": "initialized",
    }
