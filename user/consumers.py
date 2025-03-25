import json
from channels.generic.websocket import AsyncWebsocketConsumer
from user.models import User, Friend_request
from asgiref.sync import sync_to_async

class FriendConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']  # 如果配了 auth middleware
        if self.user is None:
            await self.close()
        await self.accept()

    async def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action')

        if action == 'send_friend_request':
            await self.send_friend_request(data)
        elif action == 'get_friend_requests':
            await self.get_friend_requests()

    @sync_to_async
    def create_request(self, receiver_id):
        receiver = User.objects.get(id=receiver_id)
        fr, created = Friend_request.objects.get_or_create(
            sender=self.user, receiver=receiver)
        return created

    async def send_friend_request(self, data):
        receiver_id = data['receiver_id']
        print(receiver_id)
        created = await self.create_request(receiver_id)
        await self.send(text_data=json.dumps({
            'action': 'send_friend_request',
            'result': 'success' if created else 'already_sent'
        }))

    @sync_to_async
    def fetch_requests(self):
        requests = Friend_request.objects.filter(receiver=self.user)
        return [fr.serialize() for fr in requests]

    async def get_friend_requests(self):
        requests = await self.fetch_requests()
        await self.send(text_data=json.dumps({
            'action': 'get_friend_requests',
            'requests': requests
        }))
