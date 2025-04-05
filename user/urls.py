from django.urls import path, include
import user.views as views

urlpatterns = [
    path("startup", views.startup),
    path("login", views.login),
    path("register", views.register),
    path("logout", views.logout),
    path("info", views.info),
    path("search", views.search),
    path("verify", views.verify),
    path("account", views.account),
    path("friend/list",views.friendlist),
    path("tag/init",views.init_tag),
    path("tag/get",views.get_tag),
]

