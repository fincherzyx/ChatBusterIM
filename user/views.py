import json
import re
import django
from django.contrib.auth import logout as django_logout
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.core.files.storage import default_storage

from IM_project.settings import MEDIA_ROOT, AVATAR_ROOT
from IM_project.safemethods import *
from user.models import User, Friend, Tag, FriendProfile
from utils.utils_exception import *
from utils.utils_request import (
    BAD_METHOD,
    request_failed,
    request_success,
    return_field,
)
from utils.utils_require import MAX_CHAR_LENGTH, CheckRequire, require
from utils.utils_time import get_timestamp
from utils.utils_jwt import generate_jwt_token, check_jwt_token

@CheckRequire
def startup(req: HttpRequest):
    return HttpResponse(
        "Congratulations! You have successfully installed the requirements. Go ahead!"
    )

# @CheckRequire
def register(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Request body example: {"username": "Ashitemaru", "password": "123456"}
    if req.content_type == 'application/json':
        body = json.loads(req.body.decode("utf-8"))
    else:
        body = req.POST

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    password = require(
        body, "password", "string", err_msg="Missing or error type of [password]"
    )

    email = require(
        body, "email", "string", err_msg="Missing or error type of [email]"
    )

    if UserManager.filter(name=username).exists():
        return request_failed(1, "用户已存在", status_code=400)
    else:
        try:
            avatar_file = update_avatar(req)
        except BaseCustomError as e:
            return request_failed(e.code, e.message, status_code=401)
        try:
            user = UserManager.create(name=username, password=password, email=email)
        except UserError as e:
            return request_failed(e.code, e.message, status_code=400)
        user.avatar = save_avatar(avatar_file, user)
        user.save()
        return request_success({"token": generate_jwt_token(username)})

@CheckRequire
def login(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    password = require(
        body, "password", "string", err_msg="Missing or error type of [password]"
    )
    try:
        user = UserManager.get(name=username)
        if user.password == password:
            return request_success({"token": generate_jwt_token(username)})
        else:
            return request_failed(2, "密码错误", status_code=401)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)

# logout
def logout(req: HttpRequest):
    django_logout(req)
    return request_success()

# password verification

@CheckRequire
def info(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    try:
        UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code, e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    try:
        user = UserManager.get(name=username)
        return request_success({"User":user.serialize()})
    except UserError as e:
        return request_failed(e.code, e.message, status_code=401)

@CheckRequire
def search(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        auth_user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    try:
        users = UserManager.filter(name__icontains=username).exclude(name=auth_user.name)
        return request_success({"User":[
            user.serialize() for user in users
        ]})
    except UserError as e:
        return request_failed(e.code, e.message, status_code=401)

@CheckRequire
def verify(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    try:
        if user.password != require(
            json.loads(req.body.decode("utf-8")), "password", "string", err_msg="Missing or error type of [password]"
        ):
            return request_failed(2, "Wrong password", status_code=401)
        return request_success({"isVerified": True})
    except UserError as e:
        return request_failed(e.code, e.message, status_code=401)
@CheckRequire  
def account(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    if req.content_type == "application/json":
        body = json.loads(req.body.decode("utf-8"))
    else:
        body = req.POST
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    newpwd = require(
        body, "newpassword", "string", err_msg="Missing or error type of [newpassword]"
    )
    email = require(
        body, "email", "string", err_msg="Missing or error type of [email]"
    )
    try:
        if newpwd != '':
            user.password = newpwd
        user.name= username
        user.email= email
        try:
            avatar1 = save_avatar(update_avatar(req), user)
        except BaseCustomError as e:
            return request_failed(e.code, e.message, status_code=401)
        if avatar1 != "avatar/default.png":
            user.avatar = avatar1
        user.save()
        return request_success({"token": generate_jwt_token(user.name)})
    except UserError as e:
        return request_failed(e.code, e.message, status_code=401)

@CheckRequire   
def friendlist(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    return request_success({"friendlist":user.friendlist()})

@CheckRequire
def delete_friend(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    try:
        body = json.loads(req.body.decode("utf-8"))
        username = require(
            body, "username", "string", err_msg="Missing or error type of [username]"
        )
        user2  = UserManager.get(name=username)
    except UserError as e:
        return request_failed(e.code, e.message, status_code=401)
    try:
        FriendManager.delete_friends(user,user2)
    except BaseCustomError as e:
        return request_failed(e.code,e.message, status_code=401)
    return request_success()

@CheckRequire
def init_tag(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    body = json.loads(req.body.decode("utf-8"))
    tag = require(
        body, "tag", "string", err_msg="Missing or error type of [tag]"
    )
    tag_users = require(
        body, "users", "list", err_msg="Missing or error type of [tag_users]"
    )
    action = require(
        body, "action", "string", err_msg="Missing or error type of [action]"
    )
    try:
        FriendManager.set_tag(user=user,userlist=tag_users,action=action,tag=tag)
        return request_success()
    except BaseCustomError as e:
        return request_failed(e.code, e.message, status_code=401)

@CheckRequire
def get_tag(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    tags = Tag.objects.filter(owner=user)
    result = {}
    for tag in tags:
        tag_friendship = FriendProfile.objects.filter(owner=user, tag=tag)
        result[tag.name] = [friendship.friend.serialize() for friendship in tag_friendship]
    return request_success({"data":result})

def get_tag_list(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    tags = Tag.objects.filter(owner=user)
    result = [tag.name for tag in tags]
    return request_success({"data":result})

def update_avatar(req:HttpRequest):
    avatar_file = req.FILES.get("avatar")
    if not avatar_file:
        return None
    if avatar_file.size > 1e4:  # 10 kB
        raise GeneralError.throw(5004)
    return avatar_file

def save_avatar(avatar_file, user: User):
    if not avatar_file:
        return "avatar/default.png"
    filename = f"avatar_{user.id}_{get_timestamp()}"
    file_path = f"avatar/{filename}"
    if user.avatar != "avatar/default.png":
        default_storage.delete(user.avatar.path)
    default_storage.save(file_path, avatar_file)
    return file_path

# @CheckRequire
def set_anonymous(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    try:
        user = UserManager.get_by_jwt(req)
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)
    try:
        user.name = ANONYMOUS_USERNAME
        user.password = "nulluser"
        user.email = "Anonymous@anonymous.com"
        user.avatar = "avatar/default.png"
        user.save()
        return request_success()
    except UserError as e:
        return request_failed(e.code,e.message, status_code=401)