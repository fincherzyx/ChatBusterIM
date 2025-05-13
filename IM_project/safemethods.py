from asyncio import sleep
from user.models import *
from chat.models import *
from utils.utils_constant import *
from utils.utils_time import get_timestamp
from utils.utils_exception import *
from utils.utils_jwt import check_jwt_token
from functools import wraps
from django.db import transaction
import json


class UserManager:
    @staticmethod
    def get_by_jwt(req):
        token = req.headers.get("Authorization")
        if not token:
            raise UserError.throw(1005)
        # Check the token
        user_data = check_jwt_token(token[7:])
        if user_data is None:
            raise UserError.throw(1005)
        try:
            user = UserManager.get(name=user_data['username'])
        except:
            raise UserError.throw(1005)
        return user
    @staticmethod
    def get(**kwargs):
        try:
            user = User.objects.get(**kwargs)
        except User.DoesNotExist:
            raise UserError.throw(1001)
        if user.name == ANONYMOUS_USERNAME:
            raise UserError.throw(1003)
        return user
    @staticmethod
    def filter(**kwargs):
        try:
            userlist =  User.objects.filter(**kwargs).exclude(name=ANONYMOUS_USERNAME)
            return userlist
        except:
            raise UserError.throw(1000)
    @staticmethod
    def create(**kwargs):
        if kwargs.get('name') != ANONYMOUS_USERNAME:
            user = User.objects.create(**kwargs)
            return user
        else:
            raise UserError.throw(1002)
    @staticmethod
    def get_anonymous_user():
        try:
            return User.objects.get(name=ANONYMOUS_USERNAME)
        except User.DoesNotExist:
            # 如果不存在，则创建一个匿名用户
            return User.objects.create(name= ANONYMOUS_USERNAME, password="")
    @staticmethod
    def abandon(user):
        try:
            # 1. 删除该用户的好友请求记录（双向）
            Friend_request.objects.filter(sender=user).delete()
            Friend_request.objects.filter(receiver=user).delete()
            
            # 2. 删除该用户的标签
            Tag.objects.filter(owner=user).delete()
            
            # 3. 删除与该用户相关的好友关系
            # 获取该用户的所有好友关系
            user1_friends = Friend.objects.filter(user1=user)
            user2_friends = Friend.objects.filter(user2=user)
            
            # 删除相关的好友资料
            FriendProfile.objects.filter(owner=user).delete()
            FriendProfile.objects.filter(friend=user).delete()
            
            # 删除好友关系
            user1_friends.delete()
            user2_friends.delete()
            
            # 4. 处理聊天相关数据
            # 获取用户参与的所有聊天
            participant_records = ChatParticipant.objects.filter(user=user)
            for participant in participant_records:
                chat = participant.chat
                if chat.chat_type == 'private':
                    # 私聊直接标记为已解散
                    chat.dismissed = True
                    chat.save()
                elif chat.chat_type == 'group':
                    # 如果是群主，解散群聊
                    try:
                        group_info = GroupInfo.objects.get(chat=chat)
                        if group_info.owner == user:
                            participant.delete()
                            chat.dismissed = True
                            chat.save()
                        else:
                            # 如果不是群主，删除用户在群聊中的参与记录
                            participant.delete()
                    except GroupInfo.DoesNotExist:
                        pass
            
            # 5. 删除用户的消息状态记录
            UserMessageStatus.objects.filter(user=user).delete()
            
            # 7. 最后，将用户转换为匿名用户
            user.name = ANONYMOUS_USERNAME
            user.password = ""
            user.email = ""
            user.avatar = "avatar/default.png"
            user.save()
            
            return True
        except Exception as e:
            print(f"Error in abandon user: {str(e)}")
            return False
    
class FriendManager:
    @staticmethod
    def make_friends(user_a, user_b):
        if user_a == user_b:
            raise FriendError.throw(2001)
        
        # 排序确保唯一性（user1.id < user2.id）
        user1, user2 = sorted([user_a, user_b], key=lambda x: x.id)
        
        # 创建或返回已存在的好友关系
        friend, created = Friend.objects.get_or_create(user1=user1, user2=user2)
        if created:
            FriendProfile.objects.get_or_create(owner= user1, friend = user2)
            FriendProfile.objects.get_or_create(owner= user2, friend = user1)
            chat, created = Chat.objects.get_or_create(name=f"{user1.id} & {user2.id}", chat_type= 'private')
            if not created:
                chat_participant1 = ChatParticipant.objects.get(chat=chat, user=user1)
                chat_participant2 = ChatParticipant.objects.get(chat=chat, user=user2)
                chat_participant1.joined_at = get_timestamp()
                chat_participant1.save()
                chat_participant2.joined_at = get_timestamp()
                chat_participant2.save()
                chat.dismissed = False
                chat.save()
                from channels.layers import get_channel_layer
                from asgiref.sync import async_to_sync
                channel_name = cache.get(f"user_channel_{user1.id}")
                if channel_name:
                    channel_layer = get_channel_layer()
                    async_to_sync(channel_layer.send)(channel_name, {
                        "type": "join_chat_group",  # 对应 consumer 中的 handler 名
                        "chat_id": str(chat.id)
                    })
                channel_name = cache.get(f"user_channel_{user2.id}")
                if channel_name:
                    channel_layer = get_channel_layer()
                    async_to_sync(channel_layer.send)(channel_name, {
                        "type": "join_chat_group",  # 对应 consumer 中的 handler 名
                        "chat_id": str(chat.id)
                    })

            else:
                ChatManager.user_new_to_chat(user=user1, chat=chat)
                ChatManager.user_new_to_chat(user=user2, chat=chat)
        else:
            raise FriendError.throw(2002)
        return friend, created
    @staticmethod
    def are_friends(user_a, user_b):
        user1, user2 = sorted([user_a, user_b], key=lambda x: x.id)
        return Friend.objects.filter(user1=user1, user2=user2).exists()
    @classmethod
    def delete_friends(cls,user_a, user_b):
        if not cls.are_friends(user_a, user_b):
            raise FriendError.throw(2006)
        # 排序确保定位到唯一Friend关系
        user1, user2 = sorted([user_a, user_b], key=lambda x: x.id)
        chat = ChatManager.get(name = f"{user1.id} & {user2.id}", chat_type= 'private')
        chat.dismissed = True
        chat.save()
        Friend.objects.get(user1=user1, user2=user2).delete()
        # 删除 FriendProfile 双向
        FriendProfile.objects.filter(owner=user1, friend=user2).delete()
        FriendProfile.objects.filter(owner=user2, friend=user1).delete()
        # 删除双方的 FriendRequest（无论谁是 sender 或 receiver）
        Friend_request.objects.filter(sender=user1, receiver=user2).delete()
        Friend_request.objects.filter(sender=user2, receiver=user1).delete()
        # 删除聊天
        return True
    @staticmethod
    def send_request(**kwargs):
        try:
            request, _ = Friend_request.objects.get_or_create(**kwargs)
            sender= request.sender
            receiver= request.receiver
            if sender.id == receiver.id:
                raise FriendError.throw(2001)
            if FriendManager.are_friends(sender, receiver):
                raise FriendError.throw(2002)
            try:
                request2 = Friend_request.objects.get(sender=receiver,receiver= sender)
                if request2.status == 'ongoing':
                    raise FriendError.throw(2005)
            except Friend_request.DoesNotExist:
                pass # 继续执行
            if request.status == "rejected":
                request.status = "ongoing"
                request.save()
            return request
        except Exception as e:
            request.delete()
            raise e
    @staticmethod
    def accept_request(**kwargs):
        try:
            request = Friend_request.objects.get(**kwargs)
            sender = request.sender
            receiver= request.receiver
            if request.status== 'ongoing':
                request.status =  'accepted'
                request.save()
                FriendManager.make_friends(sender, receiver)
                return SUCCESS
            else:
                raise FriendError.throw(2005)
        except Friend_request.DoesNotExist:
            raise FriendError.throw(2004)
    
    @staticmethod
    def reject_request(**kwargs):
        try:
            request = Friend_request.objects.get(**kwargs)
            if request.status == 'ongoing':
                request.status = 'rejected'
                request.save()
                return SUCCESS
            else:
                raise FriendError.throw(2005)
        except Friend_request.DoesNotExist:
            raise FriendError.throw(2004)
    @staticmethod
    def fetch_request(user):
        try:
            request_receive = Friend_request.objects.filter(receiver=user,status= "ongoing")
            request_send = Friend_request.objects.filter(sender= user,status = "ongoing")
            request_receive_closed = Friend_request.objects.filter(receiver=user,status__in=["accepted","rejected"])
            request_send_closed = Friend_request.objects.filter(sender=user,status__in=["rejected","accepted"])
            return {"receive":[fr.sender.serialize() for fr in request_receive],
                    "send":[fr.receiver.serialize() for fr in request_send],
                    "receive_closed":[{"user":fr.sender.serialize(),"status":fr.status}for fr in request_receive_closed],
                    "send_closed":[{"user":fr.sender.serialize(),"status":fr.status}for fr in request_send_closed],
                    }
        except:
            GeneralError.throw(5003)
    
    @staticmethod
    def set_tag(tag, userlist, action, user):
        if (len(tag) > 10) or (len(tag)<1):
            raise FriendError.throw(2007)
        if action not in ["create","update","remove","rename","delete"]:
            raise GeneralError.throw(5001)
        if action == "delete":
            thetag, created = Tag.objects.get_or_create(owner=user, name=tag)
            if created :
                thetag.delete()
                raise FriendError.throw(2009)
            thetag.delete()
            return
        if action == "rename":
            new_tag = userlist[0]
            try:
                if new_tag == tag:
                    return
                existing_tag= Tag.objects.get(owner=user, name=new_tag)
                if existing_tag:
                    raise FriendError.throw(2008)
            except Tag.DoesNotExist:
                pass
            if (len(new_tag) > 10) or (len(new_tag)<1):
                raise FriendError.throw(2007)
            thetag, created = Tag.objects.get_or_create(owner=user, name=tag)
            if created :
                thetag.delete()
                raise FriendError.throw(2009)
            thetag.name = new_tag
            thetag.save()
            return
        users = []
        for username in userlist:
            tag_user = UserManager.get(name=username)
            if not FriendManager.are_friends(tag_user,user):
                raise FriendError.throw(2006)
            users.append(tag_user)
        if action == "create":
            thetag, created = Tag.objects.get_or_create(owner=user, name=tag)
            if not created :
                raise FriendError.throw(2008)
            for tag_user in users:
                profile = FriendProfile.objects.get(owner=user, friend=tag_user)
                profile.tag.add(Tag.objects.get(owner=user, name=tag))
                profile.save()
            return
        if action == "update":
            thetag, created = Tag.objects.get_or_create(owner=user, name=tag)
            if created :
                thetag.delete()
                raise FriendError.throw(2009)
            for tag_user in users:
                profile = FriendProfile.objects.get(owner=user, friend=tag_user)
                profile.tag.add(thetag)
                profile.save()
            return
        if action == "remove":
            thetag, created = Tag.objects.get_or_create(owner=user, name=tag)
            if created :
                thetag.delete()
                raise FriendError.throw(2009)
            for tag_user in users:
                profile = FriendProfile.objects.get(owner=user, friend=tag_user)
                profile.tag.remove(thetag)
                profile.save()
            return

class ChatManager:
    @staticmethod
    def get(**kwargs):
        try:
            chat = Chat.objects.get(**kwargs)
        except Chat.DoesNotExist:
            raise ChatError.throw(3009)
        return chat
    @staticmethod
    def user_new_to_chat(chat,user,**kwargs): #新加入群聊。在Chat创建时统一调用，创建Chatparticipant并加入websocket频道
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        ChatParticipant.objects.create(chat=chat,user=user,**kwargs)
        print("on_sending_join_chat!!",chat.name,user.name)
        try:
            channel_name = cache.get(f"user_channel_{user.id}")
            print(user.id,channel_name) 
            if channel_name:
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.send)(channel_name, {
                    "type": "join_chat_group",  # 对应 consumer 中的 handler 名
                    "chat_id": str(chat.id)
                })
        except:
            print("Error!!!!!!!!")
        return

    @staticmethod
    def get_friend_chat(user1, user2):
        if FriendManager.are_friends(user1, user2):
            user1, user2 = sorted([user1, user2], key=lambda x: x.id)
            try:
                chat = Chat.objects.get(name=f"{user1.id} & {user2.id}", chat_type='private')
            except Chat.DoesNotExist:
                raise ChatError.throw(3009)
        else:
            raise FriendError.throw(2006)
        return chat
    @staticmethod
    def get_message(**kwargs):
        try:
            message = Message.objects.get(**kwargs)
        except:
            raise ChatError.throw(3003)
        return message
    @staticmethod
    def get_user_message_status(**kwargs):
        try:
            message = UserMessageStatus.objects.get(**kwargs)
        except UserMessageStatus.DoesNotExist:
            raise ChatError.throw(3010)
        if message.visible_or_not == False:
            raise ChatError.throw(3010)
        return message
    @staticmethod
    def user_in_chat(user, chat):
        try:
            _ = ChatParticipant.objects.get(user=user, chat=chat)
            return _
        except ChatParticipant.DoesNotExist:
            raise ChatError.throw(3001)
    @staticmethod
    def message_in_chat(chat, message):
        if message.chat != chat:
            raise ChatError.throw(3010)
        return True
    @staticmethod
    def check_group_validity(chat):
        if chat.chat_type != 'group':
            raise ChatError.throw(3002)
        if chat.dismissed:
            raise ChatError.throw(3011)
        return True
    @staticmethod
    def get_group_notice(chat):
        if chat.chat_type != "group":
            raise ChatError.throw(3002)
        Notices = Message.objects.filter(chat=chat, msg_type='notice')
        data = [notice.serialize() for notice in Notices]
        return data
    
    @staticmethod
    def get_unreads(chat,user):
        ChatManager.user_in_chat(chat=chat,user=user)
        unreads=UserMessageStatus.objects.filter(
            user=user,
            message__chat=chat,
            read_or_not=False
        ).count()
        return unreads
    @staticmethod
    def get_read_and_unread_users(message,user):
        chat = message.chat
        ChatManager.user_in_chat(chat=chat,user=user) 
        read_users = User.objects.filter(
            id__in=UserMessageStatus.objects.filter(
                message=message,
                read_or_not=True
            ).values_list('user', flat=True)
        )

        unread_users = User.objects.filter(
            id__in=UserMessageStatus.objects.filter(
                message=message,
                read_or_not=False
            ).values_list('user', flat=True)
        )
        return read_users,unread_users
    
    @staticmethod
    def clear_unreads(chat,user):
        ChatManager.user_in_chat(chat=chat,user=user)
        unreads=UserMessageStatus.objects.filter(
            user=user,
            message__chat=chat,
            read_or_not=False
        )
        for unread in unreads:
            unread.read_or_not = True
            unread.save()            
        return None
    @staticmethod
    def get_user_chat_profile(user,chat):
        participant = ChatParticipant.objects.get(user=user,chat=chat)
        chat_status = participant.serialize()
        chat = participant.chat
        chat_message = ChatManager.load_chat_context(user=user, chat=chat, time=get_timestamp(), direction='upwards')
        chat_status['message'] = chat_message
        chat_status['chat_type']= chat.chat_type
        if chat.chat_type == "private":
            another_users = ChatParticipant.objects.filter(chat=chat).exclude(user= user)
            for another_user in another_users:
                chat_status['avatar']= another_user.user.avatar.url
                chat_status['name']= another_user.user.name
        else:
            groupinfos = GroupInfo.objects.filter(chat = chat)
            for groupinfo in groupinfos:
                chat_status['avatar']= groupinfo.avatar.url
                chat_status['name'] = groupinfo.name
        chat_status['unreads']= ChatManager.get_unreads(chat=chat, user=user)    
        return chat_status

    @staticmethod
    def fetch_all_chat(user):
        chat_participants = ChatParticipant.objects.filter(user=user)
        data=[]
        for participant in chat_participants:
            # chat_status = participant.serialize()
            # chat = participant.chat
            # chat_message = ChatManager.load_chat_context(user=user, chat=chat, time=get_timestamp(), direction='upwards')
            # chat_status['message'] = chat_message
            # chat_status['chat_type']= chat.chat_type
            # if chat.chat_type == "private":
            #     another_users = ChatParticipant.objects.filter(chat=chat).exclude(user= user)
            #     for another_user in another_users:
            #         chat_status['avatar']= another_user.user.avatar.url
            #         chat_status['name']= another_user.user.name
            # else:
            #     groupinfos = GroupInfo.objects.filter(chat = chat)
            #     for groupinfo in groupinfos:
            #         chat_status['avatar']= groupinfo.avatar.url
            #         chat_status['name'] = groupinfo.name
            # chat_status['unreads']= ChatManager.get_unreads(chat=chat, user=user)
            chat_status= ChatManager.get_user_chat_profile(user= participant.user, chat= participant.chat)
            data.append(chat_status)

        return data
    @staticmethod
    def create_message(sender, chat, content=None, file=None, msg_type='text', reply_to=None,created_time=None):
        profile = ChatManager.user_in_chat(user=sender, chat=chat)#确保用户在聊天中
        if msg_type == "notice" or msg_type == "approval":
            ChatManager.check_group_validity(chat)
            if profile.is_admin == MEMBER:
                raise ChatError.throw(3006)
        if msg_type == "invitation":
            ChatManager.check_group_validity(chat)
            invitee = UserManager.get(name= content)
            try:
                ChatManager.user_in_chat(user=invitee,chat=chat)
                raise ChatError.throw(3012)
            except ChatError as e:
                if e.code == 3012:
                    raise

        if chat.dismissed:
            raise ChatError.throw(3011)
        if reply_to is not None:
            replied_message = ChatManager.get_message(id=reply_to)
            ChatManager.message_in_chat(chat=chat, message=replied_message)
        if msg_type == "approval":
            if reply_to == None:
                raise ChatError.throw(3004)
            if replied_message.msg_type !="invitation":
                raise ChatError.throw(3004)
            invitee = UserManager.get(name= replied_message.content)
            try:
                ChatManager.user_in_chat(user=invitee,chat=chat)
                raise ChatError.throw(3012)
            except ChatError as e:
                if e.code == 3012:
                    raise
            ChatManager.user_new_to_chat(user=invitee,chat=chat)
            content= replied_message.content
        if created_time:
            message = Message(sender=sender, chat=chat, content=content, file=file, msg_type=msg_type,created_time=created_time)
        else :
            message = Message(sender=sender, chat=chat, content=content, file=file, msg_type=msg_type)
        message.save()
        if reply_to is not None:
            message.reply_to = replied_message
            message.save()
            replied_message.been_replied += 1
            replied_message.save()
        UserMessageStatus.objects.create(user=sender, message=message,read_or_not = True)  # 发送者的消息状态
        # 设定未读用户：除了 sender 以外的所有参与者
        participants = ChatParticipant.objects.filter(chat=chat).exclude(user=sender).values_list('user', flat=True)
        for participant in participants:
            user = UserManager.get(id=participant)
            UserMessageStatus.objects.create(user=user, message=message)
        return message
    @staticmethod
    def delete_message(user, message):
        user_settings = ChatManager.get_user_message_status(user=user, message= message)
        user_settings.visible_or_not = False
        user_settings.save()
    @staticmethod
    def full_serialize_message(message,user):
        try:
            read_users, unread_users = ChatManager.get_read_and_unread_users(message=message, user=user)
            read_users = [read_user.serialize() for read_user in read_users]
            unread_users = [unread_user.serialize() for unread_user in unread_users]
            message_serialized = message.serialize()|{"read_users": read_users, "unread_users": unread_users}
        except ChatError:
            raise
        return message_serialized
    @staticmethod
    def filter_message_for_user(user, chat,order_by = None,**kwargs):
        ChatManager.user_in_chat(user=user, chat=chat)#确保用户在聊天中
        messages = Message.objects.filter(chat=chat,**kwargs).order_by(order_by) if order_by else Message.objects.filter(**kwargs)
        data=[]
        for message in messages:
            try:
                ChatManager.get_user_message_status(user=user, message=message)
                message_serialized=ChatManager.full_serialize_message(message=message,user=user)
                # read_users, unread_users = ChatManager.get_read_and_unread_users(message=message, user=user)
                # read_users = [read_user.serialize() for read_user in read_users]
                # unread_users = [unread_user.serialize() for unread_user in unread_users]
                # message_serialized = message.serialize()|{"read_users": read_users, "unread_users": unread_users}
            except ChatError:
                continue
            data.append(message_serialized)
        return data
    @staticmethod
    def set_chatstatus(user, chat, mute = None, pinned = None, nickname = None):
        status = ChatManager.user_in_chat(user=user, chat=chat)
        if mute is not None:
            status.mute = mute
        if pinned is not None:
            status.pinned = pinned
        if nickname is not None:
            status.nickname = nickname
        status.save()
    @staticmethod
    @transaction.atomic
    def create_group(owner, name, userlist=[], description=None):
        for user in userlist:
            if not FriendManager.are_friends(owner, user):
                raise FriendError.throw(2006)
        chat = Chat.objects.create(name=name, chat_type='group')
        info = GroupInfo.objects.create(chat=chat, name=name, owner=owner)
        if description is not None:
            info.description = description
            info.save()
        ChatManager.user_new_to_chat(user=owner, chat=chat, is_admin=OWNER)
        for user in userlist:
            ChatManager.user_new_to_chat(user=user, chat=chat)
        return chat

    @staticmethod
    def get_group_info(user, chat):
        ChatManager.user_in_chat(user=user, chat=chat)
        if chat.chat_type != "group":
            raise ChatError.throw(3002)
        group_info = GroupInfo.objects.get(chat=chat)
        data=group_info.serialize()
        participants = ChatParticipant.objects.filter(chat=chat)
        data['participants'] = [participant.user.serialize()|{"is_admin":participant.is_admin} for participant in participants]
        data["notices"]= ChatManager.get_group_notice(chat=chat)
        data["dismissed"]= chat.dismissed
        return data
    
    @staticmethod #get_chat_info不会包括群聊的参与者等信息，仅包括主要用于首页列表展示的基本信息
    def get_chat_info(user, chat):
        user_chat_data = ChatManager.user_in_chat(user=user, chat=chat)
        data = user_chat_data.serialize()
        data["dismissed"]= chat.dismissed
        return data
    @staticmethod
    def load_chat_context(user, chat, time, direction= "upwards"):
        ChatManager.user_in_chat(user=user, chat=chat)
        if direction == "upwards":
            data = ChatManager.filter_message_for_user(user=user, chat=chat, created_time__lt=time, order_by='-created_time')[:30]
            data.reverse()
        elif direction == "downwards":
            data = ChatManager.filter_message_for_user(user=user, chat=chat, created_time__gt=time, order_by='created_time')[:30]
        elif direction == "both": #lte则会包含当前消息msg
            data = ChatManager.filter_message_for_user(user=user, chat=chat, created_time__lte=time, order_by='-created_time')[:30]
            data.reverse()
            data += ChatManager.filter_message_for_user(user=user, chat=chat, created_time__gt=time, order_by='created_time')[:30]
            data.sort(key=lambda x: x['created_time']) #防止奇怪的排序错误
        else:
            raise ChatError.throw(3008)
        return data
    @staticmethod
    def group_owner_handover(user, chat, new_owner):
        ChatManager.check_group_validity(chat)
        user1_settings= ChatManager.user_in_chat(user, chat)
        user2_settings= ChatManager.user_in_chat(new_owner, chat)
        ChatManager.user_in_chat(new_owner, chat)
        group_info = GroupInfo.objects.get(chat=chat)
        user1_settings.is_admin = ADMIN
        user2_settings.is_admin = OWNER
        user1_settings.save()
        user2_settings.save()
        if user.name != group_info.owner.name:
            raise ChatError.throw(3006)
        group_info.owner = new_owner
        group_info.save()
        return 
    @staticmethod
    def group_quit(user, chat):
        ChatManager.check_group_validity(chat)
        ChatManager.user_in_chat(user, chat)
        group_info = GroupInfo.objects.get(chat=chat)
        if user.name == group_info.owner.name:
            raise ChatError.throw(3007)
        ChatParticipant.objects.get(user=user, chat=chat).delete()
        return
    @staticmethod
    def group_remove_participant(user, chat, participant):
        ChatManager.check_group_validity(chat)
        profile1 = ChatManager.user_in_chat(user, chat)
        profile2 = ChatManager.user_in_chat(participant, chat)
        if profile1.is_admin <= profile2.is_admin:
            raise ChatError.throw(3006)
        ChatParticipant.objects.get(user=participant, chat=chat).delete()
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        channel_name = cache.get(f"user_channel_{participant.id}")
        if channel_name:
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_discard)(f"chat_{chat.id}", channel_name)
        return
    @staticmethod
    def group_set_admin(user, chat, participant_list, action):
        if action not in ['add', 'remove']:
            raise GeneralError.throw(5001)
        ChatManager.check_group_validity(chat)
        profile1 = ChatManager.user_in_chat(user, chat)
        if profile1.is_admin != OWNER:
            raise ChatError.throw(3006)
        profile2=[]
        for participant in participant_list:
            profile2.append(ChatManager.user_in_chat(participant, chat))
        if action == 'add':
            for profile in profile2:
                profile.is_admin = max(profile.is_admin, ADMIN)
                profile.save()
        elif action == 'remove':
            for profile in profile2:
                if profile.is_admin == OWNER:
                    raise ChatError.throw(3006)
                profile.is_admin = MEMBER
                profile.save()
        return  
    @staticmethod
    def group_dismiss(user, chat):
        ChatManager.check_group_validity(chat)
        group_info = GroupInfo.objects.get(chat=chat)
        if user.name != group_info.owner.name:
            raise ChatError.throw(3006)
        chat.dismissed = True
        chat.save()
        return


    