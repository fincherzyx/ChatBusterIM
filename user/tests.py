import random
from django.test import TestCase, Client
from user.models import User
import datetime
import hashlib
import hmac
import time
import json
import base64

from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode


# Create your tests here.
class BoardTests(TestCase):
    # Initializer
    def setUp(self):
        holder = User.objects.create(name="Ashitemaru", password="123456")

    # ! Utility functions
    def generate_jwt_token(self, username: str, payload: dict, salt: str):
        # * header
        header = {"alg": "HS256", "typ": "JWT"}
        # dump to str. remove `\n` and space after `:`
        header_str = json.dumps(header, separators=(",", ":"))
        # use base64url to encode, instead of base64
        header_b64 = b64url_encode(header_str)

        # * payload
        payload_str = json.dumps(payload, separators=(",", ":"))
        payload_b64 = b64url_encode(payload_str)

        # * signature
        signature_str = header_b64 + "." + payload_b64
        signature = hmac.new(
            salt, signature_str.encode("utf-8"), digestmod=hashlib.sha256
        ).digest()
        signature_b64 = b64url_encode(signature)

        return header_b64 + "." + payload_b64 + "." + signature_b64

    def generate_header(self, username: str, payload: dict = {}, salt: str = SALT):
        if len(payload) == 0:
            payload = {
                "iat": int(time.time()),
                "exp": int(time.time()) + EXPIRE_IN_SECONDS,
                "data": {"username": username},
            }
        return {"HTTP_AUTHORIZATION": self.generate_jwt_token(username, payload, salt)}

    def post_board(self, board_state, board_name, user_name, headers):
        payload = {"board": board_state, "boardName": board_name, "userName": user_name}

        payload = {k: v for k, v in payload.items() if v is not None}
        return self.client.post(
            "/boards", data=payload, content_type="application/json", **headers
        )

    def get_board_index(self, index):
        return self.client.get(f"/boards/{index}")

    def delete_board_index(self, index, headers):
        return self.client.delete(f"/boards/{index}", **headers)

    # ! Test section
    # * Tests for login view
    def test_login_existing_user_correct_password(self):
        data = {"userName": "Ashitemaru", "password": "123456"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(res.json()["token"].count(".") == 2)

    def test_login_existing_user_wrong_password(self):
        data = {"userName": "Ashitemaru", "password": "wrongpassword"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2)

    def test_login_new_user(self):
        data = {"userName": "NewUser", "password": "123456"}
        res = self.client.post("/register", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(res.json()["token"].count(".") == 2)
        self.assertTrue(User.objects.filter(name="NewUser").exists())
