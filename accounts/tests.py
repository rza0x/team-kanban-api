from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class AuthTests(APITestCase):
    def setUp(self):
        self.register_url = "/api/auth/register/"
        self.token_url = "/api/auth/token/"
        self.me_url = "/api/auth/me/"

    def test_user_can_register(self):
        data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "strongpassword123",
            "password2": "strongpassword123",
        }
        response = self.client.post(self.register_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_register_with_mismatched_passwords_fails(self):
        data = {
            "username": "user2",
            "email": "user2@example.com",
            "password": "strongpassword123",
            "password2": "wrongpassword",
        }
        response = self.client.post(self.register_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_user_can_login_and_get_tokens(self):
        user = User.objects.create_user(
            username="loginuser",
            email="login@example.com",
            password="strongpassword123",
        )

        data = {
            "username": "loginuser",
            "password": "strongpassword123",
        }
        response = self.client.post(self.token_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertIn("user", response.data)
        self.assertEqual(response.data["user"]["username"], user.username)

    def test_me_requires_authentication(self):
        response = self.client.get(self.me_url, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_profile_for_authenticated_user(self):
        user = User.objects.create_user(
            username="profileuser",
            email="profile@example.com",
            password="strongpassword123",
        )

        # Login to get access token
        token_response = self.client.post(
            self.token_url,
            {"username": "profileuser", "password": "strongpassword123"},
            format="json",
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        access = token_response.data["access"]

        # Set Authorization header and call /me/
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.get(self.me_url, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "profileuser")
        self.assertEqual(response.data["email"], "profile@example.com")
