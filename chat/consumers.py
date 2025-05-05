import json
from channels.generic.websocket import AsyncWebsocketConsumer
from user.models import *
from asgiref.sync import sync_to_async
from utils.utils_response import *
from utils.utils_constant import SUCCESS,ANONYMOUS_USERNAME
from chat.models import *
from IM_project.safemethods import *
from django.core.cache import cache

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')  # 如果配了 auth middleware
        await self.accept()
        chats = await sync_to_async(list)(Chat.objects.filter(chatparticipant__user=self.user))
        for chat in chats:
            await self.channel_layer.group_add(f"chat_{chat.id}", self.channel_name)
        await sync_to_async(cache.set)(f"user_channel_{self.user.id}", self.channel_name, timeout=86400)
        await self.get_chat_list()
    
    async def receive(self, text_data):
        if self.user.name == ANONYMOUS_USERNAME:
            await send_ws_error(self, 4001, 'Auth Failed')
            return
        data = json.loads(text_data)
        action = data.get('action')
        if action == 'send_message':
            await self.send_message(data)
        elif action == 'set_read':
            await self.set_read(data)
        else:
            await send_ws_error(self, 4004, "Action not found")

    @sync_to_async
    def fetch_all_chat(self):
        chats = ChatManager.fetch_all_chat(self.user)
        return chats
    async def get_chat_list(self):
        try:
            chats = await self.fetch_all_chat()
            await send_ws_success(self, 'get_chat_list', chats)
        except BaseCustomError as e:
            await send_ws_error(self, e.code, e.message)
    
    @sync_to_async
    def execute_set_read(self,chat_id):
        chat = ChatManager.get(id=chat_id)
        ChatManager.clear_unreads(self.user, chat)
    async def set_read(self, data):
        try:
            chat_id = data['chat_id']
        except KeyError:
            await send_ws_error(self, 4004, "chat_id or content not found")
            return
        try:
            await self.execute_set_read(chat_id)
            await send_ws_success(self, 'set_read')
            await self.channel_layer.group_send(f"chat_{chat_id}", {
                'type': 'read_notification',
                'user_id': self.user.id,
            })
        except BaseCustomError as e:
            await send_ws_error(self, e.code, e.message)
    async def read_notification(self, event):
        user_id = event['user_id']
        print({
            'action': 'read_notification',
            'user_id':user_id
        }
        )
        await self.send(text_data=json.dumps({
            'action': 'read_notification',
            'user_id':user_id
        }))


    @sync_to_async
    def create_message(self, chat_id, content, reply_to=None, file=None, msg_type='text'):
        chat = ChatManager.get(id=chat_id)
        message = ChatManager.create_message(sender=self.user, chat=chat, content=content, reply_to=reply_to, file=file, msg_type=msg_type)
        return message

    async def send_message(self, data):
        try:
            chat_id = data['chat_id']
            content = data['content']
            msg_type = data.get('msg_type', 'text')
            reply_to = data.get('reply_to', None)
            file = data.get('file', None)
        except KeyError:
            await send_ws_error(self, 4004, "chat_id or content not found")
            return
        try:
            message = await self.create_message(chat_id, content, reply_to, file, msg_type)
            await send_ws_success(self, 'send_message')
            await self.channel_layer.group_send(f"chat_{chat_id}", {
                'type': 'message_notification',
                'message': message.serialize(),
            })
        except BaseCustomError as e:
            await send_ws_error(self, e.code, e.message)
    async def message_notification(self, event):
        message = event['message']
        print({
            'action': 'message_notification',
            'message': message
        }
        )
        await self.send(text_data=json.dumps({
            'action': 'message_notification',
            'message': message
        }))

    @sync_to_async
    def get_user_chat_profile(self,chat_id):
        chat=ChatManager.get(id=chat_id)
        data = ChatManager.get_user_chat_profile(user= self.user,chat=chat)
        return data
    async def join_chat_group(self, event):
        chat_id = event.get("chat_id")
        try:
            await self.channel_layer.group_add(f"chat_{chat_id}", self.channel_name)
            data = await self.get_user_chat_profile(chat_id=chat_id)
        except BaseCustomError as e:
            await send_ws_error(self, e.code, e.message)
        await send_ws_success(self,
            "join_chat_group",
            data
        )
    

