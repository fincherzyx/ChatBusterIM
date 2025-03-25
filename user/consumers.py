import json
from channels.generic.websocket import AsyncWebsocketConsumer
from user.models import User, Friend_request
from asgiref.sync import sync_to_async
from utils.utils_ws_response import send_ws_error

class FriendConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')  # 如果配了 auth middleware
        await self.accept()
    
    async def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action')

        if action == 'send_friend_request':
            await self.send_friend_request(data)
        elif action == 'get_friend_requests':
            await self.get_friend_requests()
        else:
            await send_ws_error(self, 4004, "Action not found")

    @sync_to_async
    def create_request(self, receiver_id):
        try:
            receiver = User.objects.get(id=receiver_id)
            fr, created = Friend_request.objects.get_or_create(sender=self.user, receiver=receiver)
            return created
        except User.DoesNotExist:
            return False

    async def send_friend_request(self, data):
        receiver_id = data['receiver_id']
        if not receiver_id:
            await send_ws_error(self,4004, "receiver_id not found")
            return
        try:
            created = await self.create_request(receiver_id)
        except ValueError as e:
            await send_ws_error(self, 4005, str(e))
            return
        await self.send(text_data=json.dumps({
            'action': 'send_friend_request',
            'status': 'success' if created else 'already_sent'
        }))
    
    @sync_to_async
    def fetch_requests(self):
        requests = Friend_request.objects.filter(receiver=self.user)
        return [fr.serialize() for fr in requests]
    async def get_friend_requests(self):
        requests = await self.fetch_requests()
        await self.send(text_data=json.dumps({
            'action': 'get_friend_requests',    
            'data': requests   #只设置 action status data字段， 如果action="error"则设置error字段
        }))