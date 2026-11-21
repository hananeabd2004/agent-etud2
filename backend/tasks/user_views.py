
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class CurrentUserAPIView(APIView):
    """
    Retourne l'identité de l'utilisateur connecté.
    L'authentification est assurée par JWT.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            "id": str(user.id),
            "name": user.get_full_name() or user.username,
        })
