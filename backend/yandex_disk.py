"""
Модуль для работы с Яндекс Диском.
Синхронизация файла базы данных с облачным хранилищем.
"""
import os
import time
import threading
import logging
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

# ==================== Конфигурация ====================
YANDEX_DISK_ENABLED = os.getenv("YANDEX_DISK_ENABLED", "false").lower() == "true"
YANDEX_DISK_OAUTH_TOKEN = os.getenv("YANDEX_DISK_OAUTH_TOKEN", "")
YANDEX_DISK_DB_PATH = os.getenv("YANDEX_DISK_DB_PATH", "/DB/organaizer.json")

# Локальная копия БД
LOCAL_DB_DIR = Path("data")
LOCAL_DB_DIR.mkdir(exist_ok=True)
LOCAL_DB_PATH = LOCAL_DB_DIR / "yandex_organaizer.db"

# Интервал синхронизации (секунды)
SYNC_INTERVAL = int(os.getenv("YANDEX_SYNC_INTERVAL", "30"))

# ==================== API Яндекс Диска ====================
YANDEX_API_BASE = "https://cloud-api.yandex.net/v1/disk"

headers_api = {
    "Authorization": f"OAuth {YANDEX_DISK_OAUTH_TOKEN}"
}


def download_db_from_yandex() -> bool:
    """Скачать файл БД с Яндекс Диска."""
    if not YANDEX_DISK_ENABLED or not YANDEX_DISK_OAUTH_TOKEN:
        return False

    try:
        # Получаем ссылку для скачивания
        download_url = f"{YANDEX_API_BASE}/resources/download"
        params = {"path": YANDEX_DISK_DB_PATH}
        
        resp = requests.get(download_url, headers=headers_api, params=params)
        
        if resp.status_code == 404:
            logger.info("Файл БД не найден на Яндекс Диске — будет создан новый")
            return False
        
        if resp.status_code != 200:
            logger.error(f"Ошибка получения ссылки для скачивания: {resp.status_code} {resp.text}")
            return False
        
        download_link = resp.json()["href"]
        
        # Скачиваем файл
        file_resp = requests.get(download_link)
        if file_resp.status_code == 200:
            with open(LOCAL_DB_PATH, "wb") as f:
                f.write(file_resp.content)
            logger.info(f"База данных загружена с Яндекс Диска: {YANDEX_DISK_DB_PATH}")
            return True
        else:
            logger.error(f"Ошибка скачивания файла: {file_resp.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"Ошибка загрузки с Яндекс Диска: {e}")
        return False


def upload_db_to_yandex() -> bool:
    """Загрузить файл БД на Яндекс Диск."""
    if not YANDEX_DISK_ENABLED or not YANDEX_DISK_OAUTH_TOKEN:
        return False
    
    if not LOCAL_DB_PATH.exists():
        return False

    try:
        # Получаем ссылку для загрузки
        upload_url = f"{YANDEX_API_BASE}/resources/upload"
        params = {"path": YANDEX_DISK_DB_PATH, "overwrite": "true"}
        
        resp = requests.get(upload_url, headers=headers_api, params=params)
        
        if resp.status_code != 200:
            logger.error(f"Ошибка получения ссылки для загрузки: {resp.status_code} {resp.text}")
            return False
        
        upload_link = resp.json()["href"]
        
        # Загружаем файл
        with open(LOCAL_DB_PATH, "rb") as f:
            file_resp = requests.put(upload_link, data=f)
        
        if file_resp.status_code in (200, 201, 202):
            logger.info(f"База данных сохранена на Яндекс Диск: {YANDEX_DISK_DB_PATH}")
            return True
        else:
            logger.error(f"Ошибка загрузки на Яндекс Диск: {file_resp.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"Ошибка загрузки на Яндекс Диск: {e}")
        return False


# ==================== Фоновая синхронизация ====================
_last_upload_time = 0
_sync_thread = None


def _sync_loop():
    """Фоновый цикл синхронизации."""
    global _last_upload_time
    while True:
        try:
            time.sleep(SYNC_INTERVAL)
            # Проверяем, изменился ли файл
            if LOCAL_DB_PATH.exists():
                mtime = os.path.getmtime(LOCAL_DB_PATH)
                if mtime > _last_upload_time:
                    upload_db_to_yandex()
                    _last_upload_time = mtime
        except Exception as e:
            logger.error(f"Ошибка в цикле синхронизации: {e}")


def start_background_sync():
    """Запустить фоновую синхронизацию с Яндекс Диском."""
    global _last_upload_time, _sync_thread
    
    if not YANDEX_DISK_ENABLED:
        logger.info("Яндекс Диск отключен")
        return False
    
    if not YANDEX_DISK_OAUTH_TOKEN:
        logger.warning("Яндекс Диск включен, но OAuth токен не указан")
        return False
    
    # Сначала пытаемся скачать БД
    downloaded = download_db_from_yandex()
    
    if downloaded:
        _last_upload_time = os.path.getmtime(LOCAL_DB_PATH)
    else:
        _last_upload_time = time.time()
    
    # Запускаем фоновый поток
    _sync_thread = threading.Thread(target=_sync_loop, daemon=True)
    _sync_thread.start()
    logger.info("Фоновая синхронизация с Яндекс Диском запущена")
    return True


def get_db_path() -> str:
    """Получить путь к локальной копии БД."""
    return f"sqlite:///{LOCAL_DB_PATH}"
