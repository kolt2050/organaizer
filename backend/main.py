"""
Главный файл приложения Organaizer.
FastAPI backend для управления органайзером.
"""
import os
import logging
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.database import engine, Base, YANDEX_DISK_ENABLED
from backend.routers import sheets, buttons, commands
from backend.schemas import VersionResponse

# ==================== Настройка версии ====================
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
APP_NAME = "Organaizer"
BUILD_DATE = datetime.now().strftime("%Y-%m-%d")

# ==================== Настройка логирования ====================
# Создание директории для логов
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# Настройка конфигурации логирования
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        # Обработчик для файла
        logging.FileHandler(
            filename=log_dir / "app.log",
            encoding="utf-8",
            mode="a"
        ),
        # Обработчик для консоли
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
logger.info(f"Запуск приложения {APP_NAME} версии {APP_VERSION}")

# ==================== Создание таблиц БД ====================
# Создание всех таблиц в базе данных
Base.metadata.create_all(bind=engine)
logger.info("Таблицы базы данных созданы")

# ==================== Создание приложения FastAPI ====================
app = FastAPI(
    title=APP_NAME,
    description="Веб-органайзер с возможностью создания листов и кнопок",
    version=APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# ==================== Настройка CORS ====================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене ограничить доступ
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Подключение роутеров ====================
app.include_router(sheets.router)
app.include_router(buttons.router)
app.include_router(commands.router)


# ==================== API для версии ====================
@app.get("/api/version", response_model=VersionResponse, tags=["info"])
def get_version():
    """
    Получить информацию о версии приложения.
    
    Returns:
        VersionResponse: Информация о версии
    """
    logger.info("Запрос версии приложения")
    return VersionResponse(
        version=APP_VERSION,
        name=APP_NAME,
        build_date=BUILD_DATE
    )


# ==================== Статические файлы и фронтенд ====================
# Монтирование статических файлов
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/")
def read_root():
    """
    Главная страница - возвращает frontend.
    
    Returns:
        FileResponse: HTML страница органайзера
    """
    logger.info("Запрос главной страницы")
    return FileResponse("frontend/index.html")


# ==================== Health check ====================
@app.get("/api/health", tags=["info"])
def health_check():
    """
    Проверка состояния приложения.
    
    Returns:
        dict: Статус приложения
    """
    return {"status": "healthy", "version": APP_VERSION}


# ==================== События запуска и остановки ====================
@app.on_event("startup")
async def startup_event():
    """Событие при запуске приложения."""
    logger.info(f"Приложение {APP_NAME} запущено")
    logger.info(f"Версия: {APP_VERSION}, Дата сборки: {BUILD_DATE}")
    
    # Запуск синхронизации с Яндекс Диском
    if YANDEX_DISK_ENABLED:
        try:
            from backend.yandex_disk import start_background_sync
            start_background_sync()
            logger.info("Синхронизация с Яндекс Диском включена")
        except Exception as e:
            logger.error(f"Не удалось запустить синхронизацию с Яндекс Диском: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Событие при остановке приложения."""
    logger.info(f"Приложение {APP_NAME} остановлено")
