
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Task, ChatSession, ChatMessage


class TaskAPITests(APITestCase):

    def setUp(self):
        # Création de deux étudiants
        self.student1 = User.objects.create_user(
            username="etudiant1",
            password="test12345"
        )

        self.student2 = User.objects.create_user(
            username="etudiant2",
            password="test12345"
        )

        # Création d'une tâche pour chaque étudiant
        self.task1 = Task.objects.create(
            user=self.student1,
            title="Réviser Python",
            description="Réviser les bases de Python"
        )

        self.task2 = Task.objects.create(
            user=self.student2,
            title="Réviser Django",
            description="Réviser Django REST Framework"
        )

        # Création d'une conversation pour chaque étudiant
        self.session1 = ChatSession.objects.create(
            user=self.student1,
            title="Révision Python"
        )

        self.session2 = ChatSession.objects.create(
            user=self.student2,
            title="Révision Django"
        )

        self.client.force_authenticate(user=self.student1)

    # ==========================================
    # 1. TESTS DES TACHES
    # ==========================================

    def test_list_only_own_tasks(self):
        """Un étudiant voit uniquement ses propres tâches."""

        response = self.client.get("/api/tasks/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Réviser Python")

    def test_create_task(self):
        """Un étudiant peut créer une tâche."""

        data = {
            "title": "Apprendre PostgreSQL",
            "description": "Étudier les bases de données"
        }

        response = self.client.post("/api/tasks/", data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Task.objects.count(), 3)

        task = Task.objects.get(title="Apprendre PostgreSQL")
        self.assertEqual(task.user, self.student1)

    def test_retrieve_own_task(self):
        """Un étudiant peut consulter sa propre tâche."""

        response = self.client.get(
            f"/api/tasks/{self.task1.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_cannot_access_another_student_task(self):
        """Un étudiant ne peut pas consulter la tâche d'un autre."""

        response = self.client.get(
            f"/api/tasks/{self.task2.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_own_task(self):
        """Un étudiant peut modifier sa propre tâche."""

        data = {"title": "Réviser Python et Django"}

        response = self.client.patch(
            f"/api/tasks/{self.task1.id}/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.task1.refresh_from_db()
        self.assertEqual(self.task1.title, "Réviser Python et Django")

    def test_delete_own_task(self):
        """Un étudiant peut supprimer sa propre tâche."""

        response = self.client.delete(
            f"/api/tasks/{self.task1.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Task.objects.filter(id=self.task1.id).exists())

    def test_cannot_delete_another_student_task(self):
        """Un étudiant ne peut pas supprimer la tâche d'un autre."""

        response = self.client.delete(
            f"/api/tasks/{self.task2.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Task.objects.filter(id=self.task2.id).exists())

    # ==========================================
    # 2. TESTS DES CONVERSATIONS
    # ==========================================

    def test_list_only_own_conversations(self):
        """Un étudiant voit uniquement ses propres conversations."""

        response = self.client.get("/api/conversations/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["title"],
            "Révision Python"
        )

    def test_create_conversation(self):
        """Un étudiant peut créer une conversation."""

        data = {
            "title": "Nouvelle révision"
        }

        response = self.client.post(
            "/api/conversations/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        session = ChatSession.objects.get(
            title="Nouvelle révision"
        )

        self.assertEqual(session.user, self.student1)

    def test_cannot_access_another_student_conversation(self):
        """Un étudiant ne peut pas consulter la conversation d'un autre."""

        response = self.client.get(
            f"/api/conversations/{self.session2.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_own_conversation(self):
        """Un étudiant peut supprimer sa propre conversation."""

        response = self.client.delete(
            f"/api/conversations/{self.session1.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(
            ChatSession.objects.filter(id=self.session1.id).exists()
        )

    # ==========================================
    # 3. TESTS DES MESSAGES
    # ==========================================

    def test_create_message(self):
        """Un étudiant peut ajouter un message à sa conversation."""

        data = {
            "role": "user",
            "content": "Explique-moi les bases de Python."
        }

        response = self.client.post(
            f"/api/conversations/{self.session1.session_id}/messages/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        message = ChatMessage.objects.get(
            content="Explique-moi les bases de Python."
        )

        self.assertEqual(message.session, self.session1)
        self.assertEqual(message.role, ChatMessage.Role.USER)

    def test_list_conversation_messages(self):
        """Un étudiant peut consulter les messages de sa conversation."""

        ChatMessage.objects.create(
            session=self.session1,
            role=ChatMessage.Role.USER,
            content="Bonjour StudyMate"
        )

        response = self.client.get(
            f"/api/conversations/{self.session1.session_id}/messages/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["content"],
            "Bonjour StudyMate"
        )

    def test_cannot_access_another_student_messages(self):
        """Un étudiant ne peut pas consulter les messages d'un autre."""

        response = self.client.get(
            f"/api/conversations/{self.session2.session_id}/messages/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
