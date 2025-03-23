from utils import utils_time
from django.db import models
from utils.utils_request import return_field

from utils.utils_require import MAX_CHAR_LENGTH

# Create your models here.


class User(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=MAX_CHAR_LENGTH, unique=True)
    password = models.CharField(max_length=MAX_CHAR_LENGTH)
    created_time = models.FloatField(default=utils_time.get_timestamp)
    email = models.EmailField(max_length=MAX_CHAR_LENGTH, blank=True)
    friends = models.ManyToManyField("self", blank=True, symmetrical=False)
    avatar = models.CharField(max_length=MAX_CHAR_LENGTH, default="default.png")
    # id, BigAutoField, primary_key=True
    # name, CharField, max_length=MAX_CHAR_LENGTH, unique=True
    # password, CharField, max_length=MAX_CHAR_LENGTH
    # created_time, FloatField, default=utils_time.get_timestamp
    # friends, ManyToManyField to self, blank=True, symmetrical=False
    # avatar, CharField, max_length=MAX_CHAR_LENGTH, default=""

    class Meta:
        indexes = [models.Index(fields=["name"])]

    def serialize(self):
        return {
            "id": self.id,
            "username": self.name,
            "createdAt": self.created_time,
            "email": self.email,
            "avatar": self.avatar,
            "friends": [return_field(friend.serialize(), ["id", "username", "avatar"]) for friend in self.friends.all()]
        }

    def __str__(self) -> str:
        return self.name
