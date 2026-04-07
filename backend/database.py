"""
Модуль подключения к базе данных SQLite.
Поддерживает локальную БД и синхронизацию с Яндекс Диском.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Проверяем, включён ли Яндекс Диск
YANDEX_DISK_ENABLED = os.getenv("YANDEX_DISK_ENABLED", "false").lower() == "true"

if YANDEX_DISK_ENABLED:
    from backend.yandex_disk import get_db_path, LOCAL_DB_PATH
    DATABASE_URL = get_db_path()
else:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/organaizer.db")

# Создание движка SQLAlchemy
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # Необходимо для SQLite
)

# Создание сессии
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()


def get_db():
    """
    Генератор для получения сессии базы данных.
    Используется в зависимостях FastAPI.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
