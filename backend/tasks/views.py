
import json
import os
import uuid
import urllib.error
import urllib.request

from django.shortcuts import get_object_or_404
from django.http import StreamingHttpResponse

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.renderers import BaseRenderer
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import (
    Task,
    ChatSession,
    ChatMessage,
    UploadedFile,
    GeneratedQuiz,
    GeneratedMindMap,
)

from .serializers import (
    TaskSerializer,
    ChatSessionSerializer,
    ChatMessageSerializer,
    UploadedFileSerializer,
    GeneratedQuizSerializer,
    GeneratedMindMapSerializer,
)

from .permissions import AdminReaderPermission


# ==========================================
# AUTHENTIFICATION INTERNE DJANGO -> FASTAPI
# ==========================================

def get_agent_headers(extra_headers=None):
    """
    Ajoute la clé interne aux requêtes envoyées par Django vers FastAPI.
    La clé reste confidentielle et n'est jamais renvoyée au frontend.
    """
    internal_api_key = os.getenv("INTERNAL_API_KEY")

    if not internal_api_key:
        raise RuntimeError(
            "INTERNAL_API_KEY est absente du fichier .env"
        )

    headers = {
        "X-Internal-API-Key": internal_api_key
    }

    if extra_headers:
        headers.update(extra_headers)

    return headers


# ==========================================
# 1. GESTION DES TACHES
# ==========================================

class TaskListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = TaskSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TaskDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TaskSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


# ==========================================
# 2. GESTION DES CONVERSATIONS
# ==========================================

class ChatSessionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatSessionSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatSessionDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ChatSessionSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


# ==========================================
# 3. GESTION DES MESSAGES
# ==========================================

class ChatMessageListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatMessageSerializer
    permission_classes = [AdminReaderPermission]

    def get_session(self):
        return get_object_or_404(
            ChatSession,
            session_id=self.kwargs["session_id"],
            user=self.request.user
        )

    def get_queryset(self):
        session = self.get_session()
        return ChatMessage.objects.filter(session=session)

    def perform_create(self, serializer):
        session = self.get_session()
        serializer.save(session=session)
        session.save(update_fields=["updated_at"])


class ServerSentEventRenderer(BaseRenderer):
    """Renderer minimal pour autoriser Accept: text/event-stream dans DRF."""

    media_type = "text/event-stream"
    format = "sse"
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        if data is None:
            return b""
        return json.dumps(data, ensure_ascii=False).encode("utf-8")


# ==========================================
# 4. CONNEXION DE DJANGO A FASTAPI - AG-UI
# ==========================================

class AgentAGUIAPIView(APIView):
    """Proxy authentifié qui relaie le flux SSE AG-UI de FastAPI."""

    permission_classes = [AdminReaderPermission]
    renderer_classes = [ServerSentEventRenderer]

    @staticmethod
    def extract_message_text(content):
        """Convertit le contenu d'un message AG-UI en texte exploitable."""
        if isinstance(content, str):
            return content.strip()

        if isinstance(content, list):
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict):
                    text_value = item.get("text")
                    if isinstance(text_value, str):
                        text_parts.append(text_value)
            return "\n".join(part for part in text_parts if part).strip()

        return ""

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response(
                {"error": "Le corps de la requête doit être un objet JSON."},
                status=status.HTTP_400_BAD_REQUEST
            )

        messages = request.data.get("messages")
        if not isinstance(messages, list) or not messages:
            return Response(
                {"error": "La liste des messages AG-UI est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Récupérer le dernier message utilisateur.
        user_message = None
        for message in reversed(messages):
            if isinstance(message, dict) and message.get("role") == "user":
                user_message = self.extract_message_text(message.get("content"))
                break

        if not user_message:
            return Response(
                {"error": "Aucun message utilisateur exploitable n'a été fourni."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Le threadId AG-UI correspond à l'identifiant UUID de ChatSession.
        raw_thread_id = request.data.get("threadId")
        created_session = False

        if raw_thread_id:
            try:
                session_uuid = uuid.UUID(str(raw_thread_id))
            except (ValueError, TypeError, AttributeError):
                return Response(
                    {"error": "L'identifiant threadId doit être un UUID valide."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            session = ChatSession.objects.filter(
                session_id=session_uuid,
                user=request.user
            ).first()

            if session is None:
                # Ne pas permettre de réutiliser la conversation d'un autre utilisateur.
                if ChatSession.objects.filter(session_id=session_uuid).exists():
                    return Response(
                        {"error": "Conversation introuvable."},
                        status=status.HTTP_404_NOT_FOUND
                    )

                session = ChatSession.objects.create(
                    user=request.user,
                    session_id=session_uuid,
                    title=user_message[:60]
                )
                created_session = True
        else:
            session = ChatSession.objects.create(
                user=request.user,
                title=user_message[:60]
            )
            session_uuid = session.session_id
            created_session = True

        # LangGraph reçoit toujours le threadId lié à la session Django.
        payload = dict(request.data)
        payload["threadId"] = str(session.session_id)

        if not isinstance(payload.get("runId"), str) or not payload["runId"].strip():
            payload["runId"] = str(uuid.uuid4())

        agent_url = os.getenv(
            "AGENT_SERVICE_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/ag-ui"

        try:
            agent_request = urllib.request.Request(
                agent_url,
                data=json.dumps(payload).encode("utf-8"),
                headers=get_agent_headers({
                    "Content-Type": "application/json",
                    "Accept": "text/event-stream"
                }),
                method="POST"
            )

            upstream_response = urllib.request.urlopen(
                agent_request,
                timeout=180
            )

        except urllib.error.HTTPError as error:
            if created_session:
                session.delete()

            try:
                error_detail = error.read().decode("utf-8", errors="replace")
            except Exception:
                error_detail = ""

            return Response(
                {
                    "error": "Le service AG-UI a refusé la requête.",
                    "details": error_detail[:1000]
                },
                status=status.HTTP_502_BAD_GATEWAY
            )
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError):
            if created_session:
                session.delete()

            return Response(
                {"error": "Impossible de contacter le service AG-UI FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        # Enregistrer le message utilisateur après l'ouverture du flux amont.
        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.USER,
            content=user_message
        )
        session.save(update_fields=["updated_at"])

        def stream_events():
            assistant_parts = []
            event_data_lines = []
            assistant_saved = False

            def process_event_data():
                nonlocal assistant_saved

                if not event_data_lines:
                    return

                raw_data = "\n".join(event_data_lines)

                try:
                    event = json.loads(raw_data)
                except (json.JSONDecodeError, TypeError):
                    return

                if not isinstance(event, dict):
                    return

                event_type = event.get("type")

                if event_type == "TEXT_MESSAGE_CONTENT":
                    delta = event.get("delta")
                    if isinstance(delta, str):
                        assistant_parts.append(delta)

                elif event_type == "TEXT_MESSAGE_CHUNK":
                    delta = event.get("delta")
                    if isinstance(delta, str):
                        assistant_parts.append(delta)

                elif event_type == "RUN_FINISHED" and not assistant_saved:
                    answer = "".join(assistant_parts).strip()

                    if answer:
                        ChatMessage.objects.create(
                            session=session,
                            role=ChatMessage.Role.ASSISTANT,
                            content=answer
                        )
                        session.save(update_fields=["updated_at"])

                    assistant_saved = True

            try:
                for line in upstream_response:
                    if line in (b"\n", b"\r\n"):
                        process_event_data()
                        event_data_lines.clear()

                    elif line.startswith(b"data:"):
                        data_line = line[5:].decode("utf-8", errors="replace")
                        event_data_lines.append(
                            data_line[1:] if data_line.startswith(" ") else data_line
                        )

                    yield line

                process_event_data()

            finally:
                upstream_response.close()

        streaming_response = StreamingHttpResponse(
            streaming_content=stream_events(),
            content_type="text/event-stream",
            status=status.HTTP_200_OK
        )

        streaming_response["Cache-Control"] = "no-cache"
        streaming_response["X-Accel-Buffering"] = "no"

        return streaming_response


# ==========================================
# 5. CONNEXION DE DJANGO A FASTAPI - CHAT
# ==========================================

class AgentChatAPIView(APIView):
    permission_classes = [AdminReaderPermission]

    def post(self, request):
        question = request.data.get("question")

        if not isinstance(question, str) or not question.strip():
            return Response(
                {"error": "La question est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST
            )

        question = question.strip()

        # 1. Récupérer la session ou en créer une avant l'appel à FastAPI.
        raw_session_id = request.data.get("session_id")
        created_session = False

        if raw_session_id:
            try:
                session_uuid = uuid.UUID(str(raw_session_id))
            except (ValueError, TypeError, AttributeError):
                return Response(
                    {"error": "Identifiant de conversation invalide."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            session = ChatSession.objects.filter(
                session_id=session_uuid,
                user=request.user
            ).first()

            if session is None:
                return Response(
                    {"error": "Conversation introuvable."},
                    status=status.HTTP_404_NOT_FOUND
                )

        else:
            session = ChatSession.objects.create(
                user=request.user,
                title=question[:60]
            )
            created_session = True

        # 2. Transmettre l'identifiant de session à FastAPI.
        agent_url = os.getenv(
            "AGENT_SERVICE_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/chat"

        payload = json.dumps({
            "question": question,
            "session_id": str(session.session_id)
        }).encode("utf-8")

        try:
            agent_request = urllib.request.Request(
                agent_url,
                data=payload,
                headers=get_agent_headers({
                    "Content-Type": "application/json"
                }),
                method="POST"
            )

            with urllib.request.urlopen(
                agent_request,
                timeout=60
            ) as response:
                agent_result = json.loads(
                    response.read().decode("utf-8")
                )

            answer = agent_result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                if created_session:
                    session.delete()

                return Response(
                    {"error": "Le service agent a retourné une réponse invalide."},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        except urllib.error.HTTPError as error:
            if created_session:
                session.delete()

            try:
                error_detail = error.read().decode("utf-8", errors="replace")
            except Exception:
                error_detail = ""

            return Response(
                {
                    "error": "Le service FastAPI a refusé la requête.",
                    "details": error_detail[:1000]
                },
                status=status.HTTP_502_BAD_GATEWAY
            )

        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError):
            if created_session:
                session.delete()

            return Response(
                {"error": "Impossible de contacter le service FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except (json.JSONDecodeError, TypeError, KeyError):
            if created_session:
                session.delete()

            return Response(
                {"error": "Réponse invalide du service agent."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        # 3. Enregistrer les messages après une réponse réussie.
        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.USER,
            content=question
        )

        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.ASSISTANT,
            content=answer
        )

        session.save(update_fields=["updated_at"])

        return Response(
            {
                "session_id": str(session.session_id),
                "question": question,
                "answer": answer
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# 6. GESTION DES FICHIERS IMPORTES
# ==========================================

class UploadedFileListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [AdminReaderPermission]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return UploadedFile.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class UploadedFileDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return UploadedFile.objects.filter(user=self.request.user)


# ==========================================
# 7. GENERATION DE QUIZ A PARTIR DU TEXTE
# ==========================================

class AgentQuizAPIView(APIView):
    permission_classes = [AdminReaderPermission]

    def post(self, request):
        content = request.data.get("content")
        question_count = request.data.get("question_count", 10)
        question_type = request.data.get("question_type", "mixte")

        if not isinstance(content, str) or not content.strip():
            return Response(
                {"error": "Le contenu du cours est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            question_count = int(question_count)
        except (ValueError, TypeError):
            return Response(
                {"error": "Le nombre de questions doit être un entier."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if question_count < 1 or question_count > 30:
            return Response(
                {"error": "Le nombre de questions doit être entre 1 et 30."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if question_type not in ["qcm", "multiple", "vrai-faux", "mixte"]:
            return Response(
                {"error": "Le type de questions est invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        agent_url = os.getenv(
            "AGENT_SERVICE_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/quiz"

        payload = json.dumps({
            "content": content.strip(),
            "question_count": question_count,
            "question_type": question_type
        }).encode("utf-8")

        agent_request = urllib.request.Request(
            agent_url,
            data=payload,
            headers=get_agent_headers({
                "Content-Type": "application/json"
            }),
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                agent_request,
                timeout=120
            ) as response:
                quiz_data = json.loads(
                    response.read().decode("utf-8")
                )

        except urllib.error.HTTPError:
            return Response(
                {"error": "Le service IA a refusé la génération du quiz."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        except (urllib.error.URLError, TimeoutError):
            return Response(
                {"error": "Impossible de contacter le service FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except (json.JSONDecodeError, TypeError):
            return Response(
                {"error": "Réponse invalide du service IA."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        if (
            not isinstance(quiz_data, dict)
            or not isinstance(quiz_data.get("questions"), list)
            or not quiz_data["questions"]
        ):
            return Response(
                {"error": "Le service IA n'a pas retourné un quiz valide."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        quiz = GeneratedQuiz.objects.create(
            user=request.user,
            title=quiz_data.get("title", "Nouveau quiz"),
            content=quiz_data
        )

        return Response(
            GeneratedQuizSerializer(quiz).data,
            status=status.HTTP_201_CREATED
        )


# ==========================================
# 8. GENERATION DE QUIZ A PARTIR D'UN FICHIER
# ==========================================

class AgentQuizFileAPIView(APIView):
    permission_classes = [AdminReaderPermission]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded_file = request.FILES.get("file")
        question_count = request.data.get("question_count", 10)
        question_type = request.data.get("question_type", "mixte")

        if uploaded_file is None:
            return Response(
                {"error": "Veuillez sélectionner un fichier."},
                status=status.HTTP_400_BAD_REQUEST
            )

        allowed_extensions = [".pdf", ".docx", ".pptx", ".txt"]
        extension = os.path.splitext(uploaded_file.name)[1].lower()

        if extension not in allowed_extensions:
            return Response(
                {"error": "Format non accepté. Utilisez PDF, DOCX, PPTX ou TXT."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if uploaded_file.size == 0:
            return Response(
                {"error": "Le fichier est vide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if uploaded_file.size > 10 * 1024 * 1024:
            return Response(
                {"error": "La taille maximale du fichier est de 10 Mo."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            question_count = int(question_count)
        except (ValueError, TypeError):
            return Response(
                {"error": "Le nombre de questions doit être un entier."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if question_count < 1 or question_count > 30:
            return Response(
                {"error": "Le nombre de questions doit être entre 1 et 30."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if question_type not in ["qcm", "multiple", "vrai-faux", "mixte"]:
            return Response(
                {"error": "Le type de questions est invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        agent_url = os.getenv(
            "AGENT_SERVICE_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/quiz/file"

        boundary = "----StudyMateBoundary" + uuid.uuid4().hex

        filename = uploaded_file.name.replace("\\", "_").replace('"', "_")
        content_type = uploaded_file.content_type or "application/octet-stream"
        file_content = uploaded_file.read()

        body = bytearray()

        fields = {
            "question_count": str(question_count),
            "question_type": question_type
        }

        for field_name, field_value in fields.items():
            body.extend(f"--{boundary}\r\n".encode("utf-8"))
            body.extend(
                f'Content-Disposition: form-data; name="{field_name}"\r\n\r\n'.encode("utf-8")
            )
            body.extend(field_value.encode("utf-8"))
            body.extend(b"\r\n")

        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode("utf-8")
        )
        body.extend(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
        body.extend(file_content)
        body.extend(b"\r\n")
        body.extend(f"--{boundary}--\r\n".encode("utf-8"))

        agent_request = urllib.request.Request(
            agent_url,
            data=bytes(body),
            headers=get_agent_headers({
                "Content-Type": f"multipart/form-data; boundary={boundary}"
            }),
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                agent_request,
                timeout=180
            ) as response:
                quiz_data = json.loads(
                    response.read().decode("utf-8")
                )

        except urllib.error.HTTPError as error:
            try:
                error_data = json.loads(error.read().decode("utf-8"))
                error_message = error_data.get(
                    "detail",
                    "Le service IA a refusé le fichier."
                )
            except (json.JSONDecodeError, UnicodeDecodeError):
                error_message = "Le service IA a refusé le fichier."

            response_status = (
                status.HTTP_400_BAD_REQUEST
                if 400 <= error.code < 500
                else status.HTTP_502_BAD_GATEWAY
            )

            return Response(
                {"error": error_message},
                status=response_status
            )

        except (urllib.error.URLError, TimeoutError):
            return Response(
                {"error": "Impossible de contacter le service FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except (json.JSONDecodeError, TypeError):
            return Response(
                {"error": "Réponse invalide du service IA."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        if (
            not isinstance(quiz_data, dict)
            or not isinstance(quiz_data.get("questions"), list)
            or not quiz_data["questions"]
        ):
            return Response(
                {"error": "Le service IA n'a pas retourné un quiz valide."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        quiz = GeneratedQuiz.objects.create(
            user=request.user,
            title=quiz_data.get("title", "Quiz - " + uploaded_file.name),
            content=quiz_data
        )

        return Response(
            GeneratedQuizSerializer(quiz).data,
            status=status.HTTP_201_CREATED
        )


# ==========================================
# 8 bis. GENERATION DE CARTE MENTALE
# ==========================================

class AgentMindMapAPIView(APIView):
    """Génère une carte mentale depuis un fichier OU un texte (via FastAPI)."""

    permission_classes = [AdminReaderPermission]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded_file = request.FILES.get("file")
        text = request.data.get("text", "") or ""

        if uploaded_file is None and not str(text).strip():
            return Response(
                {"error": "Veuillez importer un fichier ou saisir un texte."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            levels = int(request.data.get("levels", 3))
        except (ValueError, TypeError):
            return Response(
                {"error": "Le nombre de niveaux doit être un entier."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not 2 <= levels <= 5:
            return Response(
                {"error": "Le nombre de niveaux doit être entre 2 et 5."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if uploaded_file is not None:
            extension = os.path.splitext(uploaded_file.name)[1].lower()

            if extension not in [".pdf", ".docx", ".pptx", ".txt"]:
                return Response(
                    {"error": "Format non accepté. Utilisez PDF, DOCX, PPTX ou TXT."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if uploaded_file.size == 0 or uploaded_file.size > 10 * 1024 * 1024:
                return Response(
                    {"error": "Le fichier doit faire entre 1 octet et 10 Mo."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        boundary = "----StudyMateBoundary" + uuid.uuid4().hex
        body = bytearray()

        fields = {"levels": str(levels), "text": str(text)}

        for name, value in fields.items():
            body.extend(f"--{boundary}\r\n".encode("utf-8"))
            body.extend(
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8")
            )
            body.extend(value.encode("utf-8"))
            body.extend(b"\r\n")

        if uploaded_file is not None:
            filename = uploaded_file.name.replace("\\", "_").replace('"', "_")
            content_type = uploaded_file.content_type or "application/octet-stream"
            body.extend(f"--{boundary}\r\n".encode("utf-8"))
            body.extend(
                f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode("utf-8")
            )
            body.extend(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
            body.extend(uploaded_file.read())
            body.extend(b"\r\n")

        body.extend(f"--{boundary}--\r\n".encode("utf-8"))

        agent_url = os.getenv(
            "AGENT_SERVICE_URL", "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/mindmap"

        agent_request = urllib.request.Request(
            agent_url,
            data=bytes(body),
            headers=get_agent_headers({
                "Content-Type": f"multipart/form-data; boundary={boundary}"
            }),
            method="POST"
        )

        try:
            with urllib.request.urlopen(agent_request, timeout=180) as response:
                data = json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as error:
            try:
                message = json.loads(error.read().decode("utf-8")).get(
                    "detail", "Le service IA a refusé la demande."
                )
            except (json.JSONDecodeError, UnicodeDecodeError):
                message = "Le service IA a refusé la demande."

            return Response(
                {"error": message},
                status=(
                    status.HTTP_400_BAD_REQUEST
                    if 400 <= error.code < 500
                    else status.HTTP_502_BAD_GATEWAY
                )
            )

        except (urllib.error.URLError, TimeoutError):
            return Response(
                {"error": "Impossible de contacter le service FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except (json.JSONDecodeError, TypeError):
            return Response(
                {"error": "Réponse invalide du service IA."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        if not isinstance(data, dict) or not isinstance(data.get("root"), dict):
            return Response(
                {"error": "Le service IA n'a pas retourné une carte valide."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        mindmap = GeneratedMindMap.objects.create(
            user=request.user,
            title=data.get("title", "Carte mentale"),
            content=data
        )

        return Response(
            GeneratedMindMapSerializer(mindmap).data,
            status=status.HTTP_201_CREATED
        )


# ==========================================
# 9. GESTION DES QUIZ GENERES
# ==========================================

class GeneratedQuizListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedQuizDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(user=self.request.user)


# ==========================================
# 10. GESTION DES MINDMAPS GENERES
# ==========================================

class GeneratedMindMapListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedMindMapDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [AdminReaderPermission]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(user=self.request.user)
