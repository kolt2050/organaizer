# Organaizer — Полная спецификация интерфейса и функционала

## 1. Структура HTML (index.html)

### 1.1 Header (верхняя панель)
- **Левая часть:**
  - `<h1 class="app-title">Organaizer</h1>` — заголовок приложения
  - `<span class="version-badge" id="versionBadge">v1.0.0</span>` — бейдж версии (загружается из API)

- **Центральная часть:**
  - `<div class="sheet-tabs" id="sheetTabs">` — контейнер для табов листов (генерируются динамически)
  - `<button class="btn btn-icon" id="addSheetBtn">` — кнопка "+" для добавления нового листа

- **Правая часть:**
  - `<button class="btn-theme-toggle" id="themeToggle">` — переключатель темы (🌙/☀️)
  - `<button class="btn btn-mode" id="editModeToggle">` — переключатель режима редактирования (✏️ + текст)

### 1.2 Контекстные меню
- `#contextMenu` — меню для таба листа: кнопка "Удалить лист" (danger)
- `#buttonContextMenu` — меню для кнопки на листе: "Редактировать", "Удалить" (danger)
- `#sheetSpaceContextMenu` — меню для пустого пространства листа: "Создать кнопку"

### 1.3 Основная область
- `<main class="main-content">` → `<div class="sheet-container" id="sheetContainer">` — контейнер для листа с кнопками

### 1.4 Панель редактирования (aside)
- `#editPanel` — боковая панель (скрыта по умолчанию, position: fixed, right: -400px)
  - Форма редактирования кнопки (`#editButtonForm`):
    - `#editButtonId` (hidden)
    - `#editTitle` — заголовок
    - `#editUrl` — URL/команда
    - `#editColor` — цвет кнопки (color picker)
    - `#editTextColor` — цвет текста (color picker)
    - `#editWidth` — ширина (50-500)
    - `#editHeight` — высота (30-300)
    - Кнопки: "Сохранить" (primary), "Удалить" (danger), "Отмена" (secondary)
  - Форма настроек листа (`#editSheetForm`):
    - `#editSheetName` — название листа
    - Кнопка: "Сохранить" (primary)

### 1.5 Модальные окна
- `#addButtonModal` — добавление кнопки (те же поля, что и редактирование)
- `#addSheetModal` — добавление листа (`#addSheetNameInput`)
- `#deleteSheetModal` — подтверждение удаления листа
- `#deleteButtonModal` — подтверждение удаления кнопки
- Все модалки имеют структуру: `.modal` → `.modal-content` → заголовок + форма/текст + кнопки

### 1.6 Уведомления
- `<div class="toast-container" id="toastContainer">` — контейнер для toast-уведомлений

---

## 2. CSS стили (style.css)

### 2.1 CSS переменные (светлая тема по умолчанию)
```
--primary-color: #007bff
--primary-hover: #0056b3
--danger-color: #dc3545
--danger-hover: #c82333
--success-color: #28a745
--secondary-color: #6c757d
--body-bg: #e9ecef
--sheet-bg: #ffffff
--light-bg: #f8f9fa
--text-color: #333
--border-color: #dee2e6
--shadow: 0 2px 10px rgba(0,0,0,0.1)
--shadow-lg: 0 4px 20px rgba(0,0,0,0.15)
--header-bg-start: #007bff
--header-bg-end: #0056b3
--panel-bg: #ffffff
--modal-bg: #ffffff
--tab-bg: rgba(255,255,255,0.2)
--tab-hover: rgba(255,255,255,0.3)
--tab-active-bg: #ffffff
--tab-active-color: #007bff
--form-input-bg: #ffffff
--form-input-border: #dee2e6
--context-menu-bg: #ffffff
--context-menu-hover: #f8f9fa
```

### 2.2 Тёмная тема (body.dark-theme)
```
--body-bg: #1a1a2e
--sheet-bg: #16213e
--light-bg: #0f3460
--text-color: #eaeaea
--border-color: #0f3460
--header-bg-start: #0f3460
--header-bg-end: #16213e
--panel-bg: #16213e
--modal-bg: #16213e
--tab-active-bg: #0f3460
--tab-active-color: #e94560
--form-input-bg: #0f3460
--form-input-border: #1a1a2e
--context-menu-bg: #16213e
--context-menu-hover: #0f3460
```

### 2.3 Ключевые стили элементов
- `.header` — sticky, gradient, flex, z-index: 100
- `.sheet-container` — min-height: calc(100vh - 150px), border-radius: 10px, position: relative
- `.sheet-container.edit-mode` — border: 3px solid #ff0000
- `.organaizer-button` — position: absolute, border-radius: 8px, box-shadow
- `.organaizer-button.edit-mode` — cursor: move, outline: 2px dashed
- `.edit-panel` — fixed, right: -400px, width: 370px, transition: right 0.3s
- `.edit-panel.visible` — right: 0
- `.modal` — display: none, fixed, z-index: 200
- `.modal.visible` — display: flex
- `.context-menu` — display: none, fixed, z-index: 1000
- `.context-menu.visible` — display: block
- `.toast` — slideIn animation, border-left цвет по типу
- `.resize-handle` — position: absolute, 10x10px, border-radius: 50%

---

## 3. JavaScript функционал (app.js)

### 3.1 Глобальное состояние
```javascript
let currentSheetId = null;
let sheets = [];
let isEditMode = false;
let selectedButtonId = null;
let contextMenuSheetId = null;
let contextMenuButtonId = null;
let deleteSheetId = null;
let deleteButtonId = null;
```

### 3.2 Инициализация
- `DOMContentLoaded` → `initApp()`
- `initApp()` → `loadTheme()` → `loadVersion()` → `loadSheets()` → `setupEventListeners()`

### 3.3 Управление темой
- `loadTheme()` — читает localStorage('theme'), применяет класс dark-theme
- `toggleTheme()` — переключает тему, сохраняет в localStorage
- `updateThemeButton(theme)` — меняет иконку 🌙/☀️

### 3.4 API запросы
- `apiRequest(endpoint, options)` — обёртка над fetch, обработка ошибок, toast при ошибке
- DELETE возвращает null при 204

### 3.5 Версия
- `loadVersion()` — GET /api/version, обновляет #versionBadge

### 3.6 Управление листами
- `loadSheets()` — GET /api/sheets, рендерит табы, загружает текущий лист
- `createDefaultSheet()` — POST /api/sheets, создаёт "Лист 1"
- `loadSheet(sheetId)` — GET /api/sheets/{id}, рендерит лист с кнопками
- `createSheet(name, backgroundColor)` — POST /api/sheets
- `updateSheet(sheetId, data)` — PUT /api/sheets/{id}
- `deleteSheet(sheetId)` — DELETE /api/sheets/{id}

### 3.7 Рендеринг листов
- `renderSheetTabs()` — генерирует HTML табов с oncontextmenu
- `updateSheetTabs()` — обновляет active класс
- `renderSheet(sheet)` — полный рендер листа:
  - Применяет фон (учитывает тёмную тему)
  - Правый клик на пустом месте → showSheetSpaceContextMenu
  - Кнопки с позиционированием (left/top/width/height/color)
  - В edit-mode добавляет resize-handle
  - makeDraggable() для кнопок в edit-mode
  - Пустой лист → сообщение + кнопка "Добавить первую кнопку"

### 3.8 Управление кнопками
- `createButton(data)` — POST /api/buttons, sheet_id = currentSheetId
- `updateButton(buttonId, data)` — PUT /api/buttons/{id}
- `deleteButton(buttonId)` — DELETE /api/buttons/{id}
- `executeCommand(command)` — выполнение:
  - ms-settings:// или file:// → скрытый iframe
  - http/https → window.open
  - остальное → POST /api/commands/execute

### 3.9 Обработка кликов
- `handleButtonClick(e)` — в edit-mode игнорирует, в view-mode выполняет команду
- `getCurrentButtonData(buttonId)` — находит данные кнопки в текущем листе

### 3.10 Режим редактирования
- `toggleEditMode()` — переключает isEditMode:
  - Добавляет/удаляет класс .editing на кнопке
  - Меняет текст "Режим просмотра" / "Режим редактирования"
  - Показывает/скрывает кнопку добавления
  - Перерисовывает текущий лист

### 3.11 Контекстные меню
- `showSheetContextMenu(event, sheetId)` — для таба листа
- `showButtonContextMenu(event, buttonId)` — для кнопки
- `showSheetSpaceContextMenu(event)` — для пустого места
- `hideContextMenu()` — скрывает все контекстные меню

### 3.12 Панель редактирования
- `showEditPanel(buttonId)` — заполняет форму данными кнопки
- `hideEditPanel()` — скрывает панель

### 3.13 Модальные окна
- `openModal(id)` / `closeModal(id)` — управление видимостью
- `openAddButtonModal()` — открытие модалки добавления кнопки
- `openAddSheetModal()` — открытие модалки добавления листа

### 3.14 Drag & Drop
- `makeDraggable(element)` — делает кнопку перетаскиваемой в edit-mode
- `handleResizeStart(e)` — начало изменения размера

### 3.15 Toast-уведомления
- `showToast(message, type)` — type: success/error/info
- Автоматическое удаление через 3 секунды

### 3.16 Event Listeners (setupEventListeners)
- #themeToggle → toggleTheme
- #editModeToggle → toggleEditMode
- #addSheetBtn → openAddSheetModal
- #addButtonBtn → openAddButtonModal
- Клик по табу листа → loadSheet
- Контекстное меню листа → deleteSheet
- Контекстное меню кнопки → editButton / deleteButton
- Контекстное меню пустого места → createButton
- Формы → submit handlers
- Клик вне контекстного меню → hideContextMenu
- Escape → hideContextMenu, closeModal

---

## 4. Backend API (FastAPI)

### 4.1 Эндпоинты
- `GET /api/version` — версия приложения
- `GET /api/sheets` — список всех листов
- `POST /api/sheets` — создать лист
- `GET /api/sheets/{id}` — получить лист с кнопками
- `PUT /api/sheets/{id}` — обновить лист
- `DELETE /api/sheets/{id}` — удалить лист (каскадно кнопки)
- `GET /api/buttons` — список всех кнопок
- `POST /api/buttons` — создать кнопку
- `GET /api/buttons/{id}` — получить кнопку
- `PUT /api/buttons/{id}` — обновить кнопку
- `DELETE /api/buttons/{id}` — удалить кнопку
- `POST /api/commands/execute` — выполнить команду
- `GET /api/texts` — список текстов
- `POST /api/texts` — создать текст
- `GET /api/texts/{id}` — получить текст
- `PUT /api/texts/{id}` — обновить текст
- `DELETE /api/texts/{id}` — удалить текст

### 4.2 Модели данных
- **Sheet**: id, name, background_color, buttons (связь)
- **Button**: id, sheet_id, title, url, color, text_color, width, height, position_x, position_y
- **Text**: id, title, content, sheet_id

### 4.3 База данных
- SQLite через SQLAlchemy
- Файл: ./data/organaizer.db
- Миграции через backend/migrate.py

---

## 5. Docker конфигурация

### 5.1 Dockerfile
- python:3.11-slim
- WORKDIR /app
- Копирует requirements.txt, устанавливает зависимости
- Копирует backend/ и frontend/
- EXPOSE 8000
- CMD: uvicorn backend.main:app --host 0.0.0.0 --port 8000

### 5.2 docker-compose.yml
- Порт: 8080:8000
- Volumes: ./data, ./logs, ./frontend, ./backend
- Команда с --reload для hot-reload
- DATABASE_URL=sqlite:///./data/organaizer.db

---

## 6. Структура проекта
```
organaizer/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
├── .gitignore
├── backend/
│   ├── __init__.py
│   ├── main.py          # FastAPI приложение
│   ├── models.py        # SQLAlchemy модели
│   ├── schemas.py       # Pydantic схемы
│   ├── database.py      # Настройки БД
│   ├── migrate.py       # Миграции
│   ├── routers/
│   │   ├── sheets.py    # Роуты листов
│   │   ├── buttons.py   # Роуты кнопок
│   │   ├── texts.py     # Роуты текстов
│   │   ├── commands.py  # Роуты команд
│   │   └── areas.py     # Роуты областей
│   └── utils/
│       └── command_runner.py  # Выполнение команд
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── chrome-extension/
│   └── icons/
├── data/                 # SQLite база
├── logs/                 # Логи
└── plans/
    └── chrome-extension-architecture.md
```
