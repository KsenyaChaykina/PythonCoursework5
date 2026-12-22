from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthAPITestCase(APITestCase):
    def test_register_and_login(self):
        register_url = reverse("users:register")
        login_url = reverse("users:login")

        reg_resp = self.client.post(
            register_url,
            {
                "email": "newuser@example.com",
                "password": "StrongPassword123",
                "chat_id": "333333",
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", reg_resp.data)
        self.assertTrue(User.objects.filter(email="newuser@example.com").exists())

        login_resp = self.client.post(
            login_url,
            {
                "email": "newuser@example.com",
                "password": "StrongPassword123",
            },
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_resp.data)
        self.assertIn("refresh", login_resp.data)
