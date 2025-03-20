# TODO Start: [Student] Complete Dockerfile

FROM python:3.11

ENV DEPLOY=1

WORKDIR /app

COPY . /app

RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt


EXPOSE 80

RUN chmod +x start.sh

CMD ["sh","-c","./start.sh"]
# TODO End: [Student] Complete Dockerfile
