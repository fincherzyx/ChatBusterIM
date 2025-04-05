"""
ASGI config for DjangoHW project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.1/howto/deployment/asgi/
"""

import os
import django
from django.core.asgi import get_asgi_application
from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter


os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'IM_project.settings')
django.setup()

from IM_project.authentication import JWTAuthMiddleware
import user.routing  # 你自己的 ws 路由
import chat.routing

application = ProtocolTypeRouter({
    "http": get_asgi_application(),  # 处理 HTTP 请求
    "websocket": JWTAuthMiddleware(
        AuthMiddlewareStack(
            URLRouter(
                user.routing.websocket_urlpatterns  # 你的 ws 路由
                + chat.routing.websocket_urlpatterns  # 聊天室的 ws 路由
            )
        )
    ),
})
