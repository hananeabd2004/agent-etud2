import base64
import os
import secrets
import uuid

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    ChatSession,
    GeneratedMindMap,
    GeneratedQuiz,
    Task,
    UploadedFile,
)

# Outils en lecture seule : Admin et Reader.
READ_TOOLS = {
    "calculer_moyenne",
    "lister_taches",
    "lister_fichiers",
}

# Outils qui créent / modifient / suppriment : Admin uniquement.
WRITE_TOOLS = {
    "ajouter_tache",
    "supprimer_tache",
    "creer_quiz",
    "creer_carte_mentale",
    "lire_fichier",
    "enregistrer_quiz",
    "enregistrer_carte_mentale",
}

ALLOWED_AGENT_TOOLS = READ_TOOLS | WRITE_TOOLS


def _error(message, http_status, authorized=None):
    body = {"error": message}
    if authorized is not None:
        body["authorized"] = authorized
    return Response(body, status=http_status)


def resolve_tool_access(request):
    """
    Vérifie la clé interne, la conversation, l'utilisateur et son groupe.

    Retourne (user, tool_name, None) si l'accès est accordé,
    ou (None, None, Response) avec la réponse d'erreur à renvoyer.
    """
    expected_key = os.getenv("INTERNAL_API_KEY")
    received_key = request.headers.get("X-Internal-API-Key", "")

    if not expected_key:
        return None, None, _error(
            "Configuration interne indisponible.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if not received_key or not secrets.compare_digest(expected_key, received_key):
        return None, None, _error(
            "Authentification interne refusée.", status.HTTP_401_UNAUTHORIZED
        )

    if not isinstance(request.data, dict):
        return None, None, _error("Données invalides.", status.HTTP_400_BAD_REQUEST)

    raw_session_id = request.data.get("session_id")
    tool_name = request.data.get("tool_name")

    if not isinstance(raw_session_id, str) or not isinstance(tool_name, str):
        return None, None, _error(
            "Identifiant de conversation ou outil manquant.",
            status.HTTP_400_BAD_REQUEST,
        )

    try:
        session_uuid = uuid.UUID(raw_session_id)
    except (ValueError, TypeError, AttributeError):
        return None, None, _error(
            "Identifiant de conversation invalide.", status.HTTP_400_BAD_REQUEST
        )

    if tool_name not in ALLOWED_AGENT_TOOLS:
        return None, None, _error(
            "Outil non autorisé.", status.HTTP_403_FORBIDDEN, authorized=False
        )

    session = (
        ChatSession.objects.select_related("user")
        .filter(session_id=session_uuid)
        .first()
    )
    if session is None:
        return None, None, _error(
            "Conversation introuvable.", status.HTTP_403_FORBIDDEN, authorized=False
        )

    user = session.user
    if not user.is_active:
        return None, None, _error(
            "Compte utilisateur désactivé.", status.HTTP_403_FORBIDDEN, authorized=False
        )

    is_admin = user.groups.filter(name="Admin").exists()
    is_reader = user.groups.filter(name="Reader").exists()

    allowed = is_admin or (is_reader and tool_name in READ_TOOLS)
    if not allowed:
        return None, None, _error(
            "L'utilisateur ne possède pas les droits nécessaires pour cette action.",
            status.HTTP_403_FORBIDDEN,
            authorized=False,
        )

    return user, tool_name, None


class AuthorizeAgentToolAPIView(APIView):
    """Vérifie si un outil LangGraph peut être exécuté pour une conversation."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        user, tool_name, error = resolve_tool_access(request)
        if error is not None:
            return error
        return Response(
            {"authorized": True, "tool_name": tool_name},
            status=status.HTTP_200_OK,
        )


def _task_dict(task):
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "completed": task.completed,
    }


class ExecuteAgentToolAPIView(APIView):
    """
    Exécute une action métier demandée par l'agent, au nom de l'utilisateur
    propriétaire de la conversation. Les permissions sont revérifiées ici
    avant CHAQUE exécution.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        user, tool_name, error = resolve_tool_access(request)
        if error is not None:
            return error

        args = request.data.get("arguments") or {}
        if not isinstance(args, dict):
            return _error("Arguments invalides.", status.HTTP_400_BAD_REQUEST)

        handler = getattr(self, f"do_{tool_name}", None)
        if handler is None:
            return _error("Outil non exécutable.", status.HTTP_400_BAD_REQUEST)

        return handler(user, args, request.data["session_id"])

    # ---------- tâches ----------

    def do_lister_taches(self, user, args, session_id):
        tasks = Task.objects.filter(user=user)
        return Response({"tasks": [_task_dict(t) for t in tasks]})

    def do_ajouter_tache(self, user, args, session_id):
        title = args.get("title")
        description = args.get("description") or ""

        if not isinstance(title, str) or not title.strip():
            return _error("Le titre de la tâche est obligatoire.", 400)
        if len(title.strip()) > 255:
            return _error("Le titre dépasse 255 caractères.", 400)
        if not isinstance(description, str):
            return _error("La description est invalide.", 400)

        task = Task.objects.create(
            user=user, title=title.strip(), description=description.strip()
        )
        return Response({"task": _task_dict(task)}, status=status.HTTP_201_CREATED)

    def do_supprimer_tache(self, user, args, session_id):
        task_id = args.get("task_id")
        if not isinstance(task_id, int) or isinstance(task_id, bool):
            return _error("task_id doit être un entier.", 400)

        deleted, _ = Task.objects.filter(id=task_id, user=user).delete()
        if not deleted:
            return _error("Tâche introuvable.", status.HTTP_404_NOT_FOUND)
        return Response({"deleted": True})

    # ---------- fichiers ----------

    def do_lister_fichiers(self, user, args, session_id):
        files = UploadedFile.objects.filter(user=user).order_by("-uploaded_at")[:50]
        return Response(
            {"files": [{"id": f.id, "name": f.original_name} for f in files]}
        )

    def do_lire_fichier(self, user, args, session_id):
        file_id = args.get("file_id")
        if not isinstance(file_id, int) or isinstance(file_id, bool):
            return _error("file_id doit être un entier.", 400)

        uploaded = UploadedFile.objects.filter(id=file_id, user=user).first()
        if uploaded is None:
            return _error("Fichier introuvable.", status.HTTP_404_NOT_FOUND)

        if uploaded.file.size > 10 * 1024 * 1024:
            return _error("Fichier trop volumineux.", 400)

        with uploaded.file.open("rb") as handle:
            content = base64.b64encode(handle.read()).decode("ascii")

        return Response(
            {"name": uploaded.original_name, "content_base64": content}
        )

    # ---------- quiz / cartes mentales ----------

    @staticmethod
    def _owned_file(user, file_id):
        if file_id is None:
            return None
        return UploadedFile.objects.filter(id=file_id, user=user).first()

    @staticmethod
    def _session(session_id):
        return ChatSession.objects.filter(session_id=session_id).first()

    def do_enregistrer_quiz(self, user, args, session_id):
        content = args.get("content")
        if not isinstance(content, dict) or not isinstance(content.get("questions"), list):
            return _error("Quiz invalide.", 400)

        quiz = GeneratedQuiz.objects.create(
            user=user,
            session=self._session(session_id),
            source_file=self._owned_file(user, args.get("file_id")),
            title=str(args.get("title") or "Quiz StudyMate")[:255],
            content=content,
        )
        return Response({"id": quiz.id}, status=status.HTTP_201_CREATED)

    def do_enregistrer_carte_mentale(self, user, args, session_id):
        content = args.get("content")
        if not isinstance(content, dict) or not isinstance(content.get("root"), dict):
            return _error("Carte mentale invalide.", 400)

        mindmap = GeneratedMindMap.objects.create(
            user=user,
            session=self._session(session_id),
            source_file=self._owned_file(user, args.get("file_id")),
            title=str(args.get("title") or "Carte mentale StudyMate")[:255],
            content=content,
        )
        return Response({"id": mindmap.id}, status=status.HTTP_201_CREATED)
