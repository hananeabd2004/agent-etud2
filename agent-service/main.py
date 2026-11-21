
import os
import secrets
from io import BytesIO
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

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

from agent import create_agent, ask_agent, generate_quiz


# ==========================================
# 1. CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")


# ==========================================
# 2. CHECKPOINTER POSTGRESQL ASYNCHRONE
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    if not INTERNAL_API_KEY:
        raise RuntimeError(
            "INTERNAL_API_KEY est absente du fichier .env"
        )

    postgres_password = os.getenv("POSTGRES_PASSWORD")

    if not postgres_password:
        raise RuntimeError(
            "POSTGRES_PASSWORD est absent du fichier .env"
        )

    connection_string = make_conninfo(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "studymate_db"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=postgres_password,
    )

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

    try:
        await pool.open(wait=True)

        checkpointer = AsyncPostgresSaver(pool)

        await checkpointer.setup()

        langgraph_graph = create_agent(
            checkpointer=checkpointer
        )

        agui_agent = LangGraphAgent(
            name="studymate",
            graph=langgraph_graph,
            description="Agent IA StudyMate pour accompagner les étudiants."
        )

        add_langgraph_fastapi_endpoint(
            app,
            agui_agent,
            path="/agent/ag-ui"
        )

        app.state.postgres_pool = pool
        app.state.checkpointer = checkpointer
        app.state.langgraph_graph = langgraph_graph
        app.state.agui_agent = agui_agent

        print("Connexion PostgreSQL asynchrone du checkpointer réussie.")
        print("Agent AG-UI StudyMate initialisé.")
        print("Protection interne FastAPI activée.")

        yield

    finally:
        await pool.close()
        print("Pool PostgreSQL du checkpointer fermé.")


app = FastAPI(
    title="StudyMate API",
    description="Backend de l'application Assistant Étudiant avec agent IA",
    version="1.0.0",
    lifespan=lifespan
)


# ==========================================
# 3. PROTECTION DES ROUTES IA
# ==========================================

@app.middleware("http")
async def verify_internal_api_key(
    request: Request,
    call_next
):
    if request.url.path.startswith("/agent/"):

        received_key = request.headers.get("X-Internal-API-Key")

        if not INTERNAL_API_KEY:
            return JSONResponse(
                status_code=503,
                content={
                    "detail": "La clé interne du service est mal configurée."
                }
            )

        if (
            not received_key
            or not secrets.compare_digest(
                received_key,
                INTERNAL_API_KEY
            )
        ):
            return JSONResponse(
                status_code=401,
                content={
                    "detail": "Accès refusé : authentification interne invalide."
                }
            )

    return await call_next(request)


# ==========================================
# 4. CONFIGURATION CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 5. COMPTEUR FASTAPI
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
# 6. AGENT IA STUDYMATE - CHAT CLASSIQUE
# ==========================================

class AgentRequest(BaseModel):
    question: str = Field(min_length=1)
    session_id: str = Field(min_length=1)


@app.post("/agent/chat")
def chat_with_agent(request: AgentRequest):

    try:
        answer = ask_agent(
            request.question,
            request.session_id
        )

        return {
            "question": request.question,
            "answer": answer
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except PermissionError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )


# ==========================================
# 7. EXTRACTION DU TEXTE DES DOCUMENTS
# ==========================================

def extract_text_from_file(filename: str, file_content: bytes) -> str:

    extension = Path(filename).suffix.lower()

    try:
        if extension == ".txt":
            return file_content.decode("utf-8-sig")

        elif extension == ".pdf":
            reader = PdfReader(BytesIO(file_content))

            pages_text = []

            for page in reader.pages:
                pages_text.append(page.extract_text() or "")

            return "\n".join(pages_text)

        elif extension == ".docx":
            document = Document(BytesIO(file_content))

            paragraphs = [
                paragraph.text
                for paragraph in document.paragraphs
            ]

            return "\n".join(paragraphs)

        elif extension == ".pptx":
            presentation = Presentation(BytesIO(file_content))

            slides_text = []

            for slide in presentation.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        slides_text.append(shape.text)

            return "\n".join(slides_text)

        else:
            raise ValueError(
                "Format non pris en charge. Utilisez PDF, DOCX, PPTX ou TXT."
            )

    except ValueError:
        raise

    except Exception:
        raise ValueError(
            "Impossible de lire ce document. Vérifiez son format et son contenu."
        )


# ==========================================
# 8. GENERATION DE QUIZ AVEC L'IA
# ==========================================

class QuizRequest(BaseModel):
    content: str = Field(min_length=1)
    question_count: int = Field(default=10, ge=1, le=30)
    question_type: str = "mixte"


@app.post("/agent/quiz")
def create_quiz(request: QuizRequest):

    try:
        quiz = generate_quiz(
            content=request.content,
            question_count=request.question_count,
            question_type=request.question_type
        )

        return quiz

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la génération du quiz."
        )


# ==========================================
# 9. GENERATION DE QUIZ DEPUIS UN FICHIER
# ==========================================

@app.post("/agent/quiz/file")
async def create_quiz_from_file(
    file: UploadFile = File(...),
    question_count: int = Form(default=10, ge=1, le=30),
    question_type: str = Form(default="mixte")
):

    allowed_extensions = {".pdf", ".docx", ".pptx", ".txt"}

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Aucun fichier sélectionné."
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Format non accepté. Utilisez PDF, DOCX, PPTX ou TXT."
        )

    try:
        file_content = await file.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="Le fichier est vide."
            )

        if len(file_content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Le fichier dépasse la taille maximale de 10 Mo."
            )

        extracted_text = extract_text_from_file(
            file.filename,
            file_content
        )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Aucun texte n'a été trouvé dans ce document."
            )

        quiz = generate_quiz(
            content=extracted_text,
            question_count=question_count,
            question_type=question_type
        )

        return {
            **quiz,
            "source_file": file.filename
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la lecture du fichier ou de la génération du quiz."
        )

    finally:
        await file.close()
