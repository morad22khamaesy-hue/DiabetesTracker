# assistant/tests/test_api.py
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from assistant.models import AssistantMessage

User = get_user_model()


class AssistantApiTests(TestCase):
    def setUp(self):
        self.pat = User.objects.create_user(username="pat", password="x", role="PATIENT")

    def test_feed_empty(self):
        self.client.login(username="pat", password="x")
        r = self.client.get(reverse("assistant_feed"), HTTP_ACCEPT="application/json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"messages": []})

    def test_send_and_feed_roundtrip(self):
        self.client.login(username="pat", password="x")
        r = self.client.post(reverse("assistant_send"), data={"q": "What is a good fasting level?"})
        self.assertEqual(r.status_code, 200)
        # both user and assistant messages should exist
        self.assertGreaterEqual(AssistantMessage.objects.filter(user=self.pat).count(), 2)

        feed = self.client.get(reverse("assistant_feed"), HTTP_ACCEPT="application/json")
        self.assertEqual(feed.status_code, 200)
        data = feed.json()
        roles = [m["role"] for m in data.get("messages", [])]
        self.assertIn("user", roles)
        self.assertIn("assistant", roles)

    def test_clear(self):
        self.client.login(username="pat", password="x")
        self.client.post(reverse("assistant_send"), data={"q": "hello"})
        self.assertTrue(AssistantMessage.objects.filter(user=self.pat).exists())
        r = self.client.post(reverse("assistant_clear"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(AssistantMessage.objects.filter(user=self.pat).exists())

    def test_send_requires_text(self):
        self.client.login(username="pat", password="x")
        r = self.client.post(reverse("assistant_send"), data={})
        self.assertIn(r.status_code, (400, 422))
