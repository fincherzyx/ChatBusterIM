import json
from channels.generic.websocket import AsyncWebsocketConsumer
from IM_project.safemethods import *
from asgiref.sync import sync_to_async
from utils.utils_response import *
from utils.utils_constant import SUCCESS,ANONYMOUS_USERNAME

class FriendConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')  # 如果配了 auth middleware
        self.room_group_name = f"friend_request_{self.user.id}"
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()
        await self.get_friend_request()
    
    async def receive(self, text_data):
        if self.user.name == ANONYMOUS_USERNAME:
            await send_ws_error(self, 4001, 'Auth Failed')
            return
        data = json.loads(text_data)
        print(data)
        action = data.get('action')

        if action == 'send_friend_request':
            await self.send_friend_request(data)
        elif action== 'accept_friend_request':
            await self.accept_friend_request(data)
        elif action == 'reject_friend_request':
            await self.reject_friend_request(data)
        else:
            await send_ws_error(self, 4004, "Action not found")
    @sync_to_async
    def create_request(self, receiver_id):
        try:
            receiver = UserManager.get(id=receiver_id)
            request = FriendManager.send_request(sender=self.user, receiver=receiver)
            return SUCCESS
        except UserDoesNotExist:
            return [4007,"User not found"]
        except FriendRequestError as e:
            return [4008, str(e)]

    async def send_friend_request(self, data):
        try:
            receiver_id = data['receiver_id']
        except KeyError:
            await send_ws_error(self,4004, "receiver_id not found")
            return
        try:
            created =await self.create_request(receiver_id)
            if created == SUCCESS:
                await send_ws_success(self,'send_friend_request')
                await self.channel_layer.group_send(f"friend_request_{receiver_id}", {
                    'type': 'friend_request_notification',
                    'broadcastby': self.user.name,
                    'message': 'You have a new friend request'
                })
            else:
                await send_ws_error(self, created[0],created[1])
        except ValueError as e:
            await send_ws_error(self, 4005, str(e))
            return
    async def friend_request_notification(self, event):
        data = {"user":event["broadcastby"],"message":event["message"]}
        await send_ws_success(self, 'friend_request', data)
    @sync_to_async
    def fetch_request(self):
        request_receive = Friend_request.objects.filter(receiver=self.user)
        request_send = Friend_request.objects.filter(sender= self.user)
        return {"receive":[fr.sender.serialize() for fr in request_receive],
                "send":[fr.receiver.serialize() for fr in request_send]}
    async def get_friend_request(self):
        request = await self.fetch_request()
        await send_ws_success(self,'get_friend_request',request)

    @sync_to_async
    def accept_request(self, sender_id):
        try:
            sender= UserManager.get(id=sender_id)
            return FriendManager.accept_request(sender=sender,receiver=self.user)
        except UserDoesNotExist:
            return [4007,"User not found"]
        except Friend_request.DoesNotExist:
            return [4004,"Friend_request not found"]
        except FriendRequestError as e:
            return [4006, str(e)]
    async def accept_friend_request(self,data):
        try:
            sender_id = data['sender_id']
        except KeyError:
            await send_ws_error(self,4004, "sender_id not found")
            return
        accepted = await self.accept_request(sender_id)
        if accepted == SUCCESS:
            await send_ws_success(self, 'accept_friend_request')
            await self.channel_layer.group_send(f"friend_request_{sender_id}", {
                    'type': 'friend_accept_notification',
                    'broadcastby': self.user.name,
                    'message': 'Your request has been accepted'
                })
        else:
            await send_ws_error(self, accepted[0],accepted[1])
    async def friend_accept_notification(self, event):
        """ 被请求者接收 WebSocket 推送 """
        data = {"user":event["broadcastby"],"message":event["message"]}
        await send_ws_success(self, 'friend_accept', data)

    @sync_to_async
    def reject_request(self, sender_id):
        try:
            sender= UserManager.get(id=sender_id)
            return FriendManager.reject_request(sender=sender,receiver=self.user)
        except UserDoesNotExist:
            return [4007,"User not found"]
        except Friend_request.DoesNotExist:
            return [4004,"Friend_request not found"]
        except FriendRequestError as e:
            return [4006, str(e)]
    async def reject_friend_request(self,data):
        try:
            sender_id = data['sender_id']
        except KeyError:
            await send_ws_error(self,4004, "sender_id not found")
            return
        accepted = await self.reject_request(sender_id)
        if accepted == SUCCESS:
            await send_ws_success(self, 'reject_friend_request')
            await self.channel_layer.group_send(f"friend_request_{sender_id}", {
                    'type': 'friend_reject_notification',
                    'broadcastby': self.user.name,
                    'message': 'Your request has been rejected'
                })
        else:
            await send_ws_error(self, accepted[0],accepted[1])
    async def friend_reject_notification(self, event):
        """ 被请求者接收 WebSocket 推送 """
        data = {"user":event["broadcastby"],"message":event["message"]}
        await send_ws_success(self, 'friend_reject', data)