# Трекер полезных привычек (Habits)

Бэкенд-приложение на Django REST Framework для трекинга полезных и приятных привычек с автоматическими напоминаниями в
Telegram.

## Стек технологий

* **Backend:** Python 3.13, Django 6.0, Django REST Framework, SimpleJWT
* **База данных и брокер:** PostgreSQL 16, Redis 7
* **Фоновые задачи:** Celery, Celery Beat (`django-celery-beat`)
* **Веб-сервер и контейнеризация:** Gunicorn, Nginx, Docker, Docker Compose
* **CI/CD и качество кода:** GitHub Actions, Flake8, Coverage

## Быстрый старт через Docker Compose

### 1. Клонирование репозитория

git clone git@github.com:KsenyaChaykina/PythonCoursework5.git
cd PythonCoursework5

### 2. Настройка переменных окружения

Создайте файл `.env` в корне проекта на основе шаблона `.env_example` и заполните значения

### 3. Сборка и запуск контейнеров

docker compose build web
docker compose up -d --build

Будут запущены 6 изолированных сервисов:

* `db`
* `redis`
* `web`
* `celery`
* `celery-beat`
* `nginx`

### 4. Инициализация суперпользователя

Для создания администратора выполните:

docker compose exec web python manage.py csu

После запуска проект доступен по адресам:

* **Админ-панель:** `http://153.51.184/admin/`
* **Документация Swagger:** `http://153.51.184/swagger/`
* **Документация ReDoc:** `http://153.51.184/redoc/`


## CI/CD (GitHub Actions)

В проекте настроен автоматический пайплайн в `.github/workflows/ci-cd.yml`, который срабатывает при каждом `push`:

1. **Lint:** проверка стиля кода с помощью `flake8`.
2. **Test:** прогон юнит- и API-тестов.
3. **Build:** тестовая сборка Docker-образов.
4. **Deploy:** при прямом `push` в `main` или `develop` и успешном прохождении всех проверок выполняется автоматическое
   подключение по SSH к удалённому серверу, обновление кода и перезапуск контейнеров `docker compose up -d --build`.

### Необходимые секреты в GitHub (`Settings → Secrets and variables → Actions`)

* `SERVER_HOST` — IP-адрес удалённого сервера
* `SERVER_USER` — имя пользователя на сервере
* `PROJECT_PATH` — абсолютный путь к директории проекта на сервере
* `SSH_PRIVATE_KEY` — приватный SSH-ключ для доступа к серверу

---

## Основные эндпоинты API

| Метод                    | Эндпоинт           | Описание                                                                    |
|:-------------------------|:-------------------|:----------------------------------------------------------------------------|
| `POST`                   | `/users/register/` | Регистрация нового пользователя (`email`, `password`, `chat_id`)            |
| `POST`                   | `/users/login/`    | Получение JWT-токенов (`access` и `refresh`)                                |
| `GET`, `POST`            | `/habits/`         | Список привычек текущего пользователя (пагинация по 5 шт.) и создание новой |
| `GET`, `PATCH`, `DELETE` | `/habits/{id}/`    | Просмотр, редактирование и удаление собственной привычки                    |
| `GET`                    | `/habits/public/`  | Просмотр списка публичных привычек всех пользователей                       |