import json
from channels.generic.websocket import AsyncWebsocketConsumer
from user.models import *
from asgiref.sync import sync_to_async
from utils.utils_response import *
from utils.utils_constant import SUCCESS,ANONYMOUS_USERNAME

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')  # 如果配了 auth middleware
        self.room_group_name = f"chat_{self.user.id}"
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()
    
    async def receive(self, text_data):
        if self.user.name == ANONYMOUS_USERNAME:
            await send_ws_error(self, 4001, 'Auth Failed')
            return
        data = json.loads(text_data)
        action = data.get('action')