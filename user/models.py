from utils import utils_time
from django.db import models
from utils.utils_request import return_field
from django.db.models import Q
from utils.utils_constant import ANONYMOUS_USERNAME,SUCCESS
from utils.utils_require import MAX_CHAR_LENGTH
from utils.utils_response import FriendRequestError

# Create your models here.


class User(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=MAX_CHAR_LENGTH, unique=True)
    password = models.CharField(max_length=MAX_CHAR_LENGTH)
    created_time = models.FloatField(default=utils_time.get_timestamp)
    email = models.EmailField(max_length=MAX_CHAR_LENGTH, blank=True)
    avatar = models.ImageField(upload_to='avatar/', default='avatar/default.png')
    # id, BigAutoField, primary_key=True
    # name, CharField, max_length=MAX_CHAR_LENGTH, unique=True
    # password, CharField, max_length=MAX_CHAR_LENGTH
    # created_time, FloatField, default=utils_time.get_timestamp
    # friends, ManyToManyField to self, blank=True, symmetrical=False
    # avatar, CharField, max_length=MAX_CHAR_LENGTH, default=""

    class Meta:
        indexes = [models.Index(fields=["name"])]

    def serialize(self):
        if self.name != ANONYMOUS_USERNAME:
            return {
                "id": self.id,
                "username": self.name,
                "createdAt": self.created_time,
                "email": self.email,
                "avatar": "/api/"+self.avatar.url,
            }
        else:
            raise ValueError("Invalid User")
    def friendlist(self):
        friendships = Friend.objects.filter(Q(user1=self) | Q(user2=self))
        return [f.user2.serialize() if f.user1 == self else f.user1.serialize() for f in friendships]
    
    def __str__(self) -> str:
        return self.name
    
    @staticmethod
    def get_anonymous_user():
        try:
            return User.objects.get(name=ANONYMOUS_USERNAME)
        except User.DoesNotExist:
            # 如果不存在，则创建一个匿名用户
            return User.objects.create(name= ANONYMOUS_USERNAME, password="", created_time=utils_time.get_timestamp())

    @classmethod
    def get_nonanonymous(cls, **kwargs):
        try:
            user = cls.objects.get(**kwargs)
            if user.name == ANONYMOUS_USERNAME:
                raise cls.DoesNotExist("Anonymous user is not a valid target")
            return user
        except cls.DoesNotExist:
            raise
    
class Friend(models.Model):
    user1 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user1')
    user2 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user2')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user1', 'user2')

    def __str__(self):
        return f"{self.user1.name} - {self.user2.name}"

    @classmethod
    def make_friend(cls, user_a, user_b):
        if user_a == user_b:
            raise ValueError("You cannot be friends with yourself.")
        
        # 排序确保唯一性（user1.id < user2.id）
        user1, user2 = sorted([user_a, user_b], key=lambda x: x.id)
        
        # 创建或返回已存在的好友关系
        friend, created = cls.objects.get_or_create(user1=user1, user2=user2)
        if created:
            FriendProfile.objects.get_or_create(owner= user1, friend = user2)
            FriendProfile.objects.get_or_create(owner= user2, friend = user1)
        return friend, created

    @classmethod
    def are_friends(cls, user_a, user_b):
        user1, user2 = sorted([user_a, user_b], key=lambda x: x.id)
        return cls.objects.filter(user1=user1, user2=user2).exists()

    @classmethod
    def delete_friends(cls, user_a, user_b):
        if not cls.are_friends(user_a, user_b):
            raise ValueError("Users are not friends")
        
        # 排序确保定位到唯一Friend关系
        user1, user2 = sorted([user_a, user_b], key=lambda x: x.id)
        try:
            friend = cls.objects.get(user1=user1, user2=user2)
        except cls.DoesNotExist:
            raise ValueError("Friend relationship does not exist")

        # 删除 FriendProfile 双向
        FriendProfile.objects.filter(owner=user1, friend=user2).delete()
        FriendProfile.objects.filter(owner=user2, friend=user1).delete()

        # 删除双方的 FriendRequest（无论谁是 sender 或 receiver）
        Friend_request.objects.filter(sender=user1, receiver=user2).delete()
        Friend_request.objects.filter(sender=user2, receiver=user1).delete()
        return True
    
class Tag(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tags")  # 让 Tag 归属于某个用户
    name = models.CharField(max_length=50)

    class Meta:
        unique_together = ('owner', 'name') 
        
class FriendProfile(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='me')
    friend = models.ForeignKey(User, on_delete=models.CASCADE, related_name='friend')
    remark = models.CharField(max_length=100, blank=True, null=True)  # 备注
    is_starred = models.BooleanField(default=False)  # 置顶
    tag = models.ManyToManyField(Tag, blank=True)  # 多对多关系，允许一个好友有多个标签
    # 甚至可以加标签、分组、聊天背景色等等
    class Meta:
        unique_together =('owner','friend')
    
class Friend_request(models.Model):
    STATUS_CHOICES = [
    ('ongoing', 'Ongoing'),
    ('accepted', 'Accepted'),
    ('rejected', 'Rejected'),
]
    id = models.BigAutoField(primary_key=True)
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sender")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="receiver")
    created_time = models.FloatField(default=utils_time.get_timestamp)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default= "ongoing")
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
        unique_together =('sender','receiver')

    @classmethod
    def auto_create(cls, **kwargs):
        try:
            request, _ = cls.objects.get_or_create(**kwargs)
            sender= request.sender
            receiver= request.receiver
            if sender.id == receiver.id:
                raise FriendRequestError("Can't add yourself")
            if Friend.are_friends(sender, receiver):
                raise FriendRequestError("Request already fulfilled")
            try:
                request2 = cls.objects.get(sender=receiver,receiver= sender)
                if request2.status == 'ongoing':
                    raise FriendRequestError("Just Approve")
            except cls.DoesNotExist:
                fill_finally = 0
            if request.status == "rejected":
                request.status = "ongoing"
                request.save()
            return request
        except cls.DoesNotExist:
            raise
    @classmethod
    def accept(cls,**kwargs):
        try:
            request = Friend_request.objects.get(**kwargs)
            sender = request.sender
            receiver= request.receiver
            if request.status== 'ongoing':
                request.status =  'accepted'
                request.save()
                Friend.make_friend(sender, receiver)
                return SUCCESS
            else:
                raise FriendRequestError("Wrong status of request")
        except cls.DoesNotExist:
            raise
    
    @classmethod
    def reject(cls,**kwargs):
        try:
            request = Friend_request.objects.get(**kwargs)
            sender = request.sender
            receiver= request.receiver
            if request.status == 'ongoing':
                request.status = 'rejected'
                request.save()
                return SUCCESS
            else:
                raise FriendRequestError('Wrong status of request')
        except cls.DoesNotExist:
            raise
    def __str__(self) -> str:
        return f"{self.sender} -> {self.receiver}"
