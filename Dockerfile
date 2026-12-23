#Базовый образ
FROM python:3.13-slim

#ENV файл
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

#Рабочая директория
WORKDIR /app

#Установка сист. библиотеки Linux для PostgresQL
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

#Установка Poetry
RUN pip install --no-cache-dir poetry

#Копия файла с зависимостями
COPY pyproject.toml poetry.lock* ./

#Установка зависимостей проекта
RUN poetry install --only main --no-root

#Копия всего кода в /app
COPY . .
