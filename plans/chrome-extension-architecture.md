# Архитектура Chrome Расширения Organaizer

## Обзор

Создание автономного Chrome расширения, которое объединяет бэкенд и фронтенд в единое целое, с использованием IndexedDB для хранения данных и возможностью экспорта/импорта БД.

## Структура Расширения

```
chrome-extension/
├── manifest.json           # Конфигурация расширения (Manifest V3)
├── icons/
│   ├── icon16.png
│   ├── icon48.png
│   └── icon128.png
├── background/
│   └── service-worker.js   # Фоновый сервис-воркер
├── popup/
│   ├── popup.html          # Всплывающее окно
│   ├── popup.js            # Логика всплывающего окна
│   └── popup.css           # Стили всплывающего окна
├── newtab/
│   ├── newtab.html         # Страница новой вкладки
│   ├── newtab.js           # Логика новой вкладки
│   └── newtab.css          # Стили новой вкладки
├── lib/
│   ├── database.js         # Работа с IndexedDB
│   ├── backend.js          # Бизнес-логика (аналог бэкенда)
│   └── export-import.js    # Функции экспорта/импорта
├── ui/
│   ├── index.html          # Основной интерфейс
│   ├── app.js              # Логика интерфейса
│   └── style.css           # Стили интерфейса
└── content/
    └── content.js          # Скрипт для взаимодействия со страницами
```

## Технические Решения

### 1. Хранение Данных - IndexedDB

**Преимущества:**
- Работает в браузере без сервера
- Поддерживает большие объемы данных
- Асинхронный API
- Структурированное хранение

**Схема БД:**
```javascript
const DBConfig = {
    name: 'OrganaizerDB',
    version: 1,
    stores: [
        {
            name: 'sheets',
            keyPath: 'id',
            autoIncrement: true,
            indexes: [
                { name: 'name', keyPath: 'name' }
            ]
        },
        {
            name: 'buttons',
            keyPath: 'id',
            autoIncrement: true,
            indexes: [
                { name: 'sheetId', keyPath: 'sheet_id' }
            ]
        }
    ]
};
```

### 2. Backend Logic - JavaScript Классы

**Перенос логики из Python в JavaScript:**

```javascript
// lib/backend.js
class SheetManager {
    async getAll() { /* ... */ }
    async getById(id) { /* ... */ }
    async create(data) { /* ... */ }
    async update(id, data) { /* ... */ }
    async delete(id) { /* ... */ }
}

class ButtonManager {
    async getAll() { /* ... */ }
    async getById(id) { /* ... */ }
    async create(data) { /* ... */ }
    async update(id, data) { /* ... */ }
    async delete(id) { /* ... */ }
    async getBySheet(sheetId) { /* ... */ }
}
```

### 3. Экспорт/Импорт БД

**Экспорт:**
```javascript
async function exportDatabase() {
    const sheets = await sheetManager.getAll();
    const buttons = await buttonManager.getAll();
    
    const exportData = {
        version: '1.0',
        exportDate: new Date().toISOString(),
        sheets: sheets,
        buttons: buttons
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], 
                         { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    
    // Скачивание файла
    const a = document.createElement('a');
    a.href = url;
    a.download = `organaizer-backup-${Date.now()}.json`;
    a.click();
    
    URL.revokeObjectURL(url);
}
```

**Импорт:**
```javascript
async function importDatabase(jsonData) {
    // Очистка текущей БД
    await clearAllData();
    
    // Импорт листов
    for (const sheet of jsonData.sheets) {
        await sheetManager.create(sheet);
    }
    
    // Импорт кнопок
    for (const button of jsonData.buttons) {
        await buttonManager.create(button);
    }
    
    return true;
}
```

### 4. Manifest V3 Конфигурация

```json
{
    "manifest_version": 3,
    "name": "Organaizer",
    "version": "1.1.0",
    "description": "Персональный органайзер с кнопками быстрого доступа",
    "icons": {
        "16": "icons/icon16.png",
        "48": "icons/icon48.png",
        "128": "icons/icon128.png"
    },
    "action": {
        "default_popup": "popup/popup.html",
        "default_icon": {
            "16": "icons/icon16.png",
            "48": "icons/icon48.png",
            "128": "icons/icon128.png"
        }
    },
    "background": {
        "service_worker": "background/service-worker.js"
    },
    "permissions": [
        "tabs",
        "storage",
        "unlimitedStorage"
    ],
    "chrome_url_overrides": {
        "newtab": "newtab/newtab.html"
    },
    "content_security_policy": {
        "extension_pages": "script-src 'self'; object-src 'self'"
    }
}
```

### 5. Взаимодействие Компонентов

```mermaid
graph TB
    A[Иконка расширения] -->|Клик| B[Popup]
    B -->|Кнопка Открыть| C[Новая вкладка]
    C --> D[Основной UI]
    D --> E[Backend Logic]
    E --> F[IndexedDB]
    D --> G[Экспорт/Импорт]
    G --> H[JSON Файл]
    
    I[Service Worker] -->|Управление| B
    I -->|Управление| C
```

## Функционал

### Основная Страница (newtab.html)
- Полный интерфейс органайзера
- Управление листами и кнопками
- Редактирование элементов
- Темная/светлая тема
- Режим редактирования/просмотра

### Всплывающее Окно (popup.html)
- Быстрый доступ к последним листам
- Кнопка "Открыть органайзер"
- Статистика (количество листов/кнопок)
- Кнопки экспорта/импорта

### Фоновый Сервис (service-worker.js)
- Обработка клика по иконке
- Управление вкладками
- Резервное сохранение данных

## Миграция Данных

### Текущая Python БД → Chrome Extension
1. Экспорт из SQLite в JSON (существующий функционал)
2. Импорт JSON в IndexedDB через интерфейс расширения

### Совместимость
- Формат экспорта совместим с текущим Python бэкендом
- Возможность миграции туда и обратно

## Обновления и Версионирование

### Версия 1.1.0
- Автономное Chrome расширение
- IndexedDB вместо SQLite
- Экспорт/импорт БД
- Открытие в новой вкладке

### План на будущее
- Синхронизация между устройствами (Chrome Sync)
- Расширенные настройки кнопок
- Интеграция с системными командами
- Поддержка плагинов

## Безопасность

1. **Content Security Policy**: Запрет inline-скриптов
2. **Валидация данных**: Проверка импортируемых данных
3. **Изоляция**: Каждая часть расширения работает в своем контексте
4. **Разрешения**: Минимально необходимые разрешения

## Тестирование

1. **Unit тесты**: Функции базы данных
2. **Integration тесты**: Взаимодействие компонентов
3. **E2E тесты**: Полный пользовательский сценарий
4. **Кросс-браузерность**: Тестирование в Chrome/Edge/Brave

## Документация

- README.md с инструкциями по установке
- Руководство пользователя
- API документация для разработчиков
- Changelog для отслеживания изменений