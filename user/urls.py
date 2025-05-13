from django.urls import path, include
import user.views as views

urlpatterns = [
    path("startup", views.startup),
    path("login", views.login),
    path("register", views.register),
    path("info", views.info),
    path("search", views.search),
    path("verify", views.verify),
    path("account", views.account),
    path("friend/list",views.friendlist),
    path("friend/delete",views.delete_friend),
    path("tag/set",views.init_tag),
    path("tag/get",views.get_tag),
    path("tag/list",views.get_tag_list),
    path("deregister",views.set_anonymous)
]

