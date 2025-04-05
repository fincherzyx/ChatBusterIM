import json
import re
import django
from django.contrib.auth import logout as django_logout
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.core.files.storage import default_storage
from pydantic import Json

from IM_project.settings import MEDIA_ROOT, AVATAR_ROOT
from user.models import User, Friend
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

    # TODO Start: [Student] Finish the register function according to the comments below
    # If the user already exists, return request_failed with code 1, "User already exists", http status code 400
    # Else create a new user and save, return code 0, "Succeed", with {"token": generate_jwt_token(user_name)}
    if User.objects.filter(name=username).exists():
        return request_failed(1, "User already exists", status_code=400)
    else:
        user = User(name=username, password=password,email= email)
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
    if not User.objects.filter(name=username).exists():
        return request_failed(2, "User not exists", status_code=401)
    else:
        user = User.objects.get(name=username)
        if user.password == password:
            return request_success({"token": generate_jwt_token(username)})
        else:
            return request_failed(2, "Wrong password", status_code=401)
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
    token = req.headers.get("Authorization")
    if not token:
        return request_failed(3, "Token not found", status_code=401)

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return request_failed(4, "Token invalid", status_code=401)
    try:
        auth_username= user_data["username"]
        temporary_user = User.get_nonanonymous(name=auth_username)
    except User.DoesNotExist:
        return request_failed(7, "Auth failed", status_code=401)
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )

    # Get the user object
    try:
        user = User.get_nonanonymous(name=username)
        return request_success({"User":user.serialize()})
    except User.DoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire
def search(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Get the token from the request header
    token = req.headers.get("Authorization")
    if not token:
        return request_failed(3, "Token not found", status_code=401)

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return request_failed(4, "Token invalid", status_code=401)
    try:
        auth_username= user_data["username"]
        temporary_user = User.get_nonanonymous(name=auth_username)
    except User.DoesNotExist:
        return request_failed(7, "Auth failed", status_code=401)
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "username", "string", err_msg="Missing or error type of [username]"
    )

    # Get the user object
    try:
        users = User.objects.filter(name__icontains=username).exclude(name=temporary_user.name)
        return request_success({"User":[
            user.serialize() for user in users
        ]})
    except User.DoesNotExist:
        return request_failed(5, "User not found", status_code=401)

@CheckRequire
def verify(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    token = req.headers.get("Authorization")
    if not token:
        return request_failed(3, "Token not found", status_code=401)

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return request_failed(4, "Token invalid", status_code=401)

    # Get the user object
    try:
        user = User.objects.get(name=user_data["username"])
        if user.password != require(
            json.loads(req.body.decode("utf-8")), "password", "string", err_msg="Missing or error type of [password]"
        ):
            return request_failed(2, "Wrong password", status_code=401)
        return request_success({"isVerified": True})
    except User.DoesNotExist:
        return request_failed(5, "User not found", status_code=401)
@CheckRequire  
def account(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    token = req.headers.get("Authorization")
    if not token:
        return request_failed(3, "Token not found", status_code=401)

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return request_failed(4, "Token invalid", status_code=401)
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
        user = User.objects.get(name=user_data["username"])
        if newpwd != '':
            user.password = newpwd
        user.name= username
        user.email= email
        user.save()
        return request_success({"token": generate_jwt_token(user.name)})
    except User.DoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire   
def friendlist(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    token = req.headers.get("Authorization")
    if not token:
        return request_failed(3, "Token not found", status_code=401)

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return request_failed(4, "Token invalid", status_code=401)
    try:
        user = User.objects.get(name=user_data["username"])
        return request_success({"friendlist":user.friendlist()})
    except User.DoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    
@CheckRequire
def delete_friend(req:HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    token = req.headers.get("Authorization")
    if not token:
        return request_failed(3, "Token not found", status_code=401)

    # Check the token
    user_data = check_jwt_token(token[7:])
    if user_data is None:
        return request_failed(4, "Token invalid", status_code=401)
    try:
        user = User.get_nonanonymous(name=user_data["username"])
        body = json.loads(req.body.decode("utf-8"))
        username = require(
            body, "username", "string", err_msg="Missing or error type of [username]"
        )
        user2  = User.get_nonanonymous(name=username)
    except User.DoesNotExist:
        return request_failed(5, "User not found", status_code=401)
    try:
        Friend.delete_friends(user,user2)
    except ValueError:
        request_failed(8,"Not Friend yet", status_code=401)
        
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