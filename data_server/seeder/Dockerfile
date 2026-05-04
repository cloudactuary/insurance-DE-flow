FROM python:3.12-trixie

RUN apt update && apt upgrade -y

WORKDIR /app

RUN --mount=type=bind,source=./src,target=/tmp/app,readonly=true \
    python3 -m venv venv \
    && /app/venv/bin/python3 -m pip install --no-cache-dir -U pip wheel setuptools \
    && /app/venv/bin/pip install -r /tmp/app/requirements.prod.txt --no-cache-dir

ENV PATH="/app/venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

RUN --mount=type=bind,source=./src,target=/tmp/app,readonly=true \
    cp /tmp/app/seeder.py /app/seeder.py \
    && cp /tmp/app/.env.prod /app/.env




COPY ./src/seeder.py /app/seeder.py


CMD ["python3", "./seeder.py"]
