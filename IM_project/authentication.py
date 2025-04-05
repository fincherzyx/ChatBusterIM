from channels.auth import AuthMiddlewareStack
from channels.db import database_sync_to_async
import json
from utils.utils_jwt import check_jwt_token  # 导入你写的 JWT 工具
from user.models import User
from urllib.parse import parse_qs 
from asgiref.sync import sync_to_async

class JWTAuthMiddleware:
    def __init__(self, inner):
        self.inner = inner
    
    async def __call__(self, scope, receive, send):
        # 从 query_string 获取 token，例如 /ws/friend/?token=xxx
        query_string = scope.get("query_string", b"").decode()
        query_params = parse_qs(query_string)
        token_list = query_params.get("token", [])

        token = token_list[0] if token_list else None
        if token:
            # 使用你的 JWT 工具验证 token
            payload = check_jwt_token(token)
            if payload:
                user = await self.get_user(payload['username'])
                scope['user'] = user
            else:
                scope['user'] = await sync_to_async(User.get_anonymous_user)()
        else:
            scope['user'] = await sync_to_async(User.get_anonymous_user)()

        # 调用 WebSocket 消费者
        return await self.inner(scope, receive, send)

    @database_sync_to_async
    def get_user(self, username):
        try:
            return User.objects.get(name=username)
        except User.DoesNotExist:
            return User.get_anonymous_user()#!ISSUE AnonymousUser unusable!
