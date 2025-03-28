#!/bin/sh
python3 manage.py makemigrations user
python3 manage.py migrate

# TODO Start: [Student] Run with uWSGI instead
#python3 manage.py runserver 80
uwsgi --module=IM_project.wsgi:application \
      --env DJANGO_SETTINGS_MODULE=IM_project.settings \
      --master \
      --http=0.0.0.0:80 \
      --processes=5 \
      --harakiri=20 \
      --max-requests=5000 \
      --vacuum &


# 启动 Daphne 处理 WebSocket 请求
daphne -b 0.0.0.0 -p 8000 IM_project.asgi:application
# TODO End: [Student] Run with uWSGI instead
