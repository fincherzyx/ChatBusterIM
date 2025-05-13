import asyncio
import random
from wsgiref import headers
from django.test import TestCase, Client, TransactionTestCase
from IM_project.settings import MEDIA_ROOT
from user.models import *
from chat.models import *
import datetime
import hashlib
import hmac
import time
import json
import base64
from asgiref.sync import sync_to_async
from utils.utils_constant import ANONYMOUS_USERNAME
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode, check_jwt_token
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from IM_project.asgi import application
from IM_project.safemethods import *
import pytest
import os
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import default_storage

class UserTests(TransactionTestCase):
    # Create your tests here.
    # Initializer
    @pytest.mark.django_db
    def setUp(self):
        global user1, user2, user3, user4, stranger1, friend1, friend2, friend3, tag1, chat12, chat13,msg131,group1, msg132,msg133,msg134,msg135,groupinfo1,group2
        global notice_group2,group_dismissed
        user1 = User.objects.create(name="Ashitemaru", password="123456",  email= "ash@ash.com")
        user2 = User.objects.create(name="Ashitemaru2", password="123456", email="ash2@ash.com")
        user3 = User.objects.create(name="Ashitemaru3", password="123456", email="ash3@ash.com")
        user4 = User.objects.create(name="Ashitemaru4", password="123456", email="ash4@ash.com")
        stranger1 = User.objects.create(name="stranger1",password="123456",email = "stanger@unknown.com")
        friend1 ,created = FriendManager.make_friends(user1,user2)
        friend2 ,created = FriendManager.make_friends(user1,user3)
        friend3 ,created = FriendManager.make_friends(user1,user4)
        friend4 ,created = FriendManager.make_friends(user2,user3)
        chat12 = Chat.objects.get(name=f"{user1.id} & {user2.id}", chat_type='private')
        chat13 = Chat.objects.get(name = f"{user1.id} & {user3.id}", chat_type='private')
        msg131 = ChatManager.create_message(sender=user1,chat=chat13,content= "msg131")
        time0=msg131.created_time
        msg132 = ChatManager.create_message(sender=user3,chat=chat13,content= "msg132",created_time = time0+1)
        msg133 = ChatManager.create_message(sender=user1,chat=chat13,content= "msg133",created_time= time0+2)
        msg134 = ChatManager.create_message(sender=user1,chat=chat13,content= "msg134",created_time= time0+3)
        msg135 = ChatManager.create_message(sender=user1,chat=chat13,content= "msg135",created_time= time0+4)
        tag1 = Tag.objects.create(name="tag1", owner=user1)
        group1 = ChatManager.create_group(name="group1", owner=user1, userlist=[user3,user4])
        group2 = ChatManager.create_group(name="group2", owner=user1, userlist=[user2,user3])#此组预先添加一些东西，可用来测试。
        group_dismissed = ChatManager.create_group(name="group_dismissed",owner=user1, userlist=[user2,user3])
        group_dismissed.dismissed = True
        group_dismissed.save()
        notice_group2 = ChatManager.create_message(sender=user1, chat=group2, content="notice_group2", msg_type="notice")
        profile_user2_group2 = ChatParticipant.objects.get(chat=group2, user=user2)
        profile_user2_group2.is_admin = ADMIN
        profile_user2_group2.save()
        groupinfo1 = GroupInfo.objects.get(chat=group1)
        FriendProfile.objects.get(owner=user1, friend=user2).tag.add(tag1)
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
        return {"HTTP_AUTHORIZATION": "Bearer "+self.generate_jwt_token(username, payload, salt)}#这里没有Bearer!!!
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_chat_connect(self):
        token = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/chat/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_get_chat_list_success(self):
        token = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/chat/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        response = await communicator.receive_json_from()
        assert response['action'] == 'get_chat_list'
        assert len(response['data']) == 6
        await communicator.disconnect()
        #========测试：清除未读，chat_13==========================================
        headers = self.generate_header(user1.name)
        data = {"chat_id": str(chat13.id)}
        res = await sync_to_async(self.client.post)("/chat/clear_unread", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        token = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/chat/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        response = await communicator.receive_json_from()
        assert response['action'] == 'get_chat_list'
        assert len(response['data']) == 6
        for info in response['data']:
            assert info['unreads']==0
        await communicator.disconnect()

    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_set_read_success(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user3.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await sender.connect()
        assert connected

        receiver = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await receiver.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "set_read",
            "chat_id": str(chat13.id),
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'set_read'
        # # 可选：进一步检查数据库
        message = await sync_to_async(list)(Message.objects.filter(chat=chat13, sender=user1))
        status = await sync_to_async(list)(UserMessageStatus.objects.filter(message=message[0], user=user1))
        assert status[0].read_or_not is True

        _ = await receiver.receive_json_from()
        response = await receiver.receive_json_from()
        assert response['action'] == 'read_notification'
        assert response['data']['user_id'] == user3.id
        assert response['data']['chat_id'] == str(chat13.id)
        await receiver.disconnect()

        # # 5. 检查用户消息状态
        # statuses = UserMessageStatus.objects.filter(message=message)
        # assert statuses.count() == 2  # user1 读了，user2 未读
        # sender_status = statuses.get(user=user1)
        # recipient_status = statuses.get(user=user2)
        # assert sender_status.read_or_not is True
        # assert recipient_status.read_or_not is False

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_removed_member_no_longer_receives_messages(self):
        # 1. 建立WebSocket连接
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]  # 群主
        token2 = self.generate_header(user3.name)['HTTP_AUTHORIZATION'].split(' ')[1]  # 要被踢的人
        
        # 群主的websocket连接
        owner_ws = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await owner_ws.connect()
        assert connected
        
        # 要被踢的成员的websocket连接
        member_ws = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await member_ws.connect()
        assert connected
        
        # 等待连接完成
        await asyncio.sleep(0.1)
        
        # 2. 群主将user3踢出群聊
        headers = self.generate_header(user1.name)
        data = {"chat_id": str(group1.id), "user_to_remove": user3.name}
        res = await sync_to_async(self.client.post)("/group/remove", 
            content_type="application/json",
            **headers,
            data=json.dumps(data))
        
        assert res.status_code == 200
        assert res.json()["code"] == 0
        
        # 3. 群主发送一条消息
        await owner_ws.send_json_to({
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": "你看不到这条消息"
        })
        
        # 4. 检查被踢出的成员是否还能收到消息
        try:
            _ = await member_ws.receive_json_from()  # 连接时的chat list
            response = await member_ws.receive_json_from()
            assert False, "Removed member should not receive any messages"
        except asyncio.TimeoutError:
            # 预期会超时，因为被踢出的成员不应该收到消息
            pass
        
        # 5. 确认群主能正常发送消息
        _ = await owner_ws.receive_json_from()  # 连接时的chat list
        response = await owner_ws.receive_json_from()
        assert response['action'] == 'send_message'
        assert response['status'] == 'success'
        
        # 清理连接
        await owner_ws.disconnect()
        await member_ws.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_message_success(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        receiver = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await receiver.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(chat12.id),
            "content": "Hello, this is a test message!"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'send_message'
        # # 可选：进一步检查数据库
        message = await sync_to_async(list)(Message.objects.filter(chat=chat12, sender=user1))
        message = message[0] if message else None
        assert message is not None
        assert message.content == "Hello, this is a test message!"

        _ = await receiver.receive_json_from()
        response = await receiver.receive_json_from()
        assert response['action'] == 'message_notification'
        assert response['message']['content'] == "Hello, this is a test message!"
        assert len(response['message']['unread_users'])==1
        assert len(response['message']['read_users'])==1
        await receiver.disconnect()

        # # 5. 检查用户消息状态
        # statuses = UserMessageStatus.objects.filter(message=message)
        # assert statuses.count() == 2  # user1 读了，user2 未读
        # sender_status = statuses.get(user=user1)
        # recipient_status = statuses.get(user=user2)
        # assert sender_status.read_or_not is True
        # assert recipient_status.read_or_not is False

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_notice_success(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user3.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        receiver = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await receiver.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": "Hello, this is a group notice!",
            "msg_type": "notice"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'send_message'
        # # 可选：进一步检查数据库
        message = await sync_to_async(list)(Message.objects.filter(chat=group1, sender=user1))
        message = message[0] if message else None
        assert message is not None
        assert message.content == "Hello, this is a group notice!"

        _ = await receiver.receive_json_from()
        response = await receiver.receive_json_from()
        assert response['action'] == 'message_notification'
        assert response['message']['content'] == "Hello, this is a group notice!"
        await receiver.disconnect()

        # # 5. 检查用户消息状态
        # statuses = UserMessageStatus.objects.filter(message=message)
        # assert statuses.count() == 2  # user1 读了，user2 未读
        # sender_status = statuses.get(user=user1)
        # recipient_status = statuses.get(user=user2)
        # assert sender_status.read_or_not is True
        # assert recipient_status.read_or_not is False

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_notice_in_private_chat(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(chat12.id),
            "content": "Hello, this is a group notice!",
            "msg_type": "notice"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'error'
        assert response["error"]["code"] == 3002
        # # 可选：进一步检查数据库
        message = await sync_to_async(list)(Message.objects.filter(chat=chat12, sender=user1))
        message = message[0] if message else None
        assert message is None

        # # 5. 检查用户消息状态
        # statuses = UserMessageStatus.objects.filter(message=message)
        # assert statuses.count() == 2  # user1 读了，user2 未读
        # sender_status = statuses.get(user=user1)
        # recipient_status = statuses.get(user=user2)
        # assert sender_status.read_or_not is True
        # assert recipient_status.read_or_not is False

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_message_in_dismissed_group(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(group_dismissed.id),
            "content": "Hello, this is a group notice!",
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'error'
        assert response["error"]["code"] == 3011
        # # 可选：进一步检查数据库
        message = await sync_to_async(list)(Message.objects.filter(chat=chat12, sender=user1))
        message = message[0] if message else None
        assert message is None
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_notice_not_admin(self):
        token1 = self.generate_header(user4.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": "Hello, this is a group notice!",
            "msg_type": "notice"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'error'
        assert response["error"]["code"] == 3006
        # # 可选：进一步检查数据库
        message = await sync_to_async(list)(Message.objects.filter(chat=group1, sender=user1))
        message = message[0] if message else None
        assert message is None

        # # 5. 检查用户消息状态
        # statuses = UserMessageStatus.objects.filter(message=message)
        # assert statuses.count() == 2  # user1 读了，user2 未读
        # sender_status = statuses.get(user=user1)
        # recipient_status = statuses.get(user=user2)
        # assert sender_status.read_or_not is True
        # assert recipient_status.read_or_not is False

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_message_user_not_in_chat(self):
        token1 = self.generate_header(user3.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(chat12.id),
            "content": "Hello, this is a test message!"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'error'
        assert response["error"]["code"] == 3001
        # # 可选：进一步检查数据库

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_message_reply_success(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        message =  await sync_to_async(ChatManager.create_message)(sender=user2, chat=chat12, content="Hello, this is a test message!")
        reply_to = message.id
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        receiver = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await receiver.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(chat12.id),
            "content": "Hello, this is a reply!",
            "reply_to": str(reply_to)
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'send_message'
        # # 可选：进一步检查数据库
        # message2 = await sync_to_async(list)(Message.objects.filter(chat=chat12, sender=user1))
        # message2 = message2[0] if message2 else None
        message2 = await sync_to_async(
    lambda: Message.objects.select_related("reply_to").filter(chat=chat12, sender=user1).first()
)()
        assert message2 is not None
        assert message2.content == "Hello, this is a reply!"
        assert message2.reply_to.id == reply_to
        message = await sync_to_async(Message.objects.get)(id=reply_to)
        assert message.been_replied == 1
        _ = await receiver.receive_json_from()
        response = await receiver.receive_json_from()
        assert response['action'] == 'message_notification'
        assert response['message']['content'] == "Hello, this is a reply!"
        await receiver.disconnect()

        # # 5. 检查用户消息状态
        # statuses = UserMessageStatus.objects.filter(message=message)
        # assert statuses.count() == 2  # user1 读了，user2 未读
        # sender_status = statuses.get(user=user1)
        # recipient_status = statuses.get(user=user2)
        # assert sender_status.read_or_not is True
        # assert recipient_status.read_or_not is False

        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_message_reply_message_not_in_chat(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        message =  await sync_to_async(ChatManager.create_message)(sender=user1, chat=chat13, content="Hello, this is a test message!")
        reply_to = message.id
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        receiver = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await receiver.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(chat12.id),
            "content": "Hello, this is a reply!",
            "reply_to": str(reply_to)
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'error'
        assert response["error"]["code"] == 3010

        await sender.disconnect()

    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_invitation_and_approval_success(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        invitee = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await invitee.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": user2.name,
            "msg_type": "invitation"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'send_message'
        assert response["status"]== 'success'
        response = await sender.receive_json_from()
        assert response['action'] == 'message_notification'
        id = response['message']['id']

        payload = {
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": user2.name,
            "msg_type": "approval",
            "reply_to": id,
        }
        await sender.send_json_to(payload)
        response = await sender.receive_json_from()
        assert response['action'] == 'send_message'
        assert response["status"]== 'success'
        response = await sender.receive_json_from()
        assert response['action'] == 'message_notification'

        _ = await invitee.receive_json_from()
        response = await invitee.receive_json_from()
        assert response['action'] == 'join_chat_group'
        await sender.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_async_user_new_to_chat(self):
        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 先让用户2连接websocket
        receiver = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await receiver.connect()
        assert connected
        await asyncio.sleep(0.1)
        # 用户1创建群聊,这会触发user_new_to_chat
        headers = self.generate_header(user1.name)
        data = {"name":"test_async_chat", "userlist":[user2.name]}
        res = await sync_to_async(self.client.post)("/group/create", 
            content_type="application/json", 
            **headers, 
            data=json.dumps(data))

        assert res.status_code == 200
        
        # 验证user2是否收到websocket消息
        _ = await receiver.receive_json_from()  # 连接时的chat list 
        response = await receiver.receive_json_from()
        assert response['action'] == 'join_chat_group'

        # 检查数据库
        chat = await sync_to_async(Chat.objects.get)(name="test_async_chat")
        profile = await sync_to_async(ChatParticipant.objects.get)(chat=chat, user=user2)
        assert profile is not None

        await receiver.disconnect()

    @pytest.mark.asyncio
    @pytest.mark.django_db(transaction=True)
    async def test_send_invitation_and_approval_not_admin(self):
        token1 = self.generate_header(user3.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 2. 构造带认证信息的 scope（简单用 user）
        sender = WebsocketCommunicator(application, f"/ws/chat/?token={token1}")
        connected, _ = await sender.connect()
        assert connected

        invitee = WebsocketCommunicator(application, f"/ws/chat/?token={token2}")
        connected, _ = await invitee.connect()
        assert connected

        # 3. 发送消息请求
        payload = {
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": user2.name,
            "msg_type": "invitation"
        }
        await sender.send_json_to(payload)

        # 4. 接收 response（成功响应）
        _ = await sender.receive_json_from()
        response = await sender.receive_json_from()
        assert response['action'] == 'send_message'
        assert response["status"]== 'success'
        response = await sender.receive_json_from()
        assert response['action'] == 'message_notification'
        id = response['message']['id']

        payload = {
            "action": "send_message",
            "chat_id": str(group1.id),
            "content": user2.name,
            "msg_type": "approval",
            "reply_to": id,
        }
        await sender.send_json_to(payload)
        response = await sender.receive_json_from()
        assert response['action'] == 'error'
        assert response["error"]["code"]==3006
        await sender.disconnect()

    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_illegal_auth(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")

        # 创建 JWT Token
        token = self. generate_header("idiot")['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/friend/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id  # 发送到 user2
        })
        _ = await communicator.receive_json_from()
        # 接收响应
        response = await communicator.receive_json_from()
        assert response['action'] == 'error'
        assert response['error']['code']==4001

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_user_not_exists(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(UserManager.get_anonymous_user)()

        # 创建 JWT Token
        token = self. generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/friend/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id # 发送到 user2
        })

        # 接收响应
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['action'] == 'error'
        assert response['error']['code']==1003

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_no_action_found(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")

        # 创建 JWT Token
        token = self. generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/friend/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "no_friend_request",
            "receiver_id": user2.id  # 发送到 user2
        })

        # 接收响应
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['action'] == 'error'
        assert response['error']['code']==4004

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_to_friend(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")
        await sync_to_async(Friend_request.objects.create)(sender=user1, receiver=user2,status= 'accepted')
        await sync_to_async(FriendManager.make_friends)(user1,user2)
        # 创建 JWT Token
        token = self. generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/friend/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id  # 发送到 user2
        })

        # 接收响应
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['action'] == 'error'
        assert response['error']['code'] ==2002

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_but_just_need_to_approve(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")
        await sync_to_async(Friend_request.objects.create)(sender=user1, receiver=user2,status= 'ongoing')
        # 创建 JWT Token
        token = self. generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/friend/?token={token}")

        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user1.id  # 发送到 user2
        })

        # 接收响应
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['action'] == 'error'
        assert response['error']['code'] ==2005

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_to_oneself(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        # 创建 JWT Token
        token = self. generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 使用 WebSocket 连接
        communicator = WebsocketCommunicator(application, f"/ws/friend/?token={token}")
        connected, _ = await communicator.connect()
        assert connected

        # 发送好友请求
        await communicator.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user1.id  
        })

        # 接收响应
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['action'] == 'error'
        assert response['error']['code'] ==2001
        assert await sync_to_async(Friend_request.objects.filter(sender=user1, receiver=user1).exists)() is False

        # 断开连接
        await communicator.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_resent_after_rejection(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")
        await sync_to_async(Friend_request.objects.create)(sender=user1, receiver=user2,status= 'rejected')
        # 创建 JWT Token

        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 发送者 (user1) WebSocket 连接
        sender_ws = WebsocketCommunicator(application, f"/ws/friend/?token={token1}")
        connected, _ = await sender_ws.connect()
        assert connected

        # 接收者 (user2) WebSocket 连接
        receiver_ws = WebsocketCommunicator(application, f"/ws/friend/?token={token2}")
        connected, _ = await receiver_ws.connect()
        assert connected

        # 发送者 (user1) 发送好友请求
        await sender_ws.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id
        })

        # 发送者 (user1) 接收发送成功响应
        _ = await sender_ws.receive_json_from()
        response = await sender_ws.receive_json_from()
        assert response['action'] == 'send_friend_request'
        assert response['status'] == 'success'

        # **接收者 (user2) 应该收到好友请求通知**
        _ = await receiver_ws.receive_json_from()
        notification = await receiver_ws.receive_json_from()
        assert notification['action'] == 'friend_request'
        assert notification['data']["user"] == user1.name
        assert "You have a new friend request" in notification["data"]['message']

        # 断开 WebSocket 连接
        await sender_ws.disconnect()
        await receiver_ws.disconnect()
    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")

        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 发送者 (user1) WebSocket 连接
        sender_ws = WebsocketCommunicator(application, f"/ws/friend/?token={token1}")
        connected, _ = await sender_ws.connect()
        assert connected

        # 接收者 (user2) WebSocket 连接，使用 query string 传递 token
        receiver_ws = WebsocketCommunicator(application, f"/ws/friend/?token={token2}")
        connected, _ = await receiver_ws.connect()
        assert connected

        # 发送者 (user1) 发送好友请求
        await sender_ws.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id
        })

        # 发送者 (user1) 接收发送成功响应
        _ = await sender_ws.receive_json_from()
        response = await sender_ws.receive_json_from()
        assert response['action'] == 'send_friend_request'
        assert response['status'] == 'success'

        # **接收者 (user2) 应该收到好友请求通知**
        _ = await receiver_ws.receive_json_from()
        notification = await receiver_ws.receive_json_from()
        assert notification['action'] == 'friend_request'
        assert notification['data']["user"] == user1.name
        assert "You have a new friend request" in notification["data"]['message']

        # 断开 WebSocket 连接
        await sender_ws.disconnect()
        await receiver_ws.disconnect()

    @pytest.mark.asyncio
    @pytest.mark.django_db
    async def test_send_friend_request_2(self):
        user1 = await sync_to_async(User.objects.create)(name="testuser", password="password123", email="e@mail.com")
        user2 = await sync_to_async(User.objects.create)(name="testuser2", password="password123", email="e@mail2.com")

        token1 = self.generate_header(user1.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self.generate_header(user2.name)['HTTP_AUTHORIZATION'].split(' ')[1]

        # 发送者 (user1) WebSocket 连接
        sender_ws = WebsocketCommunicator(application,f"/ws/friend/?token={token1}")
        connected, _ = await sender_ws.connect()
        assert connected

        # 发送者 (user1) 发送好友请求
        await sender_ws.send_json_to({
            "action": "send_friend_request",
            "receiver_id": user2.id
        })

        # 发送者 (user1) 接收发送成功响应
        _ = await sender_ws.receive_json_from()
        response = await sender_ws.receive_json_from()
        assert response['action'] == 'send_friend_request'
        assert response['status'] == 'success'
        await sender_ws.disconnect()

        # 接收者 (user2) WebSocket 连接
        receiver_ws = WebsocketCommunicator(application, f"/ws/friend/?token={token2}")
        connected, _ = await receiver_ws.connect()
        assert connected

        # **接收者 (user2) 应该收到好友请求通知**
        notification = await receiver_ws.receive_json_from()
        assert notification['status'] == 'success'
        assert len(notification['data']['receive'])==1
        # ===================测试：发送接受后，对方断线重连============================
        await receiver_ws.send_json_to({
            'action': 'accept_friend_request',
            'sender_id': user1.id
        })
        # 断开 WebSocket 连接
        response = await receiver_ws.receive_json_from()
        assert response['status']== 'success'
        assert response['action']=="accept_friend_request"
        await receiver_ws.disconnect()
        sender_ws = WebsocketCommunicator(application,f"/ws/friend/?token={token1}")
        connected, _ = await sender_ws.connect()
        assert connected
        notification = await sender_ws.receive_json_from()
        assert notification['status'] == 'success'
        assert len(notification['data']['send'])==0
        assert len(notification['data']['send_closed'])==1
        await sender_ws.disconnect()

    @pytest.mark.django_db
    @pytest.mark.asyncio
    async def test_accept_friend_request_success(self):
        sender = await sync_to_async(User.objects.create)(name='sender', password='password')
        receiver = await sync_to_async(User.objects.create)(name='receiver', password='password')
        friend_request = await sync_to_async(Friend_request.objects.create)(sender=sender, receiver=receiver)

        token1 = self. generate_header(receiver.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self. generate_header(sender.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 建立 WebSocket 连接，附带 token
        communicator_receiver = WebsocketCommunicator(application, f'/ws/friend/?token={token1}')
        connected_receiver, _ = await communicator_receiver.connect()
        assert connected_receiver
        communicator_sender = WebsocketCommunicator(application, f'/ws/friend/?token={token2}')
        connected_sender, _ = await communicator_sender.connect()
        assert connected_sender
        chat_sender = WebsocketCommunicator(application, f'/ws/chat/?token={token2}')
        chat_connected, _ = await chat_sender.connect()
        assert chat_connected

        await communicator_receiver.send_json_to({
            'action': 'accept_friend_request',
            'sender_id': sender.id
        })
        _ = await communicator_receiver.receive_json_from()
        response = await communicator_receiver.receive_json_from()
        assert response['status']== 'success'
        _ = await communicator_sender.receive_json_from()
        notification = await communicator_sender.receive_json_from()
        assert notification['action'] == 'friend_accept'
        assert notification['data']["user"] == receiver.name
        assert "Your request has been accepted" in notification['data']["message"]

        _ = await chat_sender.receive_json_from()
        notification = await chat_sender.receive_json_from()
        assert notification['action'] == 'join_chat_group'   

        # 验证状态已修改
        updated_req = await sync_to_async(Friend_request.objects.get)(id=friend_request.id)
        assert updated_req.status == 'accepted'

        # 验证好友关系已建立
        assert await sync_to_async(FriendManager.are_friends)(sender, receiver)
        _, created = await sync_to_async(Chat.objects.get_or_create)(name=f"{sender.id} & {receiver.id}", chat_type='private')
        assert created == False
        await communicator_receiver.disconnect()
        await communicator_sender.disconnect()

    @pytest.mark.django_db
    @pytest.mark.asyncio
    async def test_accept_friend_request_already_accepted(self):#!ISSUE: Friend_request may not be unique!
        sender = await sync_to_async(User.objects.create)(name='sender', password='password')
        receiver = await sync_to_async(User.objects.create)(name='receiver', password='password')
        friend_request = await sync_to_async(Friend_request.objects.create)(sender=sender, receiver=receiver,status='accepted')

        token = self. generate_header(receiver.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 建立 WebSocket 连接，附带 token
        communicator = WebsocketCommunicator(application, f'/ws/friend/?token={token}')

        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            'action': 'accept_friend_request',
            'sender_id': sender.id
        })
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['status']== 'error'
        # 验证状态已修改
        assert response['error']['code']== 2005

        await communicator.disconnect()
    @pytest.mark.django_db
    @pytest.mark.asyncio
    async def test_accept_friend_request_not_exist(self):
        sender = await sync_to_async(User.objects.create)(name='sender', password='password')
        receiver = await sync_to_async(User.objects.create)(name='receiver', password='password')
        friend_request = await sync_to_async(Friend_request.objects.create)(sender=sender, receiver=receiver)

        token = self. generate_header(sender.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 建立 WebSocket 连接，附带 token
        communicator = WebsocketCommunicator(application, f'/ws/friend/?token={token}')

        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            'action': 'accept_friend_request',
            'sender_id': sender.id
        })
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['status']== 'error'
        # 验证状态已修改
        assert response['error']['code']== 2004

        await communicator.disconnect()
    @pytest.mark.django_db
    @pytest.mark.asyncio
    async def test_reject_friend_request_success(self):
        sender = await sync_to_async(User.objects.create)(name='sender', password='password')
        receiver = await sync_to_async(User.objects.create)(name='receiver', password='password')
        friend_request = await sync_to_async(Friend_request.objects.create)(sender=sender, receiver=receiver)

        token1 = self. generate_header(receiver.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        token2 = self. generate_header(sender.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 建立 WebSocket 连接，附带 token
        communicator_receiver = WebsocketCommunicator(application, f'/ws/friend/?token={token1}')
        connected_receiver, _ = await communicator_receiver.connect()
        assert connected_receiver
        communicator_sender = WebsocketCommunicator(application, f'/ws/friend/?token={token2}')
        connected_sender, _ = await communicator_sender.connect()
        assert connected_sender

        await communicator_receiver.send_json_to({
            'action': 'reject_friend_request',
            'sender_id': sender.id
        })
        _ = await communicator_receiver.receive_json_from()
        response = await communicator_receiver.receive_json_from()
        assert response['status']== 'success'

        _ = await communicator_sender.receive_json_from()
        notification = await communicator_sender.receive_json_from()
        assert notification['action'] == 'friend_reject'
        assert notification['data']["user"] == receiver.name
        assert "Your request has been rejected" in notification['data']["message"]

        # 验证状态已修改
        updated_req = await sync_to_async(Friend_request.objects.get)(id=friend_request.id)
        assert updated_req.status == 'rejected'

        await communicator_receiver.disconnect()
        await communicator_sender.disconnect()
    @pytest.mark.django_db
    @pytest.mark.asyncio
    async def test_reject_friend_request_already_accepted(self):#!ISSUE: Friend_request may not be unique!
        sender = await sync_to_async(User.objects.create)(name='sender', password='password')
        receiver = await sync_to_async(User.objects.create)(name='receiver', password='password')
        friend_request = await sync_to_async(Friend_request.objects.create)(sender=sender, receiver=receiver,status='accepted')

        token = self. generate_header(receiver.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 建立 WebSocket 连接，附带 token
        communicator = WebsocketCommunicator(application, f'/ws/friend/?token={token}')

        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            'action': 'reject_friend_request',
            'sender_id': sender.id
        })
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['status']== 'error'
        # 验证状态已修改
        assert response['error']['code']== 2005

        await communicator.disconnect()
    @pytest.mark.django_db
    @pytest.mark.asyncio
    async def test_reject_friend_request_not_exist(self):
        sender = await sync_to_async(User.objects.create)(name='sender', password='password')
        receiver = await sync_to_async(User.objects.create)(name='receiver', password='password')
        friend_request = await sync_to_async(Friend_request.objects.create)(sender=sender, receiver=receiver)

        token = self. generate_header(sender.name)['HTTP_AUTHORIZATION'].split(' ')[1]
        # 建立 WebSocket 连接，附带 token
        communicator = WebsocketCommunicator(application, f'/ws/friend/?token={token}')
        connected, _ = await communicator.connect()
        assert connected

        await communicator.send_json_to({
            'action': 'reject_friend_request',
            'sender_id': sender.id
        })
        _ = await communicator.receive_json_from()
        response = await communicator.receive_json_from()
        assert response['status']== 'error'
        # 验证状态已修改
        assert response['error']['code']== 2004

        await communicator.disconnect()
    # ! HTTP Test section

    # * Tests for login view
    def test_login_existing_user_correct_password(self):
        data = {"username": "Ashitemaru", "password": "123456"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(res.json()["token"].count(".") == 2)

    def test_login_existing_user_wrong_password(self):
        data = {"username": "Ashitemaru", "password": "wrongpassword"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2)

    def test_login_non_existing_user(self):
        data = {"username": "NonExistingUser", "password": "123456"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1001)

    def test_login_illegal_method(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 405)
        self.assertEqual(res.json()["code"], -3)

    def test_login_illegal_username(self):
        data = {"user": 123, "password": "123456"}
        res = self.client.post("/login", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], -2)

    # * Tests for register view
    def test_register_new_user(self):
        data = {"username": "NewUser", "password": "123456","email": "new@mail.com"}
        res = self.client.post("/register", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(res.json()["token"].count(".") == 2)
        self.assertTrue(UserManager.filter(name="NewUser").exists())

    def test_register_existing_user(self):
        data = {"username": "Ashitemaru", "password": "123456", "email":"ash@ash.com"}
        res = self.client.post("/register", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], 1)

    def test_register_anonymous_user(self):
        data = {"username": ANONYMOUS_USERNAME, "password": "123456", "email":"ash@ash.com"}
        res = self.client.post("/register", data=data, content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], 1002)

    # * Tests for info view
    def test_info_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"username": "Ashitemaru"}
        res = self.client.post("/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.json()["User"]["avatar"], "/media/avatar/default.png")

    def test_non_existing_user_info(self):
        headers = self.generate_header("Ashitemaru")
        data = {"username": ANONYMOUS_USERNAME}
        res = self.client.post("/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1001)

    def test_info_authfailed(self):
        headers = self.generate_header("nonexistinguser")
        data = {"username": "Ashitemaru"}
        res = self.client.post("/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1005)

    # * Tests for search view
    def test_search_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"username": "Ashitemaru"}
        res = self.client.post("/search", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()['User']), 3)

    # * Tests for verify view
    def test_verify_non_existing_user(self):
        headers = self.generate_header("NonExistingUser")
        data = {"username": "NewUser", "password": "123456"}
        res = self.client.post("/verify", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1005)

    def test_verify_existing_user_wrong_password(self):
        data = {"username": "NewUser", "password": "123333"}
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/verify", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2)

    # * Tests for account view
    def test_account_user_not_exist(self):
        headers = self.generate_header("NonExistingUser")
        data = {"username": "NewUser", "newpassword": "123333", "email": "Ash@ash.com"}
        res = self.client.post("/account", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1005)

    def test_account_user_exist(self):
        headers = self.generate_header("Ashitemaru")
        data = {"username": "Ashitemaru", "newpassword": "123456","email": "Ash@ash.com"}
        res = self.client.post("/account", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)

    # * Tests for friendlist view
    def test_friendlist_existing_user(self):
        headers = self.generate_header("Ashitemaru2")
        res = self.client.post("/friend/list", content_type="application/json", **headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        friend_list = res.json()["friendlist"]
        self.assertEqual(friend_list[0]["username"], "Ashitemaru3")

    def test_friendlist_non_existing_user(self):
        headers = self.generate_header("NonExistingUser")
        res = self.client.post("/friend/list", content_type="application/json", **headers)
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1005)
    def test_get_friend_chat(self):
        headers = self.generate_header("Ashitemaru")
        data= {"friend_name": "Ashitemaru2"}
        res = self.client.post("/friend/chat", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        chat_id = res.json()["chat_id"]
        self.assertEqual(chat_id, str(chat12.id))
    # * Tests for tag view
    def test_init_tag_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"dupicants", "users": ["Ashitemaru2","Ashitemaru3"],"action":"create"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(Tag.objects.filter(name="dupicants").exists())
        self.assertTrue(FriendProfile.objects.get(owner=user1, friend=user2).tag.filter(name="dupicants").exists())
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"dupicants", "users": ["duplicants","Ashitemaru3"],"action":"rename"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"dupicants", "users": ["tag1","Ashitemaru3"],"action":"rename"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2008)

    def test_init_tag_already_exists(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"tag1", "users": ["Ashitemaru2","Ashitemaru3"],"action":"create"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 2008)
        self.assertEqual(res.status_code, 401)
    def test_init_tag_user_not_friends(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"stranger", "users": ["stranger1","Ashitemaru3"],"action":"create"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 2006)
        self.assertEqual(res.status_code, 401)
    def test_init_tag_user_not_exists(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"stranger", "users": ["nobody","Ashitemaru3"],"action":"create"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 1001)
        self.assertEqual(res.status_code, 401)
    def test_update_tag_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"tag1", "users": ["Ashitemaru2","Ashitemaru3"],"action":"update"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(Tag.objects.filter(name="tag1").exists())
        self.assertTrue(FriendProfile.objects.get(owner=user1, friend=user3).tag.filter(name="tag1").exists())
    def test_remove_tag_user_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"tag1", "users": ["Ashitemaru2","Ashitemaru3"],"action":"remove"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(Tag.objects.filter(name="tag1").exists())
        self.assertFalse(FriendProfile.objects.get(owner=user1, friend=user3).tag.filter(name="tag1").exists())
        self.assertFalse(FriendProfile.objects.get(owner=user1, friend=user2).tag.filter(name="tag1").exists())
    
    def test_rename_tag_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"tag1", "users": ["new_tag","Ashitemaru3"],"action":"rename"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(Tag.objects.filter(name="new_tag").exists())
        self.assertFalse(Tag.objects.filter(name="tag1").exists())

    def test_delete_tag_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"tag":"tag1", "users": [],"action":"delete"}
        res = self.client.post("/tag/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertFalse(Tag.objects.filter(name="tag1").exists())
    
    def test_get_tag_success(self):
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/tag/get", content_type="application/json", **headers)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["data"]["tag1"][0]["username"], "Ashitemaru2")
    def test_get_tag_list_success(self):
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/tag/list", content_type="application/json", **headers)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["data"][0], "tag1")

    # * Tests for multimedia
    def test_image(self):
        file_path = os.path.join(settings.AVATAR_ROOT, "default.png")
        self.assertEqual(os.path.exists(file_path), True)

    def test_register_new_user_with_avatar(self):
        avatar = SimpleUploadedFile(
            "avatar.png", b"fake-image-data", content_type="image/png"
        )
        data = {"username": "NewUserWithAvatar", "password": "123456", "email": "new@mail.com"}
        response = self.client.post(
            "/register",
            data={**data, "avatar": avatar},
            format="multipart", 
        )
        self.assertEqual(response.status_code, 200)
        user = UserManager.get(name = "NewUserWithAvatar")
        default_storage.delete(MEDIA_ROOT + user.avatar.url[6:])

    def test_register_new_user_with_avatar_too_large(self):
        avatar = SimpleUploadedFile(
            "avatar.png", b"fake-image-data"*10000, content_type="image/png"
        )
        data = {
            "username": "NewUserWithAvatar",
            "password": "123456",
            "email": "new@mail.com",
        }
        response = self.client.post(
            "/register",
            data={**data, "avatar": avatar},
            format="multipart", 
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["code"], 5004)

    def test_account_user_not_exist_with_avatar(self):
        avatar = SimpleUploadedFile(
            "avatar.png", b"fake-image-data", content_type="image/png"
        )
        headers = self.generate_header("NonExistingUser")
        data = {"username": "NewUser", "newpassword": "123333", "email": "Ash@ash.com"}
        res = self.client.post(
            "/account",
            **headers,
            data={**data, "avatar": avatar},
            format="multipart",
        )
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 1005)

    def test_account_user_exist_with_avatar(self):
        avatar = SimpleUploadedFile(
            "avatar.png", b"fake-image-data", content_type="image/png"
        )
        headers = self.generate_header("Ashitemaru")
        data = {
            "username": "Ashitemaru",
            "newpassword": "123456",
            "email": "new@mail.com",
        }
        res = self.client.post(
            "/account",
            **headers,
            data={**data, "avatar": avatar},
            format="multipart",
        )
        self.assertEqual(res.status_code, 200)
        user = UserManager.get(name = "Ashitemaru")
        default_storage.delete(MEDIA_ROOT + user.avatar.url[6:])

    def test_account_user_exist_with_avatar_too_large(self):
        avatar = SimpleUploadedFile(
            "avatar.png", b"fake-image-data" * 10000, content_type="image/png"
        )
        headers = self.generate_header("Ashitemaru")
        data = {
            "username": "Ashitemaru",
            "newpassword": "123456",
            "email": "new@mail.com",
        }
        res = self.client.post(
            "/account",
            **headers,
            data={**data, "avatar": avatar},
            format="multipart",
        )
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 5004)

    # * Tests for message delete
    def test_delete_message_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"message_id": str(msg131.id)}
        res = self.client.post("/msg/delete", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        profile1 = UserMessageStatus.objects.get(user=user1, message=msg131)
        profile2 = UserMessageStatus.objects.get(user=user3, message=msg131)
        self.assertEqual(profile1.visible_or_not, True)
        self.assertEqual(profile2.visible_or_not, False)

    def test_delete_message_not_available(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"message_id": str(msg131.id)}
        res = self.client.post("/msg/delete", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3010)

    def test_delete_message_not_exists(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"message_id": str(msg131.id)+"pseudo"}
        res = self.client.post("/msg/delete", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3003)

    # * Tests for message select
    def test_select_message_success(self):
        headers = self.generate_header("Ashitemaru3")
        data ={"chat_id": str(chat13.id),"time_start":msg131.created_time-1, 
                "time_end":msg131.created_time+1}
        res = self.client.post("/msg/select", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()["data"]), 2)
        self.assertEqual(res.json()["data"][0]["content"], "msg131")
    
    def test_select_message_success(self):
        headers = self.generate_header("Ashitemaru3")
        data ={"chat_id": str(chat13.id),"msg_id":str(msg131.id)}
        res = self.client.post("/msg/select", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()["data"]), 1)
        self.assertEqual(res.json()["data"][0]["content"], "msg131")

    def test_select_message_by_sender(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"time_start":msg131.created_time-1, 
                "time_end":msg131.created_time+1,"sender": "Ashitemaru3"}
        res = self.client.post("/msg/select", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()["data"]), 1)
        self.assertEqual(res.json()["data"][0]["content"], "msg132")

    def test_select_message_user_not_in_chat(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(chat13.id),"time_start":msg131.created_time-1, 
                "time_end":msg131.created_time+1}
        res = self.client.post("/msg/select", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    # * Tests for chat set
    def test_set_chat_mute_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"mute":True}
        res = self.client.post("/chat/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        chatstatus = ChatParticipant.objects.get(user = user3, chat = chat13)
        self.assertEqual(chatstatus.mute, True)

    def test_set_chat_mute_user_not_in_chat(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(chat13.id),"mute":True}
        res = self.client.post("/chat/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    def test_set_chat_pinned_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"pinned":True}
        res = self.client.post("/chat/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        chatstatus = ChatParticipant.objects.get(user = user3, chat = chat13)
        self.assertEqual(chatstatus.pinned, True)

    def test_set_chat_pinned_user_not_in_chat(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"pinned":True}
        res = self.client.post("/chat/set", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        chatstatus = ChatParticipant.objects.get(user = user3, chat = chat13)
        self.assertEqual(chatstatus.pinned, True)

    # * Tests for group create
    def test_create_chat_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"name":"test_chat", "userlist":["Ashitemaru2","Ashitemaru3"]}
        res = self.client.post("/group/create", content_type="application/json", **headers, data=json.dumps(data))
        # self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        chat = Chat.objects.get(name="test_chat")
        self.assertEqual(chat.chat_type, "group")
        self.assertEqual(chat.group_info.owner.name, "Ashitemaru")

    def test_create_chat_not_friends(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"username":"Ashitemaru2","name":"test_chat", "userlist":["Ashitemaru4","Ashitemaru3"]}
        res = self.client.post("/group/create", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2006)

    def test_create_chat_include_oneself_in_userlist(self):
        headers = self.generate_header("Ashitemaru")
        data = {"username":"Ashitemaru","name":"test_chat", "userlist":["Ashitemaru","Ashitemaru3"]}
        res = self.client.post("/group/create", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2006)

    # * Tests for group info
    def test_get_group_info(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group2.id)}
        res = self.client.post("/group/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.json()["name"], "group2")
        self.assertEqual(res.json()["owner"]["username"], "Ashitemaru")
        self.assertEqual(res.json()["notices"][0]["content"],"notice_group2")
        self.assertEqual(len(res.json()["participants"]),3)
        self.assertEqual(res.json()["participants"][0]['is_admin'],2)

    def test_get_group_info_dismissed(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group_dismissed.id)}
        res = self.client.post("/group/info", content_type="application/json", **headers, data=json.dumps(data))
        # self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.json()["name"], "group_dismissed")
        self.assertEqual(res.json()["owner"]["username"], "Ashitemaru")
        self.assertEqual(len(res.json()["participants"]),3)
        self.assertEqual(res.json()["dismissed"],True)

    def test_get_group_info_not_in_chat(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(group1.id)}
        res = self.client.post("/group/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    def test_get_group_info_not_a_group(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(chat13.id)}
        res = self.client.post("/group/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3002)

    # * Tests for chat info
    def test_get_chat_info(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(chat13.id)}
        res = self.client.post("/chat/info", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.json()["name"], chat13.name)

    # * Tests for chat load
    def test_chat_load_upwards_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"time": str(msg134.created_time),"direction":"upwards"}
        res = self.client.post("/chat/load", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()["data"]), 3)
        self.assertEqual(res.json()["data"][0]["content"], "msg131")

    def test_chat_load_upwards_not_in_chat(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(chat13.id),"time": str(msg134.created_time),"direction":"upwards"}
        res = self.client.post("/chat/load", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    def test_chat_load_downwards_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"time": str(msg132.created_time),"direction":"downwards"}
        res = self.client.post("/chat/load", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()["data"]), 3)
        self.assertEqual(res.json()["data"][0]["content"], "msg133")

    def test_chat_load_both_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(chat13.id),"time": str(msg132.created_time),"direction":"both"}
        res = self.client.post("/chat/load", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(len(res.json()["data"]), 5)
        self.assertEqual(res.json()["data"][0]["content"], "msg131")

    # * Tests for group handover
    def test_group_owner_handover(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"new_ownername":"Ashitemaru3"}
        res = self.client.post("/group/handover", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.status_code, 200)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        self.assertEqual(group1.group_info.owner.name, "Ashitemaru3")
        # 下面是反向交接
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(group1.id),"new_ownername":"Ashitemaru"}
        res = self.client.post("/group/handover", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 0)
        self.assertEqual(res.status_code, 200)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        self.assertEqual(group1.group_info.owner.name, "Ashitemaru")

    def test_group_owner_handover_not_owner(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(group1.id),"new_ownername":"Ashitemaru3"}
        res = self.client.post("/group/handover", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 3006)
        self.assertEqual(res.status_code, 401)

    def test_group_owner_handover_but_already_dismissed(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group_dismissed.id),"new_ownername":"Ashitemaru3"}
        res = self.client.post("/group/handover", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 3011)
        self.assertEqual(res.status_code, 401)

    def test_group_owner_handover_not_in_chat(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"new_ownername":"Ashitemaru2"}
        res = self.client.post("/group/handover", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.json()["code"], 3001)
        self.assertEqual(res.status_code, 401)

    # * Tests for group quit
    def test_group_quit_success(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(group1.id)}
        res = self.client.post("/group/quit", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        self.assertEqual(len(ChatParticipant.objects.filter(chat=group1)),2)

    def test_group_quit_already_dismissed(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(group_dismissed.id)}
        res = self.client.post("/group/quit", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3011)

    def test_group_quit_as_owner(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id)}
        res = self.client.post("/group/quit", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3007)

    def test_group_quit_not_in_group(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(group1.id)}
        res = self.client.post("/group/quit", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    # * Tests for friend delete
    def test_friend_delete_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"username":"Ashitemaru2"}
        res = self.client.post("/friend/delete", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertFalse(FriendManager.are_friends(user1, user2))
        chat = ChatManager.get(name=f"{user1.id} & {user2.id}", chat_type='private')
        self.assertEqual(chat.dismissed, True)
        # 测试：应该不再能发送消息
        try:
            ChatManager.create_message(user1, chat, "test")
        except BaseCustomError as e:
            self.assertEqual(e.code, 3011)
        # 测试：应该依然能进行其他操作
        ChatManager.user_in_chat(user1, chat)
        # 测试：应该能重新添加好友
        FriendManager.make_friends(user1, user2)
        self.assertTrue(FriendManager.are_friends(user1, user2))
        # 测试：应该能重新发送消息
        chat.refresh_from_db()
        ChatManager.create_message(user1, chat, "test")
        self.assertEqual(chat.dismissed, False)

    def test_friend_delete_not_friends(self):
        headers = self.generate_header("Ashitemaru4")
        data = {"username":"stranger1"}
        res = self.client.post("/friend/delete", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(FriendManager.are_friends(user4, stranger1), False)
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 2006)

    # * Tests for group admin
    def test_group_set_admin_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"admin":"Ashitemaru3", "action":"add"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        profile = ChatParticipant.objects.get(user=user3, chat=group1)
        self.assertEqual(profile.is_admin, ADMIN)

    def test_group_set_admin_in_dismissed_group(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group_dismissed.id),"admin":"Ashitemaru3", "action":"add"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3011)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        profile = ChatParticipant.objects.get(user=user3, chat=group_dismissed)
        self.assertEqual(profile.is_admin, MEMBER)

    def test_group_remove_admin_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group2.id),"admin":"Ashitemaru2", "action":"remove"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group2.refresh_from_db()
        profile = ChatParticipant.objects.get(user=user2, chat=group2)
        self.assertEqual(profile.is_admin, MEMBER)

    def test_group_set_admin_not_owner(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(group1.id),"admin":"Ashitemaru3", "action":"add"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3006)

    def test_group_set_admin_but_already_owner(self): #对于这类数据异常不显式报错，但是不能把群主的优先级改成管理员
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"admin":"Ashitemaru", "action":"add"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        profile = ChatParticipant.objects.get(user=user1, chat=group1)
        self.assertEqual(profile.is_admin, OWNER)

    def test_group_set_admin_not_in_chat(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"admin":"Ashitemaru2", "action":"add"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    def test_group_set_admin_unknown_action(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"admin":"Ashitemaru2", "action":"unknown"}
        res = self.client.post("/group/admin", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 5001)

    # Tests for group remove participants
    def test_group_remove_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id),"user_to_remove":"Ashitemaru3"}
        res = self.client.post("/group/remove", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group1.refresh_from_db()
        try:
            profile = ChatParticipant.objects.get(user=user3, chat=group1)
            raise AssertionError("User should have been removed from the group")
        except ChatParticipant.DoesNotExist:
            pass

    def test_group_remove_already_dismissed(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group_dismissed.id),"user_to_remove":"Ashitemaru3"}
        res = self.client.post("/group/remove", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3011)

    def test_group_remove_by_admin(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(group2.id),"user_to_remove":"Ashitemaru3"}
        res = self.client.post("/group/remove", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group1.refresh_from_db()
        try:
            profile = ChatParticipant.objects.get(user=user3, chat=group2)
            raise AssertionError("User should have been removed from the group")
        except ChatParticipant.DoesNotExist:
            pass
    def test_group_remove_admin_try_to_remove_owner(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(group2.id),"user_to_remove":"Ashitemaru"}
        res = self.client.post("/group/remove", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3006)

    def test_group_remove_not_in_group(self):
        headers = self.generate_header("Ashitemaru3")
        data = {"chat_id": str(group1.id),"user_to_remove":"Ashitemaru2"}
        res = self.client.post("/group/remove", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3001)

    # * Tests for group dismiss
    def test_group_dismiss_success(self):
        headers = self.generate_header("Ashitemaru")
        data = {"chat_id": str(group1.id)}
        res = self.client.post("/group/dismiss", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        group1.refresh_from_db()
        groupinfo1.refresh_from_db()
        self.assertEqual(group1.dismissed, True)
        # 测试：应该不再能发送消息
        try:
            ChatManager.create_message(user1, group1, "test")
        except BaseCustomError as e:
            self.assertEqual(e.code, 3011)
        # 测试：应该依然能进行其他操作
        ChatManager.user_in_chat(user1, group1)

    def test_group_dismiss_not_owner(self):
        headers = self.generate_header("Ashitemaru2")
        data = {"chat_id": str(group2.id)}
        res = self.client.post("/group/dismiss", content_type="application/json", **headers, data=json.dumps(data))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["code"], 3006)

    def test_upload_files(self):
        file = SimpleUploadedFile(
            "test.txt", b"Hello, world!", content_type="text/plain"
        )
        data = {"file": file}
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/upload", data=data, format="multipart", **headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        self.assertTrue(res.json()["url"].endswith("test.txt"))
        default_storage.delete(MEDIA_ROOT + '/' + res.json()["url"])

    def test_abandon(self):
        headers = self.generate_header("Ashitemaru")
        res = self.client.post("/deregister", content_type="application/json",**headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["code"], 0)
        user1.refresh_from_db()
        self.assertEqual(user1.name, ANONYMOUS_USERNAME)

    # def test_get_message_unread(self):
    #     headers = self.generate_header("Ashitemaru3")
    #     data = {"message_id": str(msg131.id)}
    #     res = self.client.post("/msg/unread", content_type="application/json", **headers, data=json.dumps(data))
    #     self.assertEqual(res.status_code, 401)
    #     self.assertEqual(res.json()["code"], 3002)