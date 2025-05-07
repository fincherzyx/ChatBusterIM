#!/bin/sh
python3 manage.py makemigrations user chat
python3 manage.py migrate

cd ../var/log
mkdir daphne
touch daphne/access.log
cd ../../app

# TODO Start: [Student] Run with uWSGI instead
#python3 manage.py runserver 80
# uwsgi --module=IM_project.wsgi:application \
#       --env DJANGO_SETTINGS_MODULE=IM_project.settings \
#       --master \
#       --uwsgi-socket=127.0.0.1:8001 \
#       --processes=5 \
#       --harakiri=20 \
#       --max-requests=5000 \
#       --vacuum &


# 启动 Daphne 处理 WebSocket 请求
daphne -b 127.0.0.1 -p 8002 --verbosity 2 --access-log /var/log/daphne/access.log IM_project.asgi:application &

nginx -g 'daemon off;'