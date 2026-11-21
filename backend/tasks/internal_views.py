
import os
import secrets
import uuid

from django.contrib.auth import get_user_model

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import ChatSession


ALLOWED_AGENT_TOOLS = {
    "calculer_moyenne",
}


class AuthorizeAgentToolAPIView(APIView):
    """
    Vérifie auprès de Django si un outil LangGraph
    peut être exécuté pour une conversation donnée.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        # 1. Vérification de la clé interne.
        expected_key = os.getenv("INTERNAL_API_KEY")
        received_key = request.headers.get("X-Internal-API-Key", "")

        if not expected_key:
            return Response(
                {"error": "Configuration interne indisponible."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        if not received_key or not secrets.compare_digest(
            expected_key,
            received_key
        ):
            return Response(
                {"error": "Authentification interne refusée."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # 2. Vérification des données.
        if not isinstance(request.data, dict):
            return Response(
                {"error": "Données invalides."},
                status=status.HTTP_400_BAD_REQUEST
            )

        raw_session_id = request.data.get("session_id")
        tool_name = request.data.get("tool_name")

        if not isinstance(raw_session_id, str) or not isinstance(tool_name, str):
            return Response(
                {"error": "Identifiant de conversation ou outil manquant."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            session_uuid = uuid.UUID(raw_session_id)
        except (ValueError, TypeError, AttributeError):
            return Response(
                {"error": "Identifiant de conversation invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 3. Vérification de l'outil demandé.
        if tool_name not in ALLOWED_AGENT_TOOLS:
            return Response(
                {
                    "authorized": False,
                    "error": "Outil non autorisé."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # 4. Vérification de la conversation dans Django.
        session = ChatSession.objects.select_related("user").filter(
            session_id=session_uuid
        ).first()

        if session is None:
            return Response(
                {
                    "authorized": False,
                    "error": "Conversation introuvable."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # 5. Vérification de l'utilisateur et de son groupe.
        user = session.user

        if not user.is_active:
            return Response(
                {
                    "authorized": False,
                    "error": "Compte utilisateur désactivé."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.groups.filter(name="Admin").exists()

        if not is_admin:
            return Response(
                {
                    "authorized": False,
                    "error": "L'utilisateur ne possède pas les droits nécessaires."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # 6. Autorisation accordée.
        return Response(
            {
                "authorized": True,
                "tool_name": tool_name
            },
            status=status.HTTP_200_OK
        )
