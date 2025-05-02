from utils import utils_time
from django.db import models
from utils.utils_request import return_field
from user.models import User 

from utils.utils_require import MAX_CHAR_LENGTH
from utils.utils_time import get_timestamp
from utils.utils_constant import * 

import uuid


# 群聊 or 私聊会话
class Chat(models.Model):
    CHAT_TYPE = (
        ('private', 'Private Chat'),
        ('group', 'Group Chat'),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=MAX_CHAR_LENGTH, blank=True, null=True)  # 群聊名称
    chat_type = models.CharField(max_length=10, choices=CHAT_TYPE, default='private')
    created_time = models.FloatField(default=utils_time.get_timestamp())
    dismissed = models.BooleanField(default=False)  # 是否已解散

    def __str__(self):
        return f"{self.chat_type} - {self.id}"

class ChatParticipant(models.Model):
    class AdminLevel(models.IntegerChoices):
        MEMBER = 0, 'Member'
        ADMIN = 1, 'Admin'
        OWNER = 2, 'Owner'
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True)
    joined_at = models.FloatField(default=utils_time.get_timestamp())  # 加入时间
    is_admin = models.IntegerField(choices = AdminLevel.choices, default=MEMBER)  # 是否管理员
    nickname = models.CharField(max_length=50, null = True, blank = True)  # 群内备注
    pinned = models.BooleanField(default=False)           # 置顶
    mute = models.BooleanField(default=False)             # 消息免打扰
    unread_count = models.IntegerField(default=0) 
    class Meta:
        unique_together = ('user', 'chat')
    
    def serialize(self):
        return {
            "chat_id": str(self.chat.id),
            "name": self.chat.name,
            "nickname": self.nickname,
            "joined_at": self.joined_at,
            "is_admin": self.is_admin,
            "pinned": self.pinned,
            "mute": self.mute,
            "dismissed": self.chat.dismissed,
        }

    #统计未读消息数
    def count_unreads(self):
        self.unread_count = Message.objects.filter(chat=self.chat, unread_users=self.user).count()
        self.save()
        return self.unread_count 
    def __str__(self):
        return f"Status of {self.user.name} in chat {self.chat.id}"
    
class Message(models.Model):
    MESSAGE_TYPE = (
        ('text', 'Text'),
        ('image', 'Image'),
        ('audio', 'Audio'),
        ('video', 'Video'),
        ('emoji', 'Emoji'),
        ('notice', 'Notice'),
        ('invitation',"Invitation"),
        ('approval',"Approval"),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    content = models.TextField(blank=True, null=True)  # 文字内容
    file = models.FileField(upload_to='uploads/', blank=True, null=True)  # 图片/音频/视频文件
    msg_type = models.CharField(max_length=10, choices=MESSAGE_TYPE, default='text')
    created_time = models.FloatField(default=utils_time.get_timestamp)
    reply_to = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)  # 支持消息回复
    been_replied = models.IntegerField(default=0)
    # unread_users = models.ManyToManyField(User, related_name='unread_messages', blank=True)  # 未读用户

    class Meta:
        ordering = ['created_time']
        unique_together = ('sender', 'chat', 'created_time')
        indexes = [
            models.Index(fields=['sender', 'chat']),
            models.Index(fields=['chat']),
        ]
     
    def serialize(self):
        return {
            "id": str(self.id),
            "sender": self.sender.serialize(),
            "chat": str(self.chat.id),
            "content": self.content,
            "file": self.file.url if self.file else None,
            "msg_type": self.msg_type,
            "created_time": self.created_time,
            "reply_to": str(self.reply_to.id) if self.reply_to else None,
        }
    # @classmethod
    # def create(cls, sender, chat, content=None, file=None, msg_type='text', reply_to=None):
    #     # 先创建消息对象
    #     message = cls(sender=sender, chat=chat, content=content, file=file, msg_type=msg_type, reply_to=reply_to)
    #     message.save()
    #     UserMessageStatus.objects.create(user=sender, message=message,read_or_not = True)  # 发送者的消息状态
    #     # 设定未读用户：除了 sender 以外的所有参与者
    #     participants = ChatParticipant.objects.filter(chat=chat).exclude(user=sender).values_list('user', flat=True)
    #     for participant in participants:
    #         UserMessageStatus.objects.create(user=participant, message=message)
    #     return message

    def __str__(self):
        return f"{self.sender.name}: {self.content[:20]}"
class UserMessageStatus(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_status')
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='user_status')
    read_or_not = models.BooleanField(default=False)  # 是否已读
    visible_or_not = models.BooleanField(default=True)  # 是否可见
    class Meta:
        unique_together = ('user', 'message')

    def __str__(self):
        return f"Status of {self.user.name} for message {self.message.id}"

# 群聊额外信息（仅对 group 有用）
class GroupInfo(models.Model):
    chat = models.OneToOneField(Chat, on_delete=models.CASCADE, related_name='group_info')
    name = models.CharField(max_length=100)
    # avatar = models.ImageField(upload_to='group_avatars/', blank=True, null=True)
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='owned_groups')
    description = models.TextField(blank=True, null=True)
    avatar = models.ImageField(default = "group/avatar/default.png")

    def serialize(self):
        return {
            "chat_id": str(self.chat.id),
            "name": self.name,
            "owner": self.owner.serialize(),
            "description": self.description,
        }

    def __str__(self):
        return self.name



# # 用户的会话管理：置顶、免打扰、未读计数
# class UserChatStatus(models.Model):
#     user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_status')
#     chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='user_status')
#     pinned = models.BooleanField(default=False)           # 置顶
#     mute = models.BooleanField(default=False)             # 消息免打扰
#     unread_count = models.IntegerField(default=0)         # 未读消息数

#     class Meta:
#         unique_together = ('user', 'chat')

#     #统计未读消息数
#     def count_unreads(self):
#         self.unread_count = self.chat.messages.filter(unread_users=self.user).count()
#         self.save()
#         return self.unread_count

#     def __str__(self):
#         return f"Status of {self.user.username} in chat {self.chat.id}"
