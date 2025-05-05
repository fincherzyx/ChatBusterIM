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
from utils.utils_jwt import generate_jwt_token, check_jwt_token

# @CheckRequire
def delete_message(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    message_id = require(
        body, "message_id", "string", err_msg= "Missing or error type of [message_id]"
    )
    try:
        message = ChatManager.get_message(id= message_id)
        ChatManager.delete_message(user=user, message=message)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()

@CheckRequire
def select_message(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [chat_id]"
    )
    time_start = body.get("time_start", None)
    time_end = body.get("time_end", get_timestamp())
    sender_name = body.get("sender", None)
    message_id = body.get("msg_id", None)
    try:
        filters = {
            "created_time__lte": time_end,

        }
        if time_start is not None:
            filters["created_time__gte"] = time_start
        if sender_name is not None:
            sender = UserManager.get(name=sender_name)
            filters["sender"] = sender
        if message_id is not None:
            filters["id"] = message_id
        chat = ChatManager.get(id= chat_id)
        data = ChatManager.filter_message_for_user(user, chat=chat, **filters, order_by='created_time')
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success({"data":data})

@CheckRequire
def set_chat(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [chat_id]"
    )
    mute = body.get("mute", None)
    pinned = body.get("pinned", None)
    nickname = body.get("nickname", None)
    try:
        chat = ChatManager.get(id= chat_id)
        ChatManager.set_chatstatus(user=user, chat=chat, mute=mute, pinned=pinned, nickname=nickname)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()
@CheckRequire
def load_message(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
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
        chat = ChatManager.get(id= chat_id)
        data = ChatManager.load_chat_context(user=user,chat=chat, time=time_bound, direction=direction)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success({"data":data})

@CheckRequire
def create_group(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    name = require(
        body, "name", "string", err_msg= "Missing or error type of [name]"
    )
    usernamelist = require(
        body, "userlist", "list", err_msg= "Missing or error type of [userlist]"
    )
    userlist=[]
    try:
        for username in usernamelist:
            users = UserManager.get(name=username)
            userlist.append(users)
        chat = ChatManager.create_group(owner=user, name=name, userlist=userlist)
    except BaseCustomError as e:
        return request_failed(e.code,e.message, status_code=401)
    return request_success({"chat_id":chat.id})

@CheckRequire
def get_group_info(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        data = ChatManager.get_group_info(user=user,chat=chat)
    except BaseCustomError as e:
        return request_failed(e.code,e.message, status_code=401)
    return request_success(data)

@CheckRequire
def get_chat_info(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        data = ChatManager.get_chat_info(user=user,chat=chat)
    except BaseCustomError as e:
        return request_failed(e.code,e.message, status_code=401)
    return request_success(data)
@CheckRequire
def get_friend_chat(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    friend_name = require(
        body, "friend_name", "string", err_msg= "Missing or error type of [friend_name]"
    )
    try:
        friend = UserManager.get(name=friend_name)
        chat = ChatManager.get_friend_chat(user1=user,user2=friend)
    except BaseCustomError as e:
        return request_failed(e.code,e.message, status_code=401)
    return request_success({"chat_id":chat.id})
@CheckRequire
def group_owner_handover(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    new_ownername = require(
        body, "new_ownername", "string", err_msg= "Missing or error type of [new_ownername]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        new_owner = UserManager.get(name=new_ownername)
        ChatManager.group_owner_handover(user=user,chat=chat,new_owner=new_owner)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()

@CheckRequire
def group_quit(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        ChatManager.group_quit(user=user,chat=chat)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()
def group_set_admin(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    new_adminname = require(
        body, "admin", "string", err_msg= "Missing or error type of [new_adminname]"
    )
    action = require(
        body, "action", "string", err_msg= "Missing or error type of [action]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        new_admin = UserManager.get(name=new_adminname)
        ChatManager.group_set_admin(user=user,chat=chat,participant_list=[new_admin],action= action)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()

def group_remove_participant(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    user_to_remove = require(
        body, "user_to_remove", "string", err_msg= "Missing or error type of [user_to_remove]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        user_to_remove= UserManager.get(name=user_to_remove)
        ChatManager.group_remove_participant(user=user,chat=chat,participant= user_to_remove)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()

def group_dismiss(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        ChatManager.group_dismiss(user=user,chat=chat)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()

def unreads_clear(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    chat_id = require(
        body, "chat_id", "string", err_msg= "Missing or error type of [name]"
    )
    try:
        chat = ChatManager.get(id= chat_id)
        ChatManager.clear_unreads(user=user,chat=chat)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    return request_success()

@CheckRequire
def upload_file(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    file = req.FILES.get('file')
    if not file:
        return request_failed(5002, GeneralError.ERROR_CODES[5002], status_code=401)
    filename = f"{user.id}_{get_timestamp()}_{file.name}"
    file_path = f"uploads/{filename}"
    default_storage.save(file_path, file)
    return request_success({"url":f"{file_path}"})

@CheckRequire
def get_message_read_status(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    message_id = require(
        body, "message_id", "string", err_msg= "Missing or error type of [message_id]"
    )
    try:
        message = ChatManager.get_message(id= message_id)
        read_users, unread_users = ChatManager.get_read_and_unread_users(user=user,message=message)
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)
    read_users_list = [read_user.serialize() for read_user in read_users]
    unread_users_list = [unread_user.serialize() for unread_user in unread_users]
    return request_success({"read_users": read_users_list, "unread_users": unread_users_list})   
