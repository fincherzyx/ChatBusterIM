import json
import re
import django
import os
from django.contrib.auth import logout as django_logout
from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.core.files.storage import default_storage

from IM_project.settings import MEDIA_ROOT, AVATAR_ROOT
from IM_project.safemethods import *
from user.models import User, Friend, Tag, FriendProfile
from utils.utils_request import (
    BAD_METHOD,
    request_failed,
    request_success,
    return_field,
)
from utils.utils_require import MAX_CHAR_LENGTH, CheckRequire, require
from utils.utils_time import get_timestamp
from utils.utils_jwt import generate_jwt_token, check_jwt_token,user_jwt

@CheckRequire
def delete_message(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    message_id = require(
        body, "message_id", "string", err_msg= "Missing or error type of [message_id]"
    )
    
    user = UserManager.get(name=username)
    message = Message.objects.get(id= message_id)
    try:
        chat = message.chat
        ChatParticipant.objects.get(user=user, chat = chat)
    except:
        return request_failed(12, "Message not available for user", status_code=401)
    ChatManager.delete_message(user=user, message=message)
    return request_success()

@CheckRequire
def select_message(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [chat_id]"
    )
    time_start = require(
        body, "time_start", "float", err_msg= "Missing or error type of [time_start]"
    )
    time_end = require(
        body, "time_end", "float", err_msg= "Missing or error type of [time_end]"
    )
    try:
        user = UserManager.get(name=username)
        chat = Chat.objects.get(id= chat_id)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    try:
        data = ChatManager.filter_message_for_user(user, chat=chat, created_time__gte=time_start, created_time__lte=time_end, order_by='created_time')
    except:
        return request_failed(12, "Message not available for user", status_code=401)
    return request_success({"data":data})

@CheckRequire
def set_chat(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [chat_id]"
    )
    mute = body.get("mute", None)
    pinned = body.get("pinned", None)
    nickname = body.get("nickname", None)
    
    try:
        user = UserManager.get(name=username)
        chat = Chat.objects.get(id= chat_id)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    
    try:
        ChatManager.set_chatstatus(user=user, chat=chat, mute=mute, pinned=pinned, nickname=nickname)
    except:
        return request_failed(12, "Message not available for user", status_code=401)
    
    return request_success()
@CheckRequire
def load_message(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [chat_id]"
    )
    direction = require(
        body, "direction", "string", err_msg= "Missing or error type of [direction]"
    )
    time_bound = require(
        body, "time", "float", err_msg= "Missing or error type of [time_bound]"
    )
    try:
        user = UserManager.get(name=username)
        chat = Chat.objects.get(id= chat_id)
        if not ChatManager.user_in_chat(user=user, chat=chat):
            return request_failed(12, "User not in chat", status_code=401)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    try:
        data = ChatManager.load_chat_context(chat=chat, time=time_bound, direction=direction)
    except:
        return request_failed(12, "Message not available for user", status_code=401)
    return request_success({"data":data})

@CheckRequire
def create_group(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))

    ownername = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    name = require(
        body, "name", "string", err_msg= "Missing or error type of [name]"
    )
    usernamelist = require(
        body, "userlist", "list", err_msg= "Missing or error type of [userlist]"
    )
    userlist=[]
    for username in usernamelist:
        try:
            user = UserManager.get(name=username)
            userlist.append(user)
        except:
            return request_failed(4, "User not found", status_code=401)
    try:
        user = UserManager.get(name=ownername)
        chat = ChatManager.create_group(owner=user, name=name, userlist=userlist)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    return request_success({"chat_id":chat.id})

@CheckRequire
def get_group_info(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        user = UserManager.get(name=username)
        chat = Chat.objects.get(id= chat_id)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    try:
        data = ChatManager.get_group_info(user=user,chat=chat)
    except:
        return request_failed(14, "Not Available", status_code=401)
    return request_success(data)
@CheckRequire
def group_owner_handover(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    new_ownername = require(
        body, "new_ownername", "string", err_msg= "Missing or error type of [new_ownername]"
    )
    try:
        user = UserManager.get(name=username)
        chat = Chat.objects.get(id= chat_id)
        new_owner = UserManager.get(name=new_ownername)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    try:
        ChatManager.group_owner_handover(user=user,chat=chat,new_owner=new_owner)
    except:
        return request_failed(14, "Not Available", status_code=401)
    return request_success()

@CheckRequire
def group_quit(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        user = UserManager.get(name=username)
        chat = Chat.objects.get(id= chat_id)
    except:
        return request_failed(4, "Chat or User not found", status_code=401)
    try:
        ChatManager.group_quit(user=user,chat=chat)
    except:
        return request_failed(14, "Not Available", status_code=401)
    return request_success()

# @CheckRequire
def upload_file(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    file = req.FILES.get('file')
    if not file:
        return request_failed(4, "File not found", status_code=401)
    try:
        user = UserManager.get(name=user_data["username"])
    except UserDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    filename = f"{user.id}_{get_timestamp()}_{file.name}"
    file_path = f"uploads/{filename}"
    default_storage.save(file_path, file)
    return request_success({"url":f"{settings.MEDIA_URL}{file_path}"})
