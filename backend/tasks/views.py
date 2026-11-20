
import json
import os
import uuid
import urllib.error
import urllib.request

from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.views import APIView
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


# ==========================================
# 1. GESTION DES TACHES
# ==========================================

class TaskListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TaskDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


# ==========================================
# 2. GESTION DES CONVERSATIONS
# ==========================================

class ChatSessionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatSessionDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


# ==========================================
# 3. GESTION DES MESSAGES
# ==========================================

class ChatMessageListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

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


# ==========================================
# 4. CONNEXION DE DJANGO A FASTAPI - CHAT
# ==========================================

class AgentChatAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):

        question = request.data.get("question")

        if not isinstance(question, str) or not question.strip():
            return Response(
                {"error": "La question est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST
            )

        question = question.strip()

        raw_session_id = request.data.get("session_id")
        session = None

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

        agent_url = os.getenv(
            "AGENT_SERVICE_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/chat"

        payload = json.dumps({
            "question": question
        }).encode("utf-8")

        agent_request = urllib.request.Request(
            agent_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                agent_request,
                timeout=60
            ) as response:
                agent_result = json.loads(
                    response.read().decode("utf-8")
                )

            answer = agent_result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                return Response(
                    {"error": "Le service agent a retourné une réponse invalide."},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        except (urllib.error.URLError, TimeoutError):
            return Response(
                {"error": "Impossible de contacter le service FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except (json.JSONDecodeError, TypeError, KeyError):
            return Response(
                {"error": "Réponse invalide du service agent."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        if session is None:
            session = ChatSession.objects.create(
                user=request.user,
                title=question[:60]
            )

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
# 5. GESTION DES FICHIERS IMPORTES
# ==========================================

class UploadedFileListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return UploadedFile.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class UploadedFileDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UploadedFile.objects.filter(user=self.request.user)


# ==========================================
# 6. GENERATION DE QUIZ A PARTIR DU TEXTE
# ==========================================

class AgentQuizAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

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
            headers={"Content-Type": "application/json"},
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
# 7. GENERATION DE QUIZ A PARTIR D'UN FICHIER
# ==========================================

class AgentQuizFileAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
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
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}"
            },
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
# 8. GESTION DES QUIZ GENERES
# ==========================================

class GeneratedQuizListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedQuizDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(user=self.request.user)


# ==========================================
# 9. GESTION DES MINDMAPS GENERES
# ==========================================

class GeneratedMindMapListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedMindMapDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(user=self.request.user)
