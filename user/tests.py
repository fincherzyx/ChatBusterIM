import random
from django.test import TestCase, Client, TransactionTestCase
from user.models import User
import datetime
import hashlib
import hmac
import time
import json
import base64
from asgiref.sync import sync_to_async

from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode
from channels.testing import WebsocketCommunicator
from IM_project.asgi import application
import pytest
class UserTests(TestCase):
    



# Create your tests here.

    # Initializer
    def setUp(self):
        user1 = User.objects.create(name="Ashitemaru", password="123456", avatar="default.png", email="ash@ash.com")
        user2 = User.objects.create(name="Ashitemaru2", password="123456", avatar="default.png", email="ash2@ash.com")
        user3 = User.objects.create(name="Ashitemaru3", password="123456", avatar="default.png", email="ash3@ash.com")
        user1.friends.add(user2)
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
        return {"HTTP_AUTHORIZATION": "Bearer " + self.generate_jwt_token(username, payload, salt)}
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")

        # 创建 JWT Token
        token = self. generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, "/ws/friend/")

        communicator.scope['headers'] = [
            (b'authorization', f'Bearer {token}'.encode())
        ]
        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id  # 发送到 user2
        })

        # 接收响应
        response = await communicator.receive_json_from()
        assert response['action'] == 'send_friend_request'
        assert response['result'] in ['success', 'already_sent']

        # 断开连接
        await communicator.disconnect()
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
    
    def test_login_non_existing_user(self):
        data = {"userName": "NonExistingUser", "password": "123456"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2)
    
    def test_login_illegal_method(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 405)
        self.assertEqual(res.json()["code"], -3)

    def test_login_illegal_username(self):
        data = {"user": 123, "password": "123456"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], -2)

    def test_register_new_user(self):
        data = {"userName": "NewUser", "password": "123456","email": "new@mail.com"}
        res = self.client.post("/register", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(res.json()["token"].count(".") == 2)
        self.assertTrue(User.objects.filter(name="NewUser").exists())
    
    def test_register_existing_user(self):
        data = {"userName": "Ashitemaru", "password": "123456", "email":"ash@ash.com"}
        res = self.client.post("/register", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], 1)

    def test_existing_user_info(self):
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/info", **headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)

    def test_non_existing_user_info(self):
        headers = self.generate_header("NonExistingUser")
        res = self.client.post("/info", **headers)
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"],5)

    def test_verify_non_existing_user(self):
        headers = self.generate_header("NonExistingUser")
        data = {"userName": "NewUser", "password": "123456"}
        res = self.client.post("/verify", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 5)

    def test_verify_existing_user_wrong_password(self):
        data = {"userName": "NewUser", "password": "123333"}
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/verify", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2)
    
    def test_account_user_not_exist(self):
        headers = self.generate_header("NonExistingUser")
        data = {"userName": "NewUser", "newPassword": "123333", "email": "Ash@ash.com"}
        res = self.client.post("/account", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 5)

    def test_account_user_exist(self):
        headers = self.generate_header("Ashitemaru")
        data = {"userName": "Ashitemaru", "newPassword": "123456","email": "Ash@ash.com"}
        res = self.client.post("/account", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
    
    def test_friendlist_existing_user(self):
        headers = self.generate_header("Ashitemaru2")
        res = self.client.post("/friend/list", content_type="application/json", **headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        friend_list = res.json()["friendlist"]
        self.assertEqual(friend_list[0]["username"], "Ashitemaru")
    
    def test_friendlist_non_existing_user(self):
        headers = self.generate_header("NonExistingUser")
        res = self.client.post("/friend/list", content_type="application/json", **headers)
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 5)