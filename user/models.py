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
    friends = models.ManyToManyField("self", blank=True, symmetrical=True)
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
        }
    def friendlist(self):
        return [friend.serialize() for friend in self.friends.all()]
    
    def __str__(self) -> str:
        return self.name
    
class Friend_request(models.Model):
    id = models.BigAutoField(primary_key=True)
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sender")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="receiver")
    created_time = models.FloatField(default=utils_time.get_timestamp)
    # id, BigAutoField, primary_key=True
    # sender, ForeignKey to User, on_delete=CASCADE, related_name="sender"
    # receiver, ForeignKey to User, on_delete=CASCADE, related_name="receiver"
    # created_time, FloatField, default=utils_time.get_timestamp

    def serialize(self):
        return {
            "id": self.id,
            "sender": self.sender.serialize(),
            "receiver": self.receiver.serialize(),
            "createdAt": self.created_time,
        }
    class Meta:
        db_table = 'friend_request'  # 数据库表名
        indexes = [
            models.Index(fields=['sender']),       # 单独给 sender 加索引
            models.Index(fields=['receiver']),     # 单独给 receiver 加索引
            models.Index(fields=['sender', 'receiver']),  # 联合索引，优化唯一性查找
        ]
        unique_together = ('sender', 'receiver')   # 同一对好友申请只能存在一条

    def __str__(self) -> str:
        return f"{self.sender} -> {self.receiver}"
