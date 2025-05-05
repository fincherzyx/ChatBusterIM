from django.urls import path, include
import chat.views as views

urlpatterns=[
    path("msg/delete", views.delete_message),
    path("msg/select", views.select_message),
    path("chat/load", views.load_message),
    path("chat/set", views.set_chat),
    path("chat/info", views.get_chat_info),
    path("chat/clear_unread",views.unreads_clear),
    path("friend/chat",views.get_friend_chat),
    path("group/create", views.create_group),
    path("group/info", views.get_group_info),
    path("group/handover",views.group_owner_handover),
    path("group/quit",views.group_quit),
    path("group/admin",views.group_set_admin),
    path("group/remove",views.group_remove_participant),
    path("group/dismiss",views.group_dismiss),
    path("upload", views.upload_file),
    path("msg/unread", views.get_message_read_status),
]