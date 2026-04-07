/**
 * Organaizer Chrome Extension - Клиентское приложение
 * Управление листами и кнопками органайзера с использованием chrome.storage
 */

// ==================== Константы и состояние ====================
let currentSheetId = null;
let sheets = [];
let isEditMode = false;
let selectedButtonId = null;
let contextMenuSheetId = null;
let contextMenuButtonId = null;
let deleteSheetId = null;
let cursorPosition = { x: 50, y: 50 }; // Позиция курсора для новой кнопки

// ==================== Утилиты ====================
const GRID_SIZE = 10; // Шаг сетки в пикселях

function snapToGrid(value) {
    return Math.round(value / GRID_SIZE) * GRID_SIZE;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function generateId() {
    return Date.now() + Math.floor(Math.random() * 10000);
}

// ==================== Яндекс Диск ====================
const YANDEX_API = 'https://cloud-api.yandex.net/v1/disk';
let yandexSyncIntervalId = null;
let yandexLastSyncTime = 0;

async function loadFromYandexDisk(token, path) {
    try {
        // Получаем ссылку для скачивания
        const downloadResp = await fetch(`${YANDEX_API}/resources/download?path=${encodeURIComponent(path)}`, {
            headers: { 'Authorization': 'OAuth ' + token }
        });

        if (downloadResp.status === 404) {
            console.log('Файл БД не найден на Яндекс Диске — будет создан при первом сохранении');
            return false;
        }

        if (!downloadResp.ok) {
            console.error('Ошибка получения ссылки для скачивания:', downloadResp.status);
            return false;
        }

        const downloadData = await downloadResp.json();
        const fileResp = await fetch(downloadData.href);

        if (!fileResp.ok) {
            console.error('Ошибка скачивания файла:', fileResp.status);
            return false;
        }

        const data = await fileResp.json();

        if (!data.sheets || !Array.isArray(data.sheets)) {
            console.error('Неверный формат файла БД');
            return false;
        }

        sheets = data.sheets;
        currentSheetId = data.currentSheetId || (sheets.length > 0 ? sheets[0].id : null);

        if (data.theme) {
            chrome.storage.local.set({ theme: data.theme });
            applyTheme(data.theme);
        }

        yandexLastSyncTime = Date.now();
        console.log('БД загружена с Яндекс Диска:', path);
        return true;
    } catch (e) {
        console.error('Ошибка загрузки с Яндекс Диска:', e);
        return false;
    }
}

async function saveToYandexDisk(token, path) {
    try {
        const theme = await new Promise(r => chrome.storage.local.get(['theme'], res => r(res.theme || 'light')));

        const data = {
            version: '1.3.0',
            exportDate: new Date().toISOString(),
            sheets: sheets,
            currentSheetId: currentSheetId,
            theme: theme
        };

        // Получаем ссылку для загрузки
        const uploadResp = await fetch(`${YANDEX_API}/resources/upload?path=${encodeURIComponent(path)}&overwrite=true`, {
            headers: { 'Authorization': 'OAuth ' + token }
        });

        if (!uploadResp.ok) {
            console.error('Ошибка получения ссылки для загрузки:', uploadResp.status);
            return false;
        }

        const uploadData = await uploadResp.json();
        const putResp = await fetch(uploadData.href, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data, null, 2)
        });

        if (putResp.ok) {
            yandexLastSyncTime = Date.now();
            return true;
        }

        console.error('Ошибка загрузки на Яндекс Диск:', putResp.status);
        return false;
    } catch (e) {
        console.error('Ошибка сохранения на Яндекс Диск:', e);
        return false;
    }
}

function startYandexSync(token, path, intervalSec) {
    // Останавливаем предыдущую синхронизацию
    if (yandexSyncIntervalId) {
        clearInterval(yandexSyncIntervalId);
    }

    const intervalMs = (intervalSec || 30) * 1000;

    yandexSyncIntervalId = setInterval(async () => {
        const now = Date.now();
        // Синхронизируем только если прошло достаточно времени
        if (now - yandexLastSyncTime >= intervalMs) {
            const saved = await saveToYandexDisk(token, path);
            if (saved) {
                // Потом загружаем обратно для проверки
                await loadFromYandexDisk(token, path);
            }
        }
    }, intervalMs);

    console.log('Фоновая синхронизация с Яндекс Диском запущена, интервал:', intervalSec, 'сек');
}

// ==================== Яндекс Диск — обёртка для сохранения после изменений ====================
let yandexSaveTimer = null;
function saveToYandex() {
    if (!yandexSaveTimer) {
        yandexSaveTimer = setTimeout(async () => {
            chrome.storage.local.get(['yandexDiskSettings'], (result) => {
                const s = result.yandexDiskSettings;
                if (s && s.enabled && s.token) {
                    saveToYandexDisk(s.token, s.path);
                }
                yandexSaveTimer = null;
            });
        }, 2000);
    }
}

// ==================== Google Drive — загрузка/сохранение БД ====================
/**
 * Google Drive: поиск organaizer.json в указанной папке через Drive API,
 * затем загрузка файла. Запись через Google Drive не поддерживается (нужен OAuth сервер),
 * поэтому используется chrome.storage для записи + Drive только для чтения.
 */

const GOOGLE_DRIVE_API = 'https://www.googleapis.com/drive/v3';

async function findOrganaizerFileInFolder(folderId, apiKey) {
    try {
        const query = `mimeType = 'application/json' and name = 'organaizer.json' and '${folderId}' in parents and trashed = false`;
        const url = `${GOOGLE_DRIVE_API}/files?q=${encodeURIComponent(query)}&key=${apiKey}&fields=files(id,name)`;
        const resp = await fetch(url);

        if (!resp.ok) {
            console.error('Google Drive: ошибка поиска файла', resp.status);
            return null;
        }

        const data = await resp.json();
        if (data.files && data.files.length > 0) {
            return data.files[0];
        }
        return null;
    } catch (e) {
        console.error('Google Drive: ошибка поиска:', e);
        return null;
    }
}

async function downloadGoogleDriveFile(fileId) {
    try {
        const url = `https://drive.google.com/uc?export=download&id=${fileId}`;
        const resp = await fetch(url);

        if (!resp.ok) {
            console.error('Google Drive: ошибка скачивания', resp.status);
            return null;
        }

        return await resp.json();
    } catch (e) {
        console.error('Google Drive: ошибка скачивания:', e);
        return null;
    }
}

async function loadFromGoogleDrive(folderId, apiKey) {
    // Сначала ищем файл в папке
    const fileInfo = await findOrganaizerFileInFolder(folderId, apiKey);
    if (!fileInfo) {
        console.warn('Google Drive: organaizer.json не найден в папке');
        return false;
    }

    // Скачиваем файл
    const data = await downloadGoogleDriveFile(fileInfo.id);
    if (!data) return false;

    if (!data.sheets || !Array.isArray(data.sheets)) {
        console.error('Google Drive: неверный формат файла БД');
        return false;
    }

    sheets = data.sheets;
    currentSheetId = data.currentSheetId || (sheets.length > 0 ? sheets[0].id : null);

    if (data.theme) {
        chrome.storage.local.set({ theme: data.theme });
        applyTheme(data.theme);
    }

    console.log('БД загружена с Google Drive, файл:', fileInfo.name);
    return true;
}

// ==================== Хранилище (chrome.storage) ====================
let googleLoadTimer = null;
function loadFromGoogle() {
    if (!googleLoadTimer) {
        googleLoadTimer = setTimeout(async () => {
            chrome.storage.local.get(['googleDriveSettings'], (result) => {
                const s = result.googleDriveSettings;
                if (s && s.enabled && s.fileId) {
                    loadFromGoogleDrive(s.fileId);
                }
                googleLoadTimer = null;
            });
        }, 3000);
    }
}

// ==================== Хранилище (chrome.storage) ====================
function loadData(callback) {
    chrome.storage.local.get(['sheets', 'currentSheetId', 'theme'], (result) => {
        sheets = result.sheets || [];
        currentSheetId = result.currentSheetId || null;
        callback();
    });
}

function saveData() {
    chrome.storage.local.set({
        sheets: sheets,
        currentSheetId: currentSheetId
    });
}

function saveTheme(theme) {
    chrome.storage.local.set({ theme: theme });
}

function loadThemeSetting(callback) {
    chrome.storage.local.get(['theme'], (result) => {
        callback(result.theme || 'light');
    });
}

// ==================== Инициализация ====================
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

async function initApp() {
    loadThemeSetting((theme) => {
        applyTheme(theme);
    });

    // Загружаем все настройки (Яндекс Диск + Google Drive)
    chrome.storage.local.get(['yandexDiskSettings', 'googleDriveSettings'], async (result) => {
        const yandexSettings = result.yandexDiskSettings;
        const googleSettings = result.googleDriveSettings;
        const yandexEnabled = yandexSettings && yandexSettings.enabled && yandexSettings.token;
        const googleEnabled = googleSettings && googleSettings.enabled && googleSettings.folderId && googleSettings.apiKey;

        // 1. Пробуем загрузить с Яндекс Диска (приоритет)
        if (yandexEnabled) {
            const loaded = await loadFromYandexDisk(yandexSettings.token, yandexSettings.path);
            if (loaded) {
                startYandexSync(yandexSettings.token, yandexSettings.path, yandexSettings.interval);
                finishInit();
                return;
            }
        }

        // 2. Пробуем загрузить с Google Drive
        if (googleEnabled) {
            const loaded = await loadFromGoogleDrive(googleSettings.folderId, googleSettings.apiKey);
            if (loaded) {
                // Запускаем периодическую загрузку
                const intervalMs = (googleSettings.interval || 30) * 1000;
                setInterval(async () => {
                    await loadFromGoogleDrive(googleSettings.folderId, googleSettings.apiKey);
                    if (currentSheetId) {
                        loadSheet(currentSheetId);
                    }
                }, intervalMs);
                console.log('Периодическая загрузка с Google Drive запущена, интервал:', googleSettings.interval, 'сек');
                finishInit();
                return;
            }
        }

        // 3. Используем chrome.storage
        loadData(() => {
            finishInit();
        });
    });
}

function finishInit() {
    renderSheetTabs();
    if (sheets.length > 0) {
        if (!currentSheetId || !sheets.find(s => s.id === currentSheetId)) {
            currentSheetId = sheets[0].id;
        }
        loadSheet(currentSheetId);
    } else {
        createDefaultSheet();
    }
    setupEventListeners();
}

// ==================== Управление темой ====================
function applyTheme(theme) {
    if (theme === 'dark') {
        document.body.classList.add('dark-theme');
        updateThemeButton('dark');
    } else {
        document.body.classList.remove('dark-theme');
        updateThemeButton('light');
    }
}

function updateThemeButton(theme) {
    const btn = document.getElementById('themeToggle');
    if (btn) {
        btn.textContent = theme === 'dark' ? '☀️' : '🌙';
    }
}

function toggleTheme() {
    const isDark = document.body.classList.toggle('dark-theme');
    const theme = isDark ? 'dark' : 'light';
    saveTheme(theme);
    updateThemeButton(theme);
    // Перерисовать текущий лист для обновления фона
    if (currentSheetId) {
        loadSheet(currentSheetId);
    }
}

// ==================== Управление листами ====================
function createDefaultSheet() {
    const newSheet = {
        id: generateId(),
        name: 'Лист 1',
        background_color: '#ffffff',
        buttons: []
    };
    sheets.push(newSheet);
    currentSheetId = newSheet.id;
    saveData();
    saveToYandex();
    renderSheetTabs();
    loadSheet(currentSheetId);
    showToast('Создан лист по умолчанию', 'info');
}

function loadSheet(sheetId) {
    const sheet = sheets.find(s => s.id === sheetId);
    if (!sheet) return;
    renderSheet(sheet);
    currentSheetId = sheetId;
    updateSheetTabs();
    saveData();
}

function createSheet(name, backgroundColor) {
    const newSheet = {
        id: generateId(),
        name: name,
        background_color: backgroundColor,
        buttons: []
    };
    sheets.push(newSheet);
    currentSheetId = newSheet.id;
    saveData();
    saveToYandex();
    renderSheetTabs();
    loadSheet(currentSheetId);
    showToast(`Лист "${name}" создан`, 'success');
    closeModal('addSheetModal');
}

function updateSheet(sheetId, data) {
    const index = sheets.findIndex(s => s.id === sheetId);
    if (index !== -1) {
        sheets[index] = { ...sheets[index], ...data };
        saveData();
        saveToYandex();
    }
    loadSheet(sheetId);
    showToast('Лист обновлен', 'success');
}

function deleteSheet(sheetId) {
    sheets = sheets.filter(s => s.id !== sheetId);
    if (currentSheetId === sheetId) {
        currentSheetId = sheets.length > 0 ? sheets[0].id : null;
    }
    saveData();
    saveToYandex();
    renderSheetTabs();
    if (currentSheetId) {
        loadSheet(currentSheetId);
    } else {
        createDefaultSheet();
    }
    showToast('Лист удален', 'success');
    closeModal('deleteSheetModal');
}

// ==================== Рендеринг листов ====================
function renderSheetTabs() {
    const container = document.getElementById('sheetTabs');
    container.innerHTML = sheets.map(sheet => `
        <button class="sheet-tab ${sheet.id === currentSheetId ? 'active' : ''}"
                data-sheet-id="${sheet.id}">
            ${escapeHtml(sheet.name)}
        </button>
    `).join('');
    
    // Добавляем обработчики правого клика для каждого таба
    container.querySelectorAll('.sheet-tab').forEach(tab => {
        tab.addEventListener('contextmenu', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const sheetId = parseInt(tab.dataset.sheetId);
            showSheetContextMenu(e, sheetId);
        });
    });
}

function updateSheetTabs() {
    document.querySelectorAll('.sheet-tab').forEach(tab => {
        const sheetId = parseInt(tab.dataset.sheetId);
        tab.classList.toggle('active', sheetId === currentSheetId);
    });
}

function renderSheet(sheet) {
    const container = document.getElementById('sheetContainer');
    container.classList.toggle('edit-mode', isEditMode);
    
    // Фон листа в темной теме
    if (document.body.classList.contains('dark-theme')) {
        container.style.backgroundColor = 'var(--sheet-bg)';
    } else {
        container.style.backgroundColor = sheet.background_color || '#ffffff';
    }
    
    // Обработчик правого клика на пустом пространстве листа (только в режиме редактирования)
    container.oncontextmenu = (e) => {
        if (!isEditMode) return;
        if (e.target === container || e.target.classList.contains('empty-sheet-message')) {
            showSheetSpaceContextMenu(e);
        }
    };
    
    if (sheet.buttons && sheet.buttons.length > 0) {
        container.innerHTML = sheet.buttons.map(button => `
            <button class="organaizer-button ${isEditMode ? 'edit-mode' : ''}"
                    data-button-id="${button.id}"
                    style="
                        left: ${button.position_x}px;
                        top: ${button.position_y}px;
                        width: ${button.width}px;
                        height: ${button.height}px;
                        background-color: ${button.color};
                        color: ${button.text_color || '#ffffff'};
                    "
                    title="${escapeHtml(button.title)}">
                ${escapeHtml(button.title)}
                ${isEditMode ? '<div class="resize-handle se" data-button-id="' + button.id + '"></div>' : ''}
            </button>
        `).join('');
        
        if (isEditMode) {
            document.querySelectorAll('.resize-handle').forEach(handle => {
                handle.addEventListener('mousedown', handleResizeStart);
            });
        }
    } else {
        container.innerHTML = `
            <div class="empty-sheet-message">
                <p>На этом листе пока нет кнопок</p>
                ${isEditMode ? '<button class="btn btn-primary" id="addFirstButtonBtn">Добавить первую кнопку</button>' : ''}
            </div>
        `;
        
        // Обработчик для кнопки "Добавить первую кнопку"
        const addFirstBtn = document.getElementById('addFirstButtonBtn');
        if (addFirstBtn) {
            addFirstBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                openAddButtonModal();
            });
        }
    }
    
    document.querySelectorAll('.organaizer-button').forEach(btn => {
        // Левый клик - выполнение команды (в режиме просмотра)
        btn.addEventListener('click', (e) => handleButtonClick(e));
        
        // Правый клик - контекстное меню (только в режиме редактирования)
        btn.addEventListener('contextmenu', (e) => {
            if (!isEditMode) return;
            e.preventDefault();
            e.stopPropagation();
            const buttonId = parseInt(btn.dataset.buttonId);
            showButtonContextMenu(e, buttonId);
        });
        
        if (isEditMode) {
            makeDraggable(btn);
        }
    });
}

// ==================== Управление кнопками ====================
function createButton(data) {
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (!sheet) return;
    
    const newButton = {
        id: generateId(),
        sheet_id: currentSheetId,
        title: data.title,
        url: data.url,
        color: data.color,
        text_color: data.text_color,
        width: snapToGrid(data.width),
        height: snapToGrid(data.height),
        position_x: snapToGrid(data.position_x),
        position_y: snapToGrid(data.position_y)
    };
    
    if (!sheet.buttons) sheet.buttons = [];
    sheet.buttons.push(newButton);
    saveData();
    saveToYandex();
    loadSheet(currentSheetId);
    showToast(`Кнопка "${data.title}" создана`, 'success');
    closeModal('addButtonModal');
}

function updateButton(buttonId, data) {
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (!sheet || !sheet.buttons) return;
    
    const index = sheet.buttons.findIndex(b => b.id === buttonId);
    if (index !== -1) {
        sheet.buttons[index] = { ...sheet.buttons[index], ...data };
        saveData();
        saveToYandex();
    }
    loadSheet(currentSheetId);
    showToast('Кнопка обновлена', 'success');
    hideEditPanel();
}

function deleteButton(buttonId) {
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (!sheet || !sheet.buttons) return;
    
    sheet.buttons = sheet.buttons.filter(b => b.id !== buttonId);
    saveData();
    saveToYandex();
    loadSheet(currentSheetId);
    showToast('Кнопка удалена', 'success');
    hideEditPanel();
}

function executeCommand(command) {
    try {
        if (command.startsWith('ms-') || command.startsWith('file://')) {
            const iframe = document.createElement('iframe');
            iframe.style.display = 'none';
            iframe.src = command;
            document.body.appendChild(iframe);
            setTimeout(() => iframe.remove(), 1000);
            showToast('Команда отправлена', 'success');
        } else if (command.startsWith('http://') || command.startsWith('https://')) {
            window.open(command, '_blank');
        } else if (command.includes('.') && !command.includes(' ')) {
            // Если похоже на URL (есть точка и нет пробелов) - открываем с https://
            window.open('https://' + command, '_blank');
        } else {
            // Системная команда или поиск
            window.open('https://www.google.com/search?q=' + encodeURIComponent(command), '_blank');
        }
    } catch (error) {
        console.error('Не удалось выполнить команду:', error);
        showToast('Ошибка выполнения команды', 'error');
    }
}

// ==================== Обработчики событий ====================
function handleButtonClick(e) {
    if (e.target.classList.contains('resize-handle')) {
        return;
    }
    
    const button = e.currentTarget;
    
    // Если кнопка перетаскивалась, не обрабатываем клик
    if (button.dataset.dragging === 'done' || button.dataset.dragging === 'true') {
        delete button.dataset.dragging;
        return;
    }
    
    const buttonId = parseInt(button.dataset.buttonId);
    
    // В режиме просмотра выполняем команду
    if (!isEditMode) {
        const buttonData = getCurrentButtonData(buttonId);
        if (buttonData && buttonData.url) {
            executeCommand(buttonData.url);
        }
    }
}

function getCurrentButtonData(buttonId) {
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (sheet && sheet.buttons) {
        return sheet.buttons.find(b => b.id === buttonId);
    }
    return null;
}

// ==================== Режим редактирования ====================
function toggleEditMode() {
    isEditMode = !isEditMode;
    
    const toggleBtn = document.getElementById('editModeToggle');
    const modeText = toggleBtn.querySelector('.mode-text');
    const editPanel = document.getElementById('editPanel');
    
    if (isEditMode) {
        toggleBtn.classList.add('editing');
        modeText.textContent = 'Режим просмотра';
    } else {
        toggleBtn.classList.remove('editing');
        modeText.textContent = 'Режим редактирования';
        hideEditPanel();
        hideContextMenu();
    }
    
    if (currentSheetId) {
        loadSheet(currentSheetId);
    }
}

// ==================== Контекстное меню для листов ====================
function showSheetContextMenu(event, sheetId) {
    event.preventDefault();
    event.stopPropagation();
    
    contextMenuSheetId = sheetId;
    const contextMenu = document.getElementById('contextMenu');
    contextMenu.style.left = event.clientX + 'px';
    contextMenu.style.top = event.clientY + 'px';
    contextMenu.classList.add('visible');
}

function hideContextMenu() {
    const contextMenu = document.getElementById('contextMenu');
    const buttonCtxMenu = document.getElementById('buttonContextMenu');
    const sheetSpaceCtxMenu = document.getElementById('sheetSpaceContextMenu');
    contextMenu.classList.remove('visible');
    buttonCtxMenu.classList.remove('visible');
    sheetSpaceCtxMenu.classList.remove('visible');
    contextMenuSheetId = null;
    contextMenuButtonId = null;
}

// ==================== Контекстное меню для пустого пространства листа ====================
function showSheetSpaceContextMenu(event) {
    event.preventDefault();
    event.stopPropagation();
    
    // Сохраняем позицию курсора относительно sheetContainer
    const container = document.getElementById('sheetContainer');
    const rect = container.getBoundingClientRect();
    cursorPosition = {
        x: event.clientX - rect.left - 75, // центр кнопки (150/2)
        y: event.clientY - rect.top - 30   // 60/2
    };
    
    const sheetSpaceCtxMenu = document.getElementById('sheetSpaceContextMenu');
    sheetSpaceCtxMenu.style.left = event.clientX + 'px';
    sheetSpaceCtxMenu.style.top = event.clientY + 'px';
    sheetSpaceCtxMenu.classList.add('visible');
}

// ==================== Контекстное меню для кнопок ====================
function showButtonContextMenu(event, buttonId) {
    event.preventDefault();
    event.stopPropagation();
    
    contextMenuButtonId = buttonId;
    const contextMenu = document.getElementById('buttonContextMenu');
    contextMenu.style.left = event.clientX + 'px';
    contextMenu.style.top = event.clientY + 'px';
    contextMenu.classList.add('visible');
}

// ==================== Панель редактирования ====================
function showEditPanel(buttonId) {
    const buttonData = getCurrentButtonData(buttonId);
    if (!buttonData) {
        console.error('Не найдены данные для кнопки', buttonId);
        return;
    }
    
    document.getElementById('editButtonId').value = buttonId;
    document.getElementById('editTitle').value = buttonData.title;
    document.getElementById('editUrl').value = buttonData.url || '';
    document.getElementById('editColor').value = buttonData.color;
    document.getElementById('editTextColor').value = buttonData.text_color || '#ffffff';
    document.getElementById('editWidth').value = buttonData.width;
    document.getElementById('editHeight').value = buttonData.height;
    
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (sheet) {
        document.getElementById('editSheetName').value = sheet.name;
    }
    
    document.getElementById('editPanel').classList.add('visible');
}

function hideEditPanel() {
    document.getElementById('editPanel').classList.remove('visible');
    selectedButtonId = null;
}

// ==================== Drag & Drop для кнопок ====================
function makeDraggable(element) {
    let isDragging = false;
    let startX, startY, initialX, initialY;
    
    element.addEventListener('mousedown', (e) => {
        if (e.target.classList.contains('resize-handle')) return;
        if (e.button !== 0) return;
        if (!isEditMode) return;
        
        isDragging = false;
        startX = e.clientX;
        startY = e.clientY;
        initialX = element.offsetLeft;
        initialY = element.offsetTop;
        
        element.dataset.dragging = 'false';
    });
    
    document.addEventListener('mousemove', (e) => {
        if (element.dataset.dragging === undefined) return;
        
        if (element.dataset.dragging === 'false' && (Math.abs(e.clientX - startX) > 5 || Math.abs(e.clientY - startY) > 5)) {
            element.dataset.dragging = 'true';
            element.classList.add('dragging');
        }
        
        if (element.dataset.dragging !== 'true') return;
        
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        
        // Привязка к сетке
        const snappedX = snapToGrid(initialX + dx);
        const snappedY = snapToGrid(initialY + dy);
        
        element.style.left = `${snappedX}px`;
        element.style.top = `${snappedY}px`;
    });

    document.addEventListener('mouseup', async (e) => {
        if (element.dataset.dragging === undefined) return;
        if (element.dataset.dragging !== 'true') {
            delete element.dataset.dragging;
            return;
        }
        
        element.classList.remove('dragging');
        
        // Финальная привязка к сетке
        const snappedX = snapToGrid(element.offsetLeft);
        const snappedY = snapToGrid(element.offsetTop);
        element.style.left = `${snappedX}px`;
        element.style.top = `${snappedY}px`;
        
        const buttonId = parseInt(element.dataset.buttonId);
        updateButton(buttonId, {
            position_x: snappedX,
            position_y: snappedY
        });
        
        element.dataset.dragging = 'done';
        setTimeout(() => {
            if (element.dataset.dragging === 'done') {
                delete element.dataset.dragging;
            }
        }, 100);
    });
}

// ==================== Изменение размера кнопок ====================
let resizingButton = null;
let resizeStartX, resizeStartY, resizeStartWidth, resizeStartHeight;

function handleResizeStart(e) {
    e.preventDefault();
    e.stopPropagation();
    
    const handle = e.target;
    const buttonId = parseInt(handle.dataset.buttonId);
    const button = handle.closest('.organaizer-button');
    
    resizingButton = {
        id: buttonId,
        element: button
    };
    
    resizeStartX = e.clientX;
    resizeStartY = e.clientY;
    resizeStartWidth = button.offsetWidth;
    resizeStartHeight = button.offsetHeight;
    
    document.addEventListener('mousemove', handleResizeMove);
    document.addEventListener('mouseup', handleResizeEnd);
}

function handleResizeMove(e) {
    if (!resizingButton) return;
    
    const dx = e.clientX - resizeStartX;
    const dy = e.clientY - resizeStartY;
    
    // Привязка к сетке
    const newWidth = Math.max(GRID_SIZE, snapToGrid(resizeStartWidth + dx));
    const newHeight = Math.max(GRID_SIZE, snapToGrid(resizeStartHeight + dy));
    
    resizingButton.element.style.width = `${newWidth}px`;
    resizingButton.element.style.height = `${newHeight}px`;
}

function handleResizeEnd(e) {
    if (!resizingButton) return;
    
    const newWidth = snapToGrid(parseInt(resizingButton.element.style.width));
    const newHeight = snapToGrid(parseInt(resizingButton.element.style.height));
    
    updateButton(resizingButton.id, {
        width: Math.max(GRID_SIZE, newWidth),
        height: Math.max(GRID_SIZE, newHeight)
    });
    
    resizingButton = null;
    document.removeEventListener('mousemove', handleResizeMove);
    document.removeEventListener('mouseup', handleResizeEnd);
}

// ==================== Модальные окна ====================
function openAddButtonModal() {
    document.getElementById('addButtonModal').classList.add('visible');
}

function openAddSheetModal() {
    document.getElementById('addSheetModal').classList.add('visible');
}

function openDeleteSheetModal(sheetId) {
    deleteSheetId = sheetId;
    document.getElementById('deleteSheetModal').classList.add('visible');
}

function openDeleteButtonModal(buttonId) {
    deleteButtonId = buttonId;
    document.getElementById('deleteButtonModal').classList.add('visible');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('visible');
    const form = document.getElementById(modalId).querySelector('form');
    if (form) form.reset();
}

// ==================== Уведомления ====================
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ==================== Setup Event Listeners ====================
function setupEventListeners() {
    // Переключатель темы
    document.getElementById('themeToggle').addEventListener('click', toggleTheme);
    
    
    // Переключатель режима редактирования
    document.getElementById('editModeToggle').addEventListener('click', toggleEditMode);
    
    // Кнопка добавления листа
    document.getElementById('addSheetBtn').addEventListener('click', openAddSheetModal);
    
    // Клик по табам листов
    document.getElementById('sheetTabs').addEventListener('click', (e) => {
        if (e.target.classList.contains('sheet-tab')) {
            const sheetId = parseInt(e.target.dataset.sheetId);
            loadSheet(sheetId);
        }
    });
    
    // Скрытие контекстного меню при клике вне
    document.addEventListener('click', hideContextMenu);
    document.addEventListener('contextmenu', hideContextMenu);
    
    // Контекстное меню - удаление листа
    document.getElementById('deleteSheetBtn').addEventListener('click', () => {
        if (contextMenuSheetId) {
            openDeleteSheetModal(contextMenuSheetId);
        }
        hideContextMenu();
    });
    
    // Подтверждение удаления листа
    document.getElementById('confirmDeleteSheetBtn').addEventListener('click', () => {
        if (deleteSheetId) {
            deleteSheet(deleteSheetId);
        }
    });
    
    // Отмена удаления листа
    document.getElementById('cancelDeleteSheetBtn').addEventListener('click', () => {
        closeModal('deleteSheetModal');
        deleteSheetId = null;
    });
    
    // Контекстное меню кнопок - редактировать
    document.getElementById('editButtonCtxBtn').addEventListener('click', (e) => {
        e.stopPropagation();
        const btnId = contextMenuButtonId;
        hideContextMenu();
        if (btnId) {
            showEditPanel(btnId);
        }
    });
    
    // Контекстное меню кнопок - удалить
    document.getElementById('deleteButtonCtxBtn').addEventListener('click', () => {
        if (contextMenuButtonId) {
            openDeleteButtonModal(contextMenuButtonId);
        }
        hideContextMenu();
    });
    
    // Подтверждение удаления кнопки
    document.getElementById('confirmDeleteButtonBtn').addEventListener('click', () => {
        if (deleteButtonId) {
            deleteButton(deleteButtonId);
        }
    });
    
    // Отмена удаления кнопки
    document.getElementById('cancelDeleteButtonBtn').addEventListener('click', () => {
        closeModal('deleteButtonModal');
        deleteButtonId = null;
    });
    
    // Контекстное меню пустого пространства - создать кнопку
    document.getElementById('createButtonCtxBtn').addEventListener('click', () => {
        openAddButtonModal();
        hideContextMenu();
    });
    
    // Закрытие панели редактирования при клике вне
    document.addEventListener('click', (e) => {
        const editPanel = document.getElementById('editPanel');
        const editButton = e.target.closest('.organaizer-button');
        
        if (editPanel.classList.contains('visible') &&
            !editPanel.contains(e.target) &&
            !editButton) {
            hideEditPanel();
        }
    });
    
    // Форма добавления кнопки
    document.getElementById('addButtonForm').addEventListener('submit', (e) => {
        e.preventDefault();
        createButton({
            title: document.getElementById('addTitle').value,
            url: document.getElementById('addUrl').value,
            color: document.getElementById('addColor').value,
            text_color: document.getElementById('addTextColor').value,
            width: parseInt(document.getElementById('addWidth').value),
            height: parseInt(document.getElementById('addHeight').value),
            position_x: cursorPosition.x,
            position_y: cursorPosition.y
        });
    });
    
    // Форма добавления листа
    document.getElementById('addSheetForm').addEventListener('submit', (e) => {
        e.preventDefault();
        createSheet(
            document.getElementById('addSheetNameInput').value,
            '#ffffff'
        );
    });
    
    // Форма редактирования кнопки
    document.getElementById('editButtonForm').addEventListener('submit', (e) => {
        e.preventDefault();
        const buttonId = parseInt(document.getElementById('editButtonId').value);
        updateButton(buttonId, {
            title: document.getElementById('editTitle').value,
            url: document.getElementById('editUrl').value,
            color: document.getElementById('editColor').value,
            text_color: document.getElementById('editTextColor').value,
            width: parseInt(document.getElementById('editWidth').value),
            height: parseInt(document.getElementById('editHeight').value)
        });
    });
    
    // Форма редактирования листа
    document.getElementById('editSheetForm').addEventListener('submit', (e) => {
        e.preventDefault();
        updateSheet(currentSheetId, {
            name: document.getElementById('editSheetName').value
        });
    });
    
    // Кнопка удаления кнопки
    document.getElementById('deleteButtonBtn').addEventListener('click', () => {
        const buttonId = parseInt(document.getElementById('editButtonId').value);
        openDeleteButtonModal(buttonId);
    });
    
    // Кнопка отмены редактирования
    document.getElementById('cancelEditBtn').addEventListener('click', hideEditPanel);
    
    // Кнопки отмены в модальных окнах
    document.getElementById('cancelAddBtn').addEventListener('click', () => {
        closeModal('addButtonModal');
    });
    
    document.getElementById('cancelAddSheetBtn').addEventListener('click', () => {
        closeModal('addSheetModal');
    });
    
    // Закрытие модальных окон по клику вне
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.remove('visible');
            }
        });
    });
    
    // Закрытие по Escape
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            hideContextMenu();
            document.querySelectorAll('.modal.visible').forEach(modal => {
                modal.classList.remove('visible');
            });
        }
    });
}
