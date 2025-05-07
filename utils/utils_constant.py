# from user.models import User
# NULLUSER, created = User.objects.get_or_create(name="NULLUSER", password="nulluser",email="null@user.com")
ANONYMOUS_USERNAME="Anonymous"
SUCCESS= [2000,'success']
USER_NOTFOUND = [4007, 'User not Found']
MEMBER=0 
ADMIN=1
OWNER=2

class Cache:
    _cache = {}

    @classmethod
    def set(cls, key, value, timeout=None):  # timeout参数保留但不使用
        cls._cache[key] = value

    @classmethod
    def get(cls, key):
        return cls._cache.get(key)

    @classmethod
    def delete(cls, key):
        cls._cache.pop(key, None)
        
cache = Cache()