import json
from channels.generic.websocket import AsyncWebsocketConsumer
from user.models import *
from asgiref.sync import sync_to_async
from utils.utils_response import *
from utils.utils_constant import SUCCESS,ANONYMOUS_USERNAME
from chat.models import *

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')  # 如果配了 auth middleware
        chats = Chat.objects.filter(ChatParticipant__user=self.user)
        for chat in chats:
            await self.channel_layer.group_add(f"chat_{chat.id}", self.channel_name)
        await self.accept()
    
    async def receive(self, text_data):
        if self.user.name == ANONYMOUS_USERNAME:
            await send_ws_error(self, 4001, 'Auth Failed')
            return
        data = json.loads(text_data)
        action = data.get('action')
        if action == 'send_message':
            await self.send_message(data)
        # elif action == 'get_messages':
        #     await self.get_messages(data)
        else:
            await send_ws_error(self, 4004, "Action not found")

    @sync_to_async
    def create_message(self, chat_id, content):
        try:
            chat = Chat.objects.get(id=chat_id)
            if not chat.participants.filter(id=self.user.id).exists():
                raise ValueError("User not in chat")
            message = Message.create(sender=self.user, chat=chat, content=content)
            return message
        except Chat.DoesNotExist:
            raise ValueError("Chat not found")
        except Exception as e:
            raise ValueError(str(e))

    async def send_message(self, data):
        try:
            chat_id = data['chat_id']
            content = data['content']
        except KeyError:
            await send_ws_error(self, 4004, "chat_id or content not found")
            return
        try:
            message = await self.create_message(chat_id, content)
            await self.channel_layer.group_send(f"chat_{chat_id}", {
                'type': 'message_notification',
                'message': message.serialize()
            })
        except ValueError as e:
            await send_ws_error(self, 4007, str(e))
    async def message_notification(self, event):
        message = event['message']
        await self.send(text_data=json.dumps({
            'action': 'message_notification',
            'message': message
        }))

