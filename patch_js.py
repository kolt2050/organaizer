import re

app_js_path = r'v:\git\organaizer\frontend\js\app.js'
with open(app_js_path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. State vars
text = text.replace(
    "let deleteButtonId = null;",
    "let deleteButtonId = null;\nlet contextMenuAreaId = null;\nlet deleteAreaId = null;"
)

# 2. Rendering
render_original = """    // Обработчик правого клика на пустом пространстве листа (только в режиме редактирования)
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
                ${isEditMode ? '<button class="btn btn-primary" onclick="openAddButtonModal()">Добавить первую кнопку</button>' : ''}
            </div>
        `;
    }
    
    document.querySelectorAll('.organaizer-button').forEach(btn => {"""

render_new = """    // Обработчик правого клика на пустом пространстве листа (только в режиме редактирования)
    container.oncontextmenu = (e) => {
        if (!isEditMode) return;
        if (e.target === container || e.target.classList.contains('empty-sheet-message')) {
            showSheetSpaceContextMenu(e);
        }
    };
    
    let htmlContent = '';
    
    if (sheet.areas && sheet.areas.length > 0) {
        htmlContent += sheet.areas.map(area => `
            <div class="organaizer-area ${isEditMode ? 'edit-mode' : ''}"
                 data-area-id="${area.id}"
                 style="
                     left: ${area.position_x}px;
                     top: ${area.position_y}px;
                     width: ${area.width}px;
                     height: ${area.height}px;
                     background-color: ${area.color};
                     border-radius: ${area.border_radius}px;
                 ">
                ${isEditMode ? '<div class="resize-handle se" data-area-id="' + area.id + '"></div>' : ''}
            </div>
        `).join('');
    }
    
    if (sheet.buttons && sheet.buttons.length > 0) {
        htmlContent += sheet.buttons.map(button => `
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
    }
    
    if (htmlContent) {
        container.innerHTML = htmlContent;
        if (isEditMode) {
            document.querySelectorAll('.resize-handle').forEach(handle => {
                handle.addEventListener('mousedown', handleResizeStart);
            });
        }
    } else {
        container.innerHTML = `
            <div class="empty-sheet-message">
                <p>На этом листе пока нет элементов</p>
                ${isEditMode ? '<button class="btn btn-primary" onclick="openAddButtonModal()">Добавить кнопку</button>' : ''}
            </div>
        `;
    }
    
    document.querySelectorAll('.organaizer-area').forEach(area => {
        area.addEventListener('contextmenu', (e) => {
            if (!isEditMode) return;
            e.preventDefault();
            e.stopPropagation();
            showAreaContextMenu(e, parseInt(area.dataset.areaId));
        });
        if (isEditMode) makeDraggable(area, 'area');
    });
    
    document.querySelectorAll('.organaizer-button').forEach(btn => {"""

text = text.replace(render_original, render_new)

if "makeDraggable(btn, 'button')" not in text:
    text = text.replace("makeDraggable(btn);", "makeDraggable(btn, 'button');")

# API Calls
api_calls_orig = """// ==================== Управление кнопками ===================="""
api_calls_new = """// ==================== Управление областями ====================
async function createArea(data) {
    try {
        const newArea = await apiRequest('/api/areas', {
            method: 'POST',
            body: JSON.stringify({ ...data, sheet_id: currentSheetId })
        });
        await loadSheet(currentSheetId);
        showToast('Область создана', 'success');
    } catch (error) {
        console.error('Не удалось создать область:', error);
    }
}

async function updateArea(areaId, data) {
    try {
        await apiRequest(`/api/areas/${areaId}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
        await loadSheet(currentSheetId);
        showToast('Область обновлена', 'success');
        hideEditPanel();
    } catch (error) {
        console.error('Не удалось обновить область:', error);
    }
}

async function deleteArea(areaId) {
    try {
        await apiRequest(`/api/areas/${areaId}`, {
            method: 'DELETE'
        });
        await loadSheet(currentSheetId);
        showToast('Область удалена', 'success');
        hideEditPanel();
    } catch (error) {
        console.error('Не удалось удалить область:', error);
    }
}

// ==================== Управление кнопками ===================="""
text = text.replace(api_calls_orig, api_calls_new)


# Draggable
drag_orig = """            await updateButton(buttonId, {
                position_x: element.offsetLeft,
                position_y: element.offsetTop
            });"""
drag_new = """            if (element.dataset.buttonId) {
                await updateButton(parseInt(element.dataset.buttonId), {
                    position_x: element.offsetLeft,
                    position_y: element.offsetTop
                });
            } else if (element.dataset.areaId) {
                await updateArea(parseInt(element.dataset.areaId), {
                    position_x: element.offsetLeft,
                    position_y: element.offsetTop
                });
            }"""
text = text.replace(drag_orig, drag_new)

# function makeDraggable(element) { => function makeDraggable(element, type = 'button') {
text = text.replace("function makeDraggable(element) {", "function makeDraggable(element, type = 'button') {")


# Resizing
resize_orig = """function handleResizeStart(e) {
    e.preventDefault();
    e.stopPropagation();
    
    const handle = e.target;
    const buttonId = parseInt(handle.dataset.buttonId);
    const button = handle.closest('.organaizer-button');
    
    resizingButton = {
        id: buttonId,
        element: button
    };"""

resize_new = """function handleResizeStart(e) {
    e.preventDefault();
    e.stopPropagation();
    
    const handle = e.target;
    let elementId, element, type;
    
    if (handle.dataset.buttonId) {
        elementId = parseInt(handle.dataset.buttonId);
        element = handle.closest('.organaizer-button');
        type = 'button';
    } else {
        elementId = parseInt(handle.dataset.areaId);
        element = handle.closest('.organaizer-area');
        type = 'area';
    }
    
    resizingButton = {
        id: elementId,
        element: element,
        type: type
    };"""
text = text.replace(resize_orig, resize_new)

resize_end_orig = """    updateButton(resizingButton.id, {
        width: newWidth,
        height: newHeight
    });"""
resize_end_new = """    if (resizingButton.type === 'button') {
        updateButton(resizingButton.id, { width: newWidth, height: newHeight });
    } else {
        updateArea(resizingButton.id, { width: newWidth, height: newHeight });
    }"""
text = text.replace(resize_end_orig, resize_end_new)

# Context menus
ctx_orig = """function hideContextMenu() {
    const contextMenu = document.getElementById('contextMenu');
    const buttonCtxMenu = document.getElementById('buttonContextMenu');
    const sheetSpaceCtxMenu = document.getElementById('sheetSpaceContextMenu');
    contextMenu.classList.remove('visible');
    buttonCtxMenu.classList.remove('visible');
    sheetSpaceCtxMenu.classList.remove('visible');
    contextMenuSheetId = null;
    contextMenuButtonId = null;
}"""
ctx_new = """function hideContextMenu() {
    const contextMenu = document.getElementById('contextMenu');
    const buttonCtxMenu = document.getElementById('buttonContextMenu');
    const sheetSpaceCtxMenu = document.getElementById('sheetSpaceContextMenu');
    const areaContextMenu = document.getElementById('areaContextMenu');
    contextMenu.classList.remove('visible');
    buttonCtxMenu.classList.remove('visible');
    sheetSpaceCtxMenu.classList.remove('visible');
    if (areaContextMenu) areaContextMenu.classList.remove('visible');
    contextMenuSheetId = null;
    contextMenuButtonId = null;
    contextMenuAreaId = null;
}"""
text = text.replace(ctx_orig, ctx_new)

ctx2_new = """// ==================== Контекстное меню для областей ====================
function showAreaContextMenu(event, areaId) {
    event.preventDefault();
    event.stopPropagation();
    contextMenuAreaId = areaId;
    const contextMenu = document.getElementById('areaContextMenu');
    contextMenu.style.left = event.clientX + 'px';
    contextMenu.style.top = event.clientY + 'px';
    contextMenu.classList.add('visible');
}

// ==================== Контекстное меню для кнопок ===================="""
text = text.replace("// ==================== Контекстное меню для кнопок ====================", ctx2_new)


# Edit panels
edit_panel_orig = """function showEditPanel(buttonId) {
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
}"""

edit_panel_new = """function getCurrentAreaData(areaId) {
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (sheet && sheet.areas) {
        return sheet.areas.find(a => a.id === areaId);
    }
    return null;
}

function showEditAreaPanel(areaId) {
    const areaData = getCurrentAreaData(areaId);
    if (!areaData) return;
    
    document.getElementById('editAreaForm').style.display = 'block';
    document.getElementById('editButtonForm').style.display = 'none';
    document.getElementById('editAreaSection').style.display = 'block';
    
    document.getElementById('editAreaId').value = areaId;
    
    if (areaData.color === 'transparent') {
        document.getElementById('editAreaTransparent').checked = true;
    } else {
        document.getElementById('editAreaTransparent').checked = false;
        document.getElementById('editAreaColor').value = areaData.color;
    }
    
    document.getElementById('editAreaBorderRadius').value = areaData.border_radius;
    document.getElementById('editAreaWidth').value = areaData.width;
    document.getElementById('editAreaHeight').value = areaData.height;
    
    document.getElementById('editPanel').classList.add('visible');
}

function showEditPanel(buttonId) {
    const buttonData = getCurrentButtonData(buttonId);
    if (!buttonData) return;
    
    document.getElementById('editButtonForm').style.display = 'block';
    document.getElementById('editAreaSection').style.display = 'none';
    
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
}"""
text = text.replace(edit_panel_orig, edit_panel_new)

# Modals
modals_orig = """function openDeleteButtonModal(buttonId) {
    deleteButtonId = buttonId;
    document.getElementById('deleteButtonModal').classList.add('visible');
}"""
modals_new = """function openDeleteButtonModal(buttonId) {
    deleteButtonId = buttonId;
    document.getElementById('deleteButtonModal').classList.add('visible');
}

function openDeleteAreaModal(areaId) {
    deleteAreaId = areaId;
    document.getElementById('deleteAreaModal').classList.add('visible');
}"""
text = text.replace(modals_orig, modals_new)

# Event listeners additions
listeners = """    // Закрытие панели редактирования при клике вне
    document.addEventListener('click', (e) => {
        const editPanel = document.getElementById('editPanel');
        const editButton = e.target.closest('.organaizer-button');
        const editArea = e.target.closest('.organaizer-area');
        
        if (editPanel.classList.contains('visible') &&
            !editPanel.contains(e.target) &&
            !editButton && !editArea && !e.target.closest('.context-menu')) {
            hideEditPanel();
        }
    });"""
text = text.replace("""    // Закрытие панели редактирования при клике вне
    document.addEventListener('click', (e) => {
        const editPanel = document.getElementById('editPanel');
        const editButton = e.target.closest('.organaizer-button');
        
        if (editPanel.classList.contains('visible') &&
            !editPanel.contains(e.target) &&
            !editButton) {
            hideEditPanel();
        }
    });""", listeners)

binds = """    // Контекстное меню областей
    document.getElementById('editAreaCtxBtn').addEventListener('click', (e) => {
        e.stopPropagation();
        const aId = contextMenuAreaId;
        hideContextMenu();
        if (aId) showEditAreaPanel(aId);
    });
    
    document.getElementById('deleteAreaCtxBtn').addEventListener('click', () => {
        if (contextMenuAreaId) openDeleteAreaModal(contextMenuAreaId);
        hideContextMenu();
    });
    
    // Подтверждение удаления области
    document.getElementById('confirmDeleteAreaBtn').addEventListener('click', () => {
        if (deleteAreaId) deleteArea(deleteAreaId);
        closeModal('deleteAreaModal');
    });
    
    document.getElementById('cancelDeleteAreaBtn').addEventListener('click', () => {
        closeModal('deleteAreaModal');
        deleteAreaId = null;
    });

    document.getElementById('deleteAreaBtn').addEventListener('click', () => {
        const aId = parseInt(document.getElementById('editAreaId').value);
        openDeleteAreaModal(aId);
    });
    
    document.getElementById('cancelAreaEditBtn').addEventListener('click', hideEditPanel);

    // Сохранение области
    document.getElementById('editAreaForm').addEventListener('submit', (e) => {
        e.preventDefault();
        const aId = parseInt(document.getElementById('editAreaId').value);
        const isTrans = document.getElementById('editAreaTransparent').checked;
        const col = isTrans ? 'transparent' : document.getElementById('editAreaColor').value;
        const br = parseInt(document.getElementById('editAreaBorderRadius').value);
        const w = parseInt(document.getElementById('editAreaWidth').value);
        const h = parseInt(document.getElementById('editAreaHeight').value);
        
        updateArea(aId, {
            color: col,
            border_radius: br,
            width: w,
            height: h
        });
    });

    // Рисование областей
    setupAreaDrawing();
"""

text = text.replace("""    // Форма добавления кнопки""", binds + """\n    // Форма добавления кнопки""")

drawing_code = """// ==================== Рисование областей ====================
function setupAreaDrawing() {
    const container = document.getElementById('sheetContainer');
    let isDrawingArea = false;
    let drawStartX, drawStartY;
    let drawingElement = null;

    container.addEventListener('mousedown', (e) => {
        if (!isEditMode || e.button !== 0) return;
        // Начинаем рисовать только если клик был по самому контейнеру или сообщению "пусто"
        if (e.target !== container && !e.target.classList.contains('empty-sheet-message')) return;
        
        isDrawingArea = true;
        const rect = container.getBoundingClientRect();
        drawStartX = e.clientX - rect.left + container.scrollLeft;
        drawStartY = e.clientY - rect.top + container.scrollTop;

        drawingElement = document.createElement('div');
        drawingElement.className = 'drawing-area';
        drawingElement.style.left = `${drawStartX}px`;
        drawingElement.style.top = `${drawStartY}px`;
        drawingElement.style.width = '0px';
        drawingElement.style.height = '0px';
        container.appendChild(drawingElement);
    });

    document.addEventListener('mousemove', (e) => {
        if (!isDrawingArea || !drawingElement) return;
        const rect = container.getBoundingClientRect();
        
        // Ограничиваем координаты внутри контейнера
        let currentX = e.clientX - rect.left + container.scrollLeft;
        let currentY = e.clientY - rect.top + container.scrollTop;

        const width = Math.abs(currentX - drawStartX);
        const height = Math.abs(currentY - drawStartY);
        const left = Math.min(currentX, drawStartX);
        const top = Math.min(currentY, drawStartY);
        
        drawingElement.style.width = `${width}px`;
        drawingElement.style.height = `${height}px`;
        drawingElement.style.left = `${left}px`;
        drawingElement.style.top = `${top}px`;
    });

    document.addEventListener('mouseup', (e) => {
        if (!isDrawingArea || !drawingElement) return;
        isDrawingArea = false;
        
        const width = parseInt(drawingElement.style.width) || 0;
        const height = parseInt(drawingElement.style.height) || 0;
        const left = parseInt(drawingElement.style.left) || 0;
        const top = parseInt(drawingElement.style.top) || 0;
        
        drawingElement.remove();
        drawingElement = null;
        
        // Создаем область только если она больше минимального размера
        if (width > 20 && height > 20) {
            createArea({
                width: width,
                height: height,
                position_x: left,
                position_y: top,
                color: 'transparent',
                border_radius: 0
            });
        }
    });
}
"""

if "// ==================== Рисование областей ====================" not in text:
    text = text + "\n" + drawing_code

with open(app_js_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("Patch applied.")
