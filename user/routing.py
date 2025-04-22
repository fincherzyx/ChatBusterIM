from django.urls import re_path
from user.consumers import FriendConsumer

websocket_urlpatterns = [
    re_path(r'ws/friend/$', FriendConsumer.as_asgi()),
]
