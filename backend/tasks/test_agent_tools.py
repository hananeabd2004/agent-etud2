import base64
import os
from unittest import mock

from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.test import TestCase
from rest_framework.test import APIClient

from .models import ChatSession, GeneratedMindMap, GeneratedQuiz, Task, UploadedFile

URL = "/api/agent/internal/execute-tool/"
KEY = "test-internal-key"


@mock.patch.dict(os.environ, {"INTERNAL_API_KEY": KEY})
class ExecuteAgentToolTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        admin_group = Group.objects.create(name="Admin")
        reader_group = Group.objects.create(name="Reader")

        self.admin = User.objects.create_user("admin1", password="x")
        self.admin.groups.add(admin_group)
        self.reader = User.objects.create_user("reader1", password="x")
        self.reader.groups.add(reader_group)

        self.admin_session = ChatSession.objects.create(user=self.admin)
        self.reader_session = ChatSession.objects.create(user=self.reader)

    def call(self, session, tool, arguments=None, key=KEY):
        return self.client.post(
            URL,
            {
                "session_id": str(session.session_id),
                "tool_name": tool,
                "arguments": arguments or {},
            },
            format="json",
            HTTP_X_INTERNAL_API_KEY=key,
        )

    def test_wrong_key_refused(self):
        self.assertEqual(self.call(self.admin_session, "lister_taches", key="bad").status_code, 401)

    def test_unknown_tool_refused(self):
        self.assertEqual(self.call(self.admin_session, "drop_database").status_code, 403)

    def test_admin_add_list_delete_task(self):
        r = self.call(self.admin_session, "ajouter_tache", {"title": "Réviser", "description": "Maths"})
        self.assertEqual(r.status_code, 201)
        task_id = r.data["task"]["id"]

        r = self.call(self.admin_session, "lister_taches")
        self.assertEqual([t["title"] for t in r.data["tasks"]], ["Réviser"])

        r = self.call(self.admin_session, "supprimer_tache", {"task_id": task_id})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)

    def test_reader_can_list_but_not_write(self):
        Task.objects.create(user=self.reader, title="Lecture")
        self.assertEqual(self.call(self.reader_session, "lister_taches").status_code, 200)

        self.assertEqual(
            self.call(self.reader_session, "ajouter_tache", {"title": "x"}).status_code, 403
        )
        task = Task.objects.get(user=self.reader)
        self.assertEqual(
            self.call(self.reader_session, "supprimer_tache", {"task_id": task.id}).status_code, 403
        )
        self.assertTrue(Task.objects.filter(id=task.id).exists())

    def test_cannot_delete_other_users_task(self):
        other = Task.objects.create(user=self.reader, title="Privée")
        r = self.call(self.admin_session, "supprimer_tache", {"task_id": other.id})
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Task.objects.filter(id=other.id).exists())

    def test_empty_title_rejected(self):
        self.assertEqual(self.call(self.admin_session, "ajouter_tache", {"title": "  "}).status_code, 400)

    def test_read_file_and_save_quiz_and_mindmap(self):
        uploaded = UploadedFile(user=self.admin, original_name="cours.txt")
        uploaded.file.save("cours.txt", ContentFile(b"Le cours"), save=True)

        r = self.call(self.admin_session, "lire_fichier", {"file_id": uploaded.id})
        self.assertEqual(base64.b64decode(r.data["content_base64"]), b"Le cours")

        quiz = {"title": "Q", "questions": [{"question": "?"}]}
        r = self.call(self.admin_session, "enregistrer_quiz", {"title": "Q", "content": quiz, "file_id": uploaded.id})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(GeneratedQuiz.objects.get().source_file_id, uploaded.id)

        mm = {"title": "M", "root": {"label": "A", "children": []}}
        r = self.call(self.admin_session, "enregistrer_carte_mentale", {"title": "M", "content": mm})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(GeneratedMindMap.objects.count(), 1)

    def test_reader_cannot_read_files_or_save(self):
        for tool in ("lire_fichier", "enregistrer_quiz", "enregistrer_carte_mentale"):
            self.assertEqual(self.call(self.reader_session, tool, {"file_id": 1}).status_code, 403)

    def test_cannot_read_other_users_file(self):
        uploaded = UploadedFile(user=self.reader, original_name="secret.txt")
        uploaded.file.save("secret.txt", ContentFile(b"secret"), save=True)
        r = self.call(self.admin_session, "lire_fichier", {"file_id": uploaded.id})
        self.assertEqual(r.status_code, 404)
