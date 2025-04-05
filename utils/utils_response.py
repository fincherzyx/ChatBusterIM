import json
from functools import wraps
from .utils_constant import ANONYMOUS_USERNAME,USER_NOTFOUND

async def send_ws_error(consumer, code, message):
    print(
        {
            "action": "error",
            "status": "error",
            "error": {"code": code, "message": message},
        }
    )
    await consumer.send(text_data=json.dumps({
        'action': 'error',
        'status': 'error',
        'error': {
            'code': code,
            'message': message
        }
    }))

async def send_ws_success(consumer, action, data=None):
    print(
        {
            "action": action,
            "status": "success",
            "data": data,
        }
    )
    await consumer.send(text_data=json.dumps({
        'action': action,
        'status': 'success',
        'data': data,
    }))

async def send_ws_broadcast(consumer, status, broadcastby , data=None):
    print(
        {
            "action": "broadcast",
            "status": status,
            "broadcastby": broadcastby,
            "data": data,
        }
    )
    await consumer.send(text_data=json.dumps({
        'action': 'broadcast',
        'status': status,
        'broadcastby': broadcastby,
        'data': data,
    }))

class FriendRequestError(Exception):
    pass
