# from user.models import User
# NULLUSER, created = User.objects.get_or_create(name="NULLUSER", password="nulluser",email="null@user.com")
ANONYMOUS_USERNAME="Anonymous"
SUCCESS= [2000,'success']
USER_NOTFOUND = [4007, 'User not Found']
class UserDoesNotExist(Exception):
    pass
class UserNotInChat(Exception):
    pass
class UsersNotFriends(Exception):
    pass