/**
 * Organaizer - Клиентское приложение
 * Управление листами и кнопками органайзера
 */

// ==================== Константы и состояние ====================
const API_BASE = '';
let currentSheetId = null;
let sheets = [];
let isEditMode = false;
let selectedButtonId = null;
let contextMenuSheetId = null;
let contextMenuButtonId = null;
let deleteSheetId = null;
let deleteButtonId = null;
let cursorPosition = { x: 50, y: 50 }; // Позиция курсора для новой кнопки
let dbFileHandle = null; // Handle для File System Access API
let autoSaveTimer = null; // Таймер автосохранения

// ==================== Сохранение данных в БД ====================
function exportDatabase() {
    // Если есть выбранный файл - сохраняем в него
    if (dbFileHandle) {
        autoSaveToDb();
        return;
    }
    
    const data = {
        version: '1.3.0',
        exportDate: new Date().toISOString(),
        sheets: sheets,
        theme: localStorage.getItem('theme') || 'light'
    };
    
    const jsonStr = JSON.stringify(data, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = `organaizer_backup_${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    showToast('База данных экспортирована', 'success');
}

// ==================== Импорт БД (выбор файла с автосохранением) ====================
async function importDatabase() {
    if (!window.showOpenFilePicker) {
        // Если File System Access API не поддерживается - используем старый метод
        importDatabaseLegacy();
        return;
    }
    
    try {
        const [handle] = await window.showOpenFilePicker({
            types: [{
                description: 'Organaizer Database',
                accept: { 'application/json': ['.json'] }
            }],
            multiple: false
        });
        
        dbFileHandle = handle;
        
        const file = await handle.getFile();
        const text = await file.text();
        const data = JSON.parse(text);
        
        if (!data.sheets || !Array.isArray(data.sheets)) {
            throw new Error('Неверный формат файла');
        }
        
        sheets = data.sheets;
        currentSheetId = data.currentSheetId || (sheets.length > 0 ? sheets[0].id : null);
        
        if (data.theme) {
            localStorage.setItem('theme', data.theme);
            const isDark = data.theme === 'dark';
            document.body.classList.toggle('dark-theme', isDark);
            updateThemeButton(data.theme);
        }
        
        renderSheetTabs();
        if (sheets.length > 0) {
            loadSheet(currentSheetId);
        } else {
            createDefaultSheet();
        }
        
        // Обновляем вид кнопки
        const remoteBtn = document.getElementById('remoteDbBtn');
        if (remoteBtn) {
            remoteBtn.classList.add('connected');
            remoteBtn.title = 'Файл: ' + file.name;
        }
        
        showToast('База данных загружена из: ' + file.name, 'success');
    } catch (error) {
        if (error.name !== 'AbortError') {
            console.error('Ошибка импорта:', error);
            showToast('Ошибка импорта: ' + error.message, 'error');
        }
    }
}

// ==================== Импорт БД (старый метод - без автосохранения) ====================
function importDatabaseLegacy() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    
    input.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) return;
        
        const reader = new FileReader();
        reader.onload = (event) => {
            try {
                const data = JSON.parse(event.target.result);
                
                if (!data.sheets || !Array.isArray(data.sheets)) {
                    throw new Error('Неверный формат файла');
                }
                
                sheets = data.sheets;
                currentSheetId = data.currentSheetId || (sheets.length > 0 ? sheets[0].id : null);
                
                if (data.theme) {
                    localStorage.setItem('theme', data.theme);
                    const isDark = data.theme === 'dark';
                    document.body.classList.toggle('dark-theme', isDark);
                    updateThemeButton(data.theme);
                }
                
                renderSheetTabs();
                if (sheets.length > 0) {
                    loadSheet(currentSheetId);
                } else {
                    createDefaultSheet();
                }
                
                showToast('База данных импортирована', 'success');
            } catch (error) {
                console.error('Ошибка импорта:', error);
                showToast('Ошибка импорта: неверный формат файла', 'error');
            }
        };
        reader.readAsText(file);
    });
    
    input.click();
}

// ==================== Автосохранение в файл ====================
async function autoSaveToDb() {
    if (!dbFileHandle) return;
    
    if (autoSaveTimer) clearTimeout(autoSaveTimer);
    autoSaveTimer = setTimeout(async () => {
        try {
            // Загружаем все листы с кнопками с сервера
            const allSheets = await apiRequest('/api/sheets');
            
            // Для каждого листа загружаем кнопки
            const sheetsWithButtons = [];
            for (const sheet of allSheets) {
                const fullSheet = await apiRequest(`/api/sheets/${sheet.id}`);
                sheetsWithButtons.push(fullSheet);
            }
            
            const data = {
                version: '1.3.0',
                exportDate: new Date().toISOString(),
                sheets: sheetsWithButtons,
                currentSheetId: currentSheetId,
                theme: localStorage.getItem('theme') || 'light'
            };
            
            const writable = await dbFileHandle.createWritable();
            await writable.write(JSON.stringify(data, null, 2));
            await writable.close();
        } catch (error) {
            console.error('Ошибка автосохранения:', error);
            if (error.name === 'NotAllowedError') {
                // Потеряли доступ к файлу - сбрасываем handle
                dbFileHandle = null;
                const remoteBtn = document.getElementById('remoteDbBtn');
                if (remoteBtn) {
                    remoteBtn.classList.remove('connected');
                    remoteBtn.title = 'Выбрать файл базы данных';
                }
            }
        }
    }, 1000); // Сохраняем через 1 секунду после изменения
}

// ==================== Инициализация ====================
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

async function initApp() {
    loadTheme();
    await loadVersion();
    await loadSheets();
    setupEventListeners();
}

// ==================== Управление темой ====================
function loadTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
        updateThemeButton('dark');
    } else {
        updateThemeButton('light');
    }
}

function toggleTheme() {
    const isDark = document.body.classList.toggle('dark-theme');
    const theme = isDark ? 'dark' : 'light';
    localStorage.setItem('theme', theme);
    updateThemeButton(theme);
}

function updateThemeButton(theme) {
    const btn = document.getElementById('themeToggle');
    if (btn) {
        btn.textContent = theme === 'dark' ? '☀️' : '🌙';
    }
}

function applyTheme(theme) {
    if (theme === 'dark') {
        document.body.classList.add('dark-theme');
        updateThemeButton('dark');
    } else {
        document.body.classList.remove('dark-theme');
        updateThemeButton('light');
    }
}

// ==================== API вызовы ====================
async function apiRequest(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const config = {
        headers: {
            'Content-Type': 'application/json',
        },
        ...options,
    };

    try {
        const response = await fetch(url, config);
        
        if (response.status === 204) {
            return null;
        }
        
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Ошибка запроса');
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        showToast(error.message, 'error');
        throw error;
    }
}

// ==================== Версия приложения ====================
async function loadVersion() {
    try {
        const version = await apiRequest('/api/version');
        document.getElementById('versionBadge').textContent = `v${version.version}`;
    } catch (error) {
        console.error('Не удалось загрузить версию:', error);
    }
}

// ==================== Управление листами ====================
async function loadSheets() {
    try {
        sheets = await apiRequest('/api/sheets');
        renderSheetTabs();
        
        if (sheets.length > 0) {
            if (!currentSheetId || !sheets.find(s => s.id === currentSheetId)) {
                currentSheetId = sheets[0].id;
            }
            await loadSheet(currentSheetId);
        } else {
            await createDefaultSheet();
        }
    } catch (error) {
        console.error('Не удалось загрузить листы:', error);
    }
}

async function createDefaultSheet() {
    try {
        const newSheet = await apiRequest('/api/sheets', {
            method: 'POST',
            body: JSON.stringify({
                name: 'Лист 1',
                background_color: '#ffffff'
            })
        });
        sheets.push(newSheet);
        currentSheetId = newSheet.id;
        renderSheetTabs();
        autoSaveToDb();
        await loadSheet(currentSheetId);
        showToast('Создан лист по умолчанию', 'info');
    } catch (error) {
        console.error('Не удалось создать лист по умолчанию:', error);
    }
}

async function loadSheet(sheetId) {
    try {
        const sheet = await apiRequest(`/api/sheets/${sheetId}`);
        
        const index = sheets.findIndex(s => s.id === sheetId);
        if (index !== -1) {
            sheets[index] = sheet;
        }
        
        renderSheet(sheet);
        currentSheetId = sheetId;
        updateSheetTabs();
    } catch (error) {
        console.error('Не удалось загрузить лист:', error);
    }
}

async function createSheet(name, backgroundColor) {
    try {
        const newSheet = await apiRequest('/api/sheets', {
            method: 'POST',
            body: JSON.stringify({
                name: name,
                background_color: backgroundColor
            })
        });
        sheets.push(newSheet);
        currentSheetId = newSheet.id;
        renderSheetTabs();
        await loadSheet(currentSheetId);
        showToast(`Лист "${name}" создан`, 'success');
        closeModal('addSheetModal');
        autoSaveToDb();
    } catch (error) {
        console.error('Не удалось создать лист:', error);
    }
}

async function updateSheet(sheetId, data) {
    try {
        const updatedSheet = await apiRequest(`/api/sheets/${sheetId}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
        
        const index = sheets.findIndex(s => s.id === sheetId);
        if (index !== -1) {
            sheets[index] = updatedSheet;
        }
        
        await loadSheet(sheetId);
        showToast('Лист обновлен', 'success');
        autoSaveToDb();
    } catch (error) {
        console.error('Не удалось обновить лист:', error);
    }
}

async function deleteSheet(sheetId) {
    try {
        await apiRequest(`/api/sheets/${sheetId}`, {
            method: 'DELETE'
        });
        
        sheets = sheets.filter(s => s.id !== sheetId);
        
        if (currentSheetId === sheetId) {
            currentSheetId = sheets.length > 0 ? sheets[0].id : null;
        }
        
        renderSheetTabs();
        
        if (currentSheetId) {
            await loadSheet(currentSheetId);
        } else {
            await createDefaultSheet();
        }
        
        showToast('Лист удален', 'success');
        autoSaveToDb();
        closeModal('deleteSheetModal');
    } catch (error) {
        console.error('Не удалось удалить лист:', error);
    }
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
    
    if (document.body.classList.contains('dark-theme')) {
        container.style.backgroundColor = 'var(--sheet-bg)';
    } else {
        container.style.backgroundColor = sheet.background_color || '#ffffff';
    }
    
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
        
        const addFirstBtn = document.getElementById('addFirstButtonBtn');
        if (addFirstBtn) {
            addFirstBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                openAddButtonModal();
            });
        }
    }
    
    document.querySelectorAll('.organaizer-button').forEach(btn => {
        btn.addEventListener('click', (e) => handleButtonClick(e));
        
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
async function createButton(data) {
    try {
        const newButton = await apiRequest('/api/buttons', {
            method: 'POST',
            body: JSON.stringify({
                ...data,
                sheet_id: currentSheetId
            })
        });
        
        await loadSheet(currentSheetId);
        showToast(`Кнопка "${data.title}" создана`, 'success');
        autoSaveToDb();
        closeModal('addButtonModal');
    } catch (error) {
        console.error('Не удалось создать кнопку:', error);
    }
}

async function updateButton(buttonId, data) {
    try {
        await apiRequest(`/api/buttons/${buttonId}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
        
        await loadSheet(currentSheetId);
        showToast('Кнопка обновлена', 'success');
        autoSaveToDb();
        hideEditPanel();
    } catch (error) {
        console.error('Не удалось обновить кнопку:', error);
    }
}

async function deleteButton(buttonId) {
    try {
        await apiRequest(`/api/buttons/${buttonId}`, {
            method: 'DELETE'
        });
        
        await loadSheet(currentSheetId);
        showToast('Кнопка удалена', 'success');
        autoSaveToDb();
        hideEditPanel();
    } catch (error) {
        console.error('Не удалось удалить кнопку:', error);
    }
}

async function executeCommand(command) {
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
    }
}

// ==================== Обработчики событий ====================
function handleButtonClick(e) {
    if (e.target.classList.contains('resize-handle')) {
        return;
    }
    
    const button = e.currentTarget;
    
    if (button.dataset.dragging === 'done' || button.dataset.dragging === 'true') {
        delete button.dataset.dragging;
        return;
    }
    
    const buttonId = parseInt(button.dataset.buttonId);
    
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
    const addButtonBtn = document.getElementById('addButtonBtn');
    
    if (isEditMode) {
        toggleBtn.classList.add('editing');
        modeText.textContent = 'Режим просмотра';
        if (addButtonBtn) addButtonBtn.style.display = 'inline-flex';
    } else {
        toggleBtn.classList.remove('editing');
        modeText.textContent = 'Режим редактирования';
        if (addButtonBtn) addButtonBtn.style.display = 'none';
        hideEditPanel();
        hideContextMenu();
    }
    
    if (currentSheetId) loadSheet(currentSheetId);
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
    document.getElementById('contextMenu').classList.remove('visible');
    document.getElementById('buttonContextMenu').classList.remove('visible');
    document.getElementById('sheetSpaceContextMenu').classList.remove('visible');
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
    let startX, startY, initialX, initialY;
    
    element.addEventListener('mousedown', (e) => {
        if (e.target.classList.contains('resize-handle')) return;
        if (e.button !== 0) return;
        if (!isEditMode) return;
        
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
        
        element.style.left = `${initialX + dx}px`;
        element.style.top = `${initialY + dy}px`;
    });
    
    document.addEventListener('mouseup', async (e) => {
        if (element.dataset.dragging === undefined) return;
        if (element.dataset.dragging !== 'true') {
            delete element.dataset.dragging;
            return;
        }
        
        element.classList.remove('dragging');
        
        const buttonId = parseInt(element.dataset.buttonId);
        await updateButton(buttonId, {
            position_x: element.offsetLeft,
            position_y: element.offsetTop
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
    
    const newWidth = Math.max(50, resizeStartWidth + dx);
    const newHeight = Math.max(30, resizeStartHeight + dy);
    
    resizingButton.element.style.width = `${newWidth}px`;
    resizingButton.element.style.height = `${newHeight}px`;
}

function handleResizeEnd(e) {
    if (!resizingButton) return;
    
    const newWidth = parseInt(resizingButton.element.style.width);
    const newHeight = parseInt(resizingButton.element.style.height);
    
    updateButton(resizingButton.id, {
        width: newWidth,
        height: newHeight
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

// ==================== Утилита для экранирования HTML ====================
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ==================== Setup Event Listeners ====================
function setupEventListeners() {
    // Переключатель темы
    document.getElementById('themeToggle').addEventListener('click', toggleTheme);
    
    // Экспорт БД
    const exportBtn = document.getElementById('exportDbBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', exportDatabase);
    }
    
    // Импорт БД
    const importBtn = document.getElementById('importDbBtn');
    if (importBtn) {
        importBtn.addEventListener('click', importDatabase);
    }
    
    // Выбрать файл БД (то же, что импорт - открывает системное окно выбора файла)
    const remoteBtn = document.getElementById('remoteDbBtn');
    if (remoteBtn) {
        remoteBtn.addEventListener('click', importDatabase);
    }
    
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
        if (contextMenuSheetId) openDeleteSheetModal(contextMenuSheetId);
        hideContextMenu();
    });
    
    document.getElementById('confirmDeleteSheetBtn').addEventListener('click', () => {
        if (deleteSheetId) deleteSheet(deleteSheetId);
    });
    
    document.getElementById('cancelDeleteSheetBtn').addEventListener('click', () => {
        closeModal('deleteSheetModal');
        deleteSheetId = null;
    });
    
    document.getElementById('editButtonCtxBtn').addEventListener('click', (e) => {
        e.stopPropagation();
        const btnId = contextMenuButtonId;
        hideContextMenu();
        if (btnId) showEditPanel(btnId);
    });
    
    document.getElementById('deleteButtonCtxBtn').addEventListener('click', () => {
        if (contextMenuButtonId) openDeleteButtonModal(contextMenuButtonId);
        hideContextMenu();
    });
    
    document.getElementById('confirmDeleteButtonBtn').addEventListener('click', () => {
        if (deleteButtonId) deleteButton(deleteButtonId);
    });
    
    document.getElementById('cancelDeleteButtonBtn').addEventListener('click', () => {
        closeModal('deleteButtonModal');
        deleteButtonId = null;
    });
    
    document.getElementById('createButtonCtxBtn').addEventListener('click', () => {
        openAddButtonModal();
        hideContextMenu();
    });
    
    document.addEventListener('click', (e) => {
        const editPanel = document.getElementById('editPanel');
        const editButton = e.target.closest('.organaizer-button');
        
        if (editPanel.classList.contains('visible') &&
            !editPanel.contains(e.target) &&
            !editButton) {
            hideEditPanel();
        }
    });
    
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
    
    document.getElementById('addSheetForm').addEventListener('submit', (e) => {
        e.preventDefault();
        createSheet(
            document.getElementById('addSheetNameInput').value,
            '#ffffff'
        );
    });
    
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
    
    document.getElementById('editSheetForm').addEventListener('submit', (e) => {
        e.preventDefault();
        updateSheet(currentSheetId, {
            name: document.getElementById('editSheetName').value
        });
    });
    
    document.getElementById('deleteButtonBtn').addEventListener('click', () => {
        const buttonId = parseInt(document.getElementById('editButtonId').value);
        openDeleteButtonModal(buttonId);
    });
    
    document.getElementById('cancelEditBtn').addEventListener('click', hideEditPanel);
    
    document.getElementById('cancelAddBtn').addEventListener('click', () => {
        closeModal('addButtonModal');
    });
    
    document.getElementById('cancelAddSheetBtn').addEventListener('click', () => {
        closeModal('addSheetModal');
    });
    
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) modal.classList.remove('visible');
        });
    });
}
