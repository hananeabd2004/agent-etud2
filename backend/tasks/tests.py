
import tempfile
import json
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User, Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    Task,
    ChatSession,
    ChatMessage,
    UploadedFile,
    GeneratedQuiz,
    GeneratedMindMap,
)


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class TaskAPITests(APITestCase):

    def setUp(self):
        self.student1 = User.objects.create_user(
            username="etudiant1",
            password="test12345"
        )

        self.student2 = User.objects.create_user(
            username="etudiant2",
            password="test12345"
        )

        # Création et récupération des groupes
        self.admin_group, _ = Group.objects.get_or_create(name="Admin")
        self.reader_group, _ = Group.objects.get_or_create(name="Reader")

        # L'étudiant 1 appartient au groupe Admin
        self.student1.groups.add(self.admin_group)

        # Création d'un utilisateur Reader
        self.reader = User.objects.create_user(
            username="lecteur",
            password="test12345"
        )
        self.reader.groups.add(self.reader_group)

        # Tâches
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

        # Conversations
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
        response = self.client.get("/api/tasks/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Réviser Python")

    def test_create_task(self):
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
        response = self.client.get(
            f"/api/tasks/{self.task1.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_cannot_access_another_student_task(self):
        response = self.client.get(
            f"/api/tasks/{self.task2.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_own_task(self):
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
        response = self.client.delete(
            f"/api/tasks/{self.task1.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Task.objects.filter(id=self.task1.id).exists())

    def test_cannot_delete_another_student_task(self):
        response = self.client.delete(
            f"/api/tasks/{self.task2.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Task.objects.filter(id=self.task2.id).exists())

    # ==========================================
    # 2. TESTS DES PERMISSIONS READER
    # ==========================================

    def test_reader_can_list_tasks(self):
        self.client.force_authenticate(user=self.reader)

        response = self.client.get("/api/tasks/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reader_cannot_create_task(self):
        self.client.force_authenticate(user=self.reader)

        response = self.client.post(
            "/api/tasks/",
            {
                "title": "Tâche interdite",
                "description": "Le Reader ne peut pas créer"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_reader_cannot_update_task(self):
        self.client.force_authenticate(user=self.reader)

        response = self.client.patch(
            f"/api/tasks/{self.task1.id}/",
            {"title": "Modification interdite"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_reader_cannot_delete_task(self):
        self.client.force_authenticate(user=self.reader)

        response = self.client.delete(
            f"/api/tasks/{self.task1.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    # ==========================================
    # 3. TESTS DES CONVERSATIONS
    # ==========================================

    def test_list_only_own_conversations(self):
        response = self.client.get("/api/conversations/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Révision Python")

    def test_create_conversation(self):
        data = {"title": "Nouvelle révision"}

        response = self.client.post(
            "/api/conversations/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        session = ChatSession.objects.get(title="Nouvelle révision")
        self.assertEqual(session.user, self.student1)

    def test_cannot_access_another_student_conversation(self):
        response = self.client.get(
            f"/api/conversations/{self.session2.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_own_conversation(self):
        response = self.client.delete(
            f"/api/conversations/{self.session1.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(
            ChatSession.objects.filter(id=self.session1.id).exists()
        )

    # ==========================================
    # 4. TESTS DES MESSAGES
    # ==========================================

    def test_create_message(self):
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
        self.assertEqual(response.data[0]["content"], "Bonjour StudyMate")

    def test_cannot_access_another_student_messages(self):
        response = self.client.get(
            f"/api/conversations/{self.session2.session_id}/messages/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # ==========================================
    # 5. TESTS DES FICHIERS IMPORTES
    # ==========================================

    def create_uploaded_file(self, user, filename="cours.txt"):
        uploaded_file = UploadedFile.objects.create(
            user=user,
            original_name=filename,
            file_type="text/plain",
            file=SimpleUploadedFile(
                filename,
                b"Contenu de test pour StudyMate",
                content_type="text/plain"
            )
        )

        self.addCleanup(uploaded_file.file.delete, save=False)
        return uploaded_file

    def test_upload_file(self):
        file = SimpleUploadedFile(
            "cours_python.txt",
            b"Les bases de Python",
            content_type="text/plain"
        )

        response = self.client.post(
            "/api/files/",
            {"file": file},
            format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        uploaded_file = UploadedFile.objects.get(
            original_name="cours_python.txt"
        )

        self.addCleanup(uploaded_file.file.delete, save=False)

        self.assertEqual(uploaded_file.user, self.student1)
        self.assertEqual(uploaded_file.file_type, "text/plain")

    def test_list_only_own_uploaded_files(self):
        self.create_uploaded_file(self.student1, "mon_cours.txt")
        self.create_uploaded_file(self.student2, "autre_cours.txt")

        response = self.client.get("/api/files/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["original_name"],
            "mon_cours.txt"
        )

    def test_cannot_access_another_student_file(self):
        other_file = self.create_uploaded_file(
            self.student2,
            "fichier_prive.txt"
        )

        response = self.client.get(
            f"/api/files/{other_file.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # ==========================================
    # 6. TESTS DES QUIZ GENERES
    # ==========================================

    def test_create_quiz(self):
        data = {
            "title": "Quiz Python",
            "content": {
                "questions": [
                    {
                        "question": "Que signifie Python ?",
                        "options": ["Langage", "Base de données"],
                        "answer": "Langage"
                    }
                ]
            },
            "session": self.session1.id
        }

        response = self.client.post(
            "/api/quizzes/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        quiz = GeneratedQuiz.objects.get(title="Quiz Python")
        self.assertEqual(quiz.user, self.student1)
        self.assertEqual(quiz.session, self.session1)

    def test_cannot_use_another_student_file_for_quiz(self):
        other_file = self.create_uploaded_file(
            self.student2,
            "cours_prive.txt"
        )

        data = {
            "title": "Quiz interdit",
            "content": {"questions": []},
            "source_file": other_file.id
        }

        response = self.client.post(
            "/api/quizzes/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    # ==========================================
    # 7. TESTS DES MINDMAPS GENERES
    # ==========================================

    def test_create_mindmap(self):
        data = {
            "title": "Mindmap Python",
            "content": {
                "central_topic": "Python",
                "branches": ["Variables", "Fonctions", "Boucles"]
            },
            "session": self.session1.id
        }

        response = self.client.post(
            "/api/mindmaps/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        mindmap = GeneratedMindMap.objects.get(
            title="Mindmap Python"
        )

        self.assertEqual(mindmap.user, self.student1)
        self.assertEqual(mindmap.session, self.session1)

    def test_list_only_own_mindmaps(self):
        GeneratedMindMap.objects.create(
            user=self.student1,
            title="Ma mindmap",
            content={"topic": "Python"}
        )

        GeneratedMindMap.objects.create(
            user=self.student2,
            title="Mindmap privée",
            content={"topic": "Django"}
        )

        response = self.client.get("/api/mindmaps/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Ma mindmap")

    # ==========================================
    # 8. TESTS DU CHATBOT STUDYMATE
    # ==========================================

    @patch("tasks.views.urllib.request.urlopen")
    def test_agent_chat_creates_conversation_and_saves_messages(
        self, mock_urlopen
    ):
        mock_response = MagicMock()
        mock_response.__enter__.return_value.read.return_value = (
            json.dumps({
                "answer": "Bonjour ! Je suis StudyMate."
            }).encode("utf-8")
        )

        mock_urlopen.return_value = mock_response

        data = {
            "question": "Bonjour StudyMate"
        }

        response = self.client.post(
            "/api/agent/chat/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("session_id", response.data)
        self.assertEqual(
            response.data["answer"],
            "Bonjour ! Je suis StudyMate."
        )

        session = ChatSession.objects.get(
            session_id=response.data["session_id"]
        )

        self.assertEqual(session.user, self.student1)

        messages = ChatMessage.objects.filter(
            session=session
        ).order_by("id")

        self.assertEqual(messages.count(), 2)

        self.assertEqual(
            messages[0].role,
            ChatMessage.Role.USER
        )
        self.assertEqual(
            messages[0].content,
            "Bonjour StudyMate"
        )

        self.assertEqual(
            messages[1].role,
            ChatMessage.Role.ASSISTANT
        )
        self.assertEqual(
            messages[1].content,
            "Bonjour ! Je suis StudyMate."
        )

        mock_urlopen.assert_called_once()

    @patch("tasks.views.urllib.request.urlopen")
    def test_agent_chat_continues_own_conversation(
        self, mock_urlopen
    ):
        mock_response = MagicMock()
        mock_response.__enter__.return_value.read.return_value = (
            json.dumps({
                "answer": "La réponse de StudyMate."
            }).encode("utf-8")
        )

        mock_urlopen.return_value = mock_response

        data = {
            "question": "Explique Python",
            "session_id": str(self.session1.session_id)
        }

        response = self.client.post(
            "/api/agent/chat/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        messages = ChatMessage.objects.filter(
            session=self.session1
        ).order_by("id")

        self.assertEqual(messages.count(), 2)

        self.assertEqual(
            messages[0].content,
            "Explique Python"
        )

        self.assertEqual(
            messages[1].content,
            "La réponse de StudyMate."
        )

        mock_urlopen.assert_called_once()

    @patch("tasks.views.urllib.request.urlopen")
    def test_agent_chat_cannot_use_another_student_conversation(
        self, mock_urlopen
    ):
        data = {
            "question": "Accéder à une conversation privée",
            "session_id": str(self.session2.session_id)
        }

        response = self.client.post(
            "/api/agent/chat/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

        mock_urlopen.assert_not_called()

        self.assertEqual(
            ChatMessage.objects.filter(
                session=self.session2
            ).count(),
            0
        )
