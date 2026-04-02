FROM python:3.11-slim

WORKDIR /app

# Очистка кеша при установке
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --upgrade pip

# Копирование зависимостей
COPY requirements.txt .

# Установка зависимостей без кеша
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода приложения
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Создание директорий для логов и данных
RUN mkdir -p /app/logs /app/data

# Переменные окружения
ENV PYTHONUNBUFFERED=1
ENV LOG_LEVEL=INFO

# Порт приложения
EXPOSE 8000

# Запуск приложения
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
