import json

async def send_ws_error(consumer, code, message):
    await consumer.send(text_data=json.dumps({
        'action': 'error',
        'error': {
            'code': code,
            'message': message
        }
    }))
