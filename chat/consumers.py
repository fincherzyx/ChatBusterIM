import json
from channels.generic.websocket import AsyncWebsocketConsumer
from user.models import *
from asgiref.sync import sync_to_async
from utils.utils_response import *
from utils.utils_constant import SUCCESS,ANONYMOUS_USERNAME
from chat.models import *
from IM_project.safemethods import *

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')  # 如果配了 auth middleware
        chats = await sync_to_async(list)(Chat.objects.filter(chatparticipant__user=self.user))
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
        # elif action == 'set_read':
        #     await self.set_read(data)
        # elif action == 'get_messages':
        #     await self.get_messages(data)
        else:
            await send_ws_error(self, 4004, "Action not found")

    @sync_to_async
    def create_message(self, chat_id, content, reply_to=None, file=None, msg_type='text'):
        try:
            chat = Chat.objects.get(id=chat_id)
            if ChatManager.user_in_chat(chat=chat, user=self.user):  # 确保用户在聊天中
                message = ChatManager.create_message(sender=self.user, chat=chat, content=content, reply_to=reply_to, file=file, msg_type=msg_type)
                return SUCCESS, message
            else:
                return [4007, "User not in chat"], None
        except Chat.DoesNotExist:
            return [4007, "Chat not found"], None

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
            status, message = await self.create_message(chat_id, content, reply_to, file, msg_type)
            if status == SUCCESS:
                await send_ws_success(self, 'send_message')
                await self.channel_layer.group_send(f"chat_{chat_id}", {
                    'type': 'message_notification',
                    'message': message.serialize(),
                })
            else:
                await send_ws_error(self, status[0], status[1])
        except ValueError as e:
            await send_ws_error(self, 4007, str(e))
    async def message_notification(self, event):
        message = event['message']
        await self.send(text_data=json.dumps({
            'action': 'message_notification',
            'message': message
        }))

    

