from django.urls import path, include
import chat.views as views

urlpatterns=[
    path("msg/delete", views.delete_message)
]