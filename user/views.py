import json
import re
import django
from django.contrib.auth import logout as django_logout
from django.http import HttpRequest, HttpResponse

from user.models import User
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

@CheckRequire
def register(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Request body example: {"userName": "Ashitemaru", "password": "123456"}
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "userName", "string", err_msg="Missing or error type of [userName]"
    )
    password = require(
        body, "password", "string", err_msg="Missing or error type of [password]"
    )
    avatar = "default.png"

    # TODO Start: [Student] Finish the register function according to the comments below
    # If the user already exists, return request_failed with code 1, "User already exists", http status code 400
    # Else create a new user and save, return code 0, "Succeed", with {"token": generate_jwt_token(user_name)}
    if User.objects.filter(name=username).exists():
        return request_failed(1, "User already exists", status_code=400)
    else:
        user = User(name=username, password=password, avatar=avatar)
        user.save()
        return request_success({"token": generate_jwt_token(username)})
    # TODO End: [Student] Finish the register function according to the comments above

@CheckRequire
def login(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Request body example: {"userName": "Ashitemaru", "password": "123456"}
    body = json.loads(req.body.decode("utf-8"))

    username = require(
        body, "userName", "string", err_msg="Missing or error type of [userName]"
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
    return request_success("Logout succeed")