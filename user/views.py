import json
import re
import django
from django.contrib.auth import logout as django_logout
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
@CheckRequire
def user_jwt(req):
    
    token = req.headers.get("Authorization")
    if not token:
        return [3, "Token not found", 401]

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return [4, "Token invalid", 401]
    return [0,user_data]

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

    # TODO Start: [Student] Finish the register function according to the comments below
    # If the user already exists, return request_failed with code 1, "User already exists", http status code 400
    # Else create a new user and save, return code 0, "Succeed", with {"token": generate_jwt_token(user_name)}
    if UserManager.filter(name=username).exists():
        return request_failed(1, "User already exists", status_code=400)
    else:
        user = UserManager.create(name=username, password=password,email= email)
        ret = update_avatar(req,user)
        if type(ret) == JsonResponse:
            return ret
        user.avatar = ret
        user.save()
        return request_success({"token": generate_jwt_token(username)})
    # TODO End: [Student] Finish the register function according to the comments above

@CheckRequire
def login(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Request body example: {"username": "Ashitemaru", "password": "123456"}
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    password = require(
        body, "password", "string", err_msg="Missing or error type of [password]"
    )

    # TODO Start: [Student] Finish the login function according to the comments below
    # If the user does not exist, create a new user and save; while if the user exists, check the password
    # If new user or checking success, return code 0, "Succeed", with {"token": generate_jwt_token(user_name)}
    # Else return request_failed with code 2, "Wrong password", http status code 401
    try:
        user = UserManager.get(name=username)
        if user.password == password:
            return request_success({"token": generate_jwt_token(username)})
        else:
            return request_failed(2, "Wrong password", status_code=401)
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    # TODO End: [Student] Finish the login function according to the comments above


#logout
def logout(req: HttpRequest):
    django_logout(req)
    return request_success()

# password verification

@CheckRequire
def info(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    try:
        auth_username= user_data["username"]
        temporary_user = UserManager.get(name=auth_username)
    except ObjectDoesNotExist:
        return request_failed(7, "Auth failed", status_code=401)
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )

    # Get the user object
    try:
        user = UserManager.get(name=username)
        return request_success({"User":user.serialize()})
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire
def search(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    try:
        auth_username= user_data["username"]
        temporary_user = UserManager.get(name=auth_username)
    except ObjectDoesNotExist:
        return request_failed(7, "Auth failed", status_code=401)
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )

    # Get the user object
    try:
        users = UserManager.filter(name__icontains=username).exclude(name=temporary_user.name)
        return request_success({"User":[
            user.serialize() for user in users
        ]})
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)

@CheckRequire
def verify(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]

    # Get the user object
    try:
        user = UserManager.get(name=user_data["username"])
        if user.password != require(
            json.loads(req.body.decode("utf-8")), "password", "string", err_msg="Missing or error type of [password]"
        ):
            return request_failed(2, "Wrong password", status_code=401)
        return request_success({"isVerified": True})
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
@CheckRequire  
def account(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    body = json.loads(req.body.decode("utf-8"))
    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )
    newpwd = require(
        body, "newpassword", "string", err_msg="Missing or error type of [password]"
    )
    email = require(
        body, "email", "string", err_msg="Missing or error type of [email]"
    )
    try:
        user = UserManager.get(name=user_data["username"])
        if newpwd != '':
            user.password = newpwd
        user.name= username
        user.email= email
        user.save()
        return request_success({"token": generate_jwt_token(user.name)})
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire   
def friendlist(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    try:
        user = UserManager.get(name=user_data["username"])
        return request_success({"friendlist":user.friendlist()})
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire
def delete_friend(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    try:
        user = UserManager.get(name=user_data["username"])
        body = json.loads(req.body.decode("utf-8"))
        username = require(
            body, "username", "string", err_msg="Missing or error type of [username]"
        )
        user2  = UserManager.get(name=username)
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    try:
        FriendManager.delete_friends(user,user2)
    except ValueError:
        request_failed(8,"Not Friend yet", status_code=401)

@CheckRequire
def init_tag(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    try:
        user = UserManager.get(name=user_data["username"])
        body = json.loads(req.body.decode("utf-8"))
        tag = require(
            body, "tag", "string", err_msg="Missing or error type of [tag]"
        )
        if len(tag) > 10:
            return request_failed(9,"Tag too long", status_code=401)
        if len(tag) < 1:
            return request_failed(9,"Tag too short", status_code=401)
        tag_users = require(
            body, "users", "list", err_msg="Missing or error type of [tag_users]"
        )
        action = require(
            body, "action", "string", err_msg="Missing or error type of [action]"
        )
        try:
            tag_users = [UserManager.get(name=user) for user in tag_users]
        except ObjectDoesNotExist:
            return request_failed(5, "User not found", status_code=401)
        tag_friendship = []
        for tag_user in tag_users:
            if not FriendManager.are_friends(user, tag_user):
                return request_failed(8,"Not Friend yet", status_code=401)
            tag_friendship.append(Friend.objects.get(user1=user, user2=tag_user))
        thetag, created = Tag.objects.get_or_create(owner=user, name=tag)
        if (not created) and action == "create":
            return request_failed(10,"Tag already exists", status_code=401)
        if action == "update":
            thetag.delete()
            Tag.objects.create(owner=user, name=tag)
        for tag_user in tag_users:
            profile = FriendProfile.objects.get(owner=user, friend=tag_user)
            profile.tag.add(Tag.objects.get(owner=user, name=tag))
            profile.save()
        return request_success()
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire
def get_tag(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    result = user_jwt(req)
    if result[0] != 0:
        return request_failed(result[0], result[1], status_code=401)
    else :
        user_data = result[1]
    try:
        user = UserManager.get(name=user_data["username"])
    except ObjectDoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    tags = Tag.objects.filter(owner=user)
    result = {}
    for tag in tags:
        tag_friendship = FriendProfile.objects.filter(owner=user, tag=tag)
        result[tag.name] = [friendship.friend.serialize() for friendship in tag_friendship]
    return request_success(result)

        
# @CheckRequire
def update_avatar(req:HttpRequest,user:User):
    avatar_file = req.FILES.get("avatar")
    if not avatar_file:
        return "default.png"
    if avatar_file.size > 1e4:  # 10 kB
        return request_failed(10, "Avatar file too large", status_code=401)
    filename = f"avatar_{user.id}"
    file_path = "avatar/"+filename
    if default_storage.exists(file_path):
        default_storage.delete(file_path)
    file_path = default_storage.save(file_path, avatar_file)
    return filename