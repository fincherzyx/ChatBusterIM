# TODO Start: [Student] Complete Dockerfile

FROM python:3.11

ENV DEPLOY=1

RUN apt-get update && apt-get install -y nginx && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY . /app

RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["sh","start.sh"]
# TODO End: [Student] Complete Dockerfile
