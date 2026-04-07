import re

app_js_path = r'v:\git\organaizer\frontend\js\app.js'
with open(app_js_path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. State vars
text = text.replace(
    "let deleteAreaId = null;",
    "let deleteAreaId = null;\nlet contextMenuTextId = null;\nlet deleteTextId = null;"
)

# 2. Rendering (add text to htmlContent)
render_text = """    if (sheet.texts && sheet.texts.length > 0) {
        htmlContent += sheet.texts.map(textElem => `
            <div class="organaizer-text ${isEditMode ? 'edit-mode' : ''}"
                 data-text-id="${textElem.id}"
                 style="
                     left: ${textElem.position_x}px;
                     top: ${textElem.position_y}px;
                     color: ${textElem.color};
                     font-size: ${textElem.font_size}px;
                     font-weight: ${textElem.is_bold ? 'bold' : 'normal'};
                 ">
                ${escapeHtml(textElem.text_content)}
            </div>
        `).join('');
    }
"""

text = text.replace(
    "if (sheet.buttons && sheet.buttons.length > 0) {",
    render_text + "\n    if (sheet.buttons && sheet.buttons.length > 0) {"
)

# 3. Add event listeners for texts in renderSheet
listeners_text = """    document.querySelectorAll('.organaizer-text').forEach(textElem => {
        textElem.addEventListener('contextmenu', (e) => {
            if (!isEditMode) return;
            e.preventDefault();
            e.stopPropagation();
            showTextContextMenu(e, parseInt(textElem.dataset.textId));
        });
        if (isEditMode) makeDraggable(textElem, 'text');
    });"""

text = text.replace(
    "document.querySelectorAll('.organaizer-button').forEach(btn => {",
    listeners_text + "\n    \n    document.querySelectorAll('.organaizer-button').forEach(btn => {"
)

# 4. API Calls
api_calls_text = """// ==================== Управление текстами ====================
async function createText(data) {
    try {
        await apiRequest('/api/texts', {
            method: 'POST',
            body: JSON.stringify({ ...data, sheet_id: currentSheetId })
        });
        await loadSheet(currentSheetId);
        showToast('Текст создан', 'success');
    } catch (error) {
        console.error('Не удалось создать текст:', error);
    }
}

async function updateText(textId, data) {
    try {
        await apiRequest(`/api/texts/${textId}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
        await loadSheet(currentSheetId);
        showToast('Текст обновлен', 'success');
        hideEditPanel();
    } catch (error) {
        console.error('Не удалось обновить текст:', error);
    }
}

async function deleteText(textId) {
    try {
        await apiRequest(`/api/texts/${textId}`, {
            method: 'DELETE'
        });
        await loadSheet(currentSheetId);
        showToast('Текст удален', 'success');
        hideEditPanel();
    } catch (error) {
        console.error('Не удалось удалить текст:', error);
    }
}
"""

text = text.replace(
    "// ==================== Управление кнопками ====================",
    api_calls_text + "\n// ==================== Управление кнопками ===================="
)

# 5. Drag updates
drag_new = """        if (element.dataset.buttonId) {
            await updateButton(parseInt(element.dataset.buttonId), {
                position_x: element.offsetLeft,
                position_y: element.offsetTop
            });
        } else if (element.dataset.areaId) {
            await updateArea(parseInt(element.dataset.areaId), {
                position_x: element.offsetLeft,
                position_y: element.offsetTop
            });
        } else if (element.dataset.textId) {
            await updateText(parseInt(element.dataset.textId), {
                position_x: element.offsetLeft,
                position_y: element.offsetTop
            });
        }"""
        
drag_orig = """        if (element.dataset.buttonId) {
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

# 6. hideContextMenu / showTextContextMenu
ctx_orig = """    const areaContextMenu = document.getElementById('areaContextMenu');
    contextMenu.classList.remove('visible');"""

ctx_new = """    const areaContextMenu = document.getElementById('areaContextMenu');
    const textContextMenu = document.getElementById('textContextMenu');
    contextMenu.classList.remove('visible');"""

text = text.replace(ctx_orig, ctx_new)

ctx2_orig = """    if (areaContextMenu) areaContextMenu.classList.remove('visible');
    contextMenuSheetId = null;
    contextMenuButtonId = null;
    contextMenuAreaId = null;
}"""

ctx2_new = """    if (areaContextMenu) areaContextMenu.classList.remove('visible');
    if (textContextMenu) textContextMenu.classList.remove('visible');
    contextMenuSheetId = null;
    contextMenuButtonId = null;
    contextMenuAreaId = null;
    contextMenuTextId = null;
}"""
text = text.replace(ctx2_orig, ctx2_new)


ctx3 = """// ==================== Контекстное меню для текста ====================
function showTextContextMenu(event, textId) {
    event.preventDefault();
    event.stopPropagation();
    contextMenuTextId = textId;
    const contextMenu = document.getElementById('textContextMenu');
    contextMenu.style.left = event.clientX + 'px';
    contextMenu.style.top = event.clientY + 'px';
    contextMenu.classList.add('visible');
}
"""
text = text.replace("// ==================== Контекстное меню для кнопок ====================", ctx3 + "\n// ==================== Контекстное меню для кнопок ====================")


# 7. Edit text panel
edit_text_panel = """function getCurrentTextData(textId) {
    const sheet = sheets.find(s => s.id === currentSheetId);
    if (sheet && sheet.texts) {
        return sheet.texts.find(t => t.id === textId);
    }
    return null;
}

function showEditTextPanel(textId) {
    const textData = getCurrentTextData(textId);
    if (!textData) return;
    
    document.getElementById('editTextForm').style.display = 'block';
    document.getElementById('editButtonForm').style.display = 'none';
    document.getElementById('editAreaForm').style.display = 'none';
    
    document.getElementById('editTextId').value = textId;
    document.getElementById('editTextInput').value = textData.text_content;
    document.getElementById('editTextColor').value = textData.color;
    document.getElementById('editTextFontSize').value = textData.font_size;
    document.getElementById('editTextIsBold').checked = textData.is_bold;
    
    document.getElementById('editPanel').classList.add('visible');
}
"""

text = text.replace("function showEditAreaPanel(areaId) {", edit_text_panel + "\nfunction showEditAreaPanel(areaId) {")

# hide correct forms in showEditAreaPanel / showEditButtonPanel
text = text.replace("document.getElementById('editButtonForm').style.display = 'none';", "document.getElementById('editButtonForm').style.display = 'none';\n    if (document.getElementById('editTextForm')) document.getElementById('editTextForm').style.display = 'none';")

text = text.replace("document.getElementById('editAreaSection').style.display = 'none';", "document.getElementById('editAreaSection').style.display = 'none';\n    if (document.getElementById('editTextForm')) document.getElementById('editTextForm').style.display = 'none';\n    if (document.getElementById('editAreaForm')) document.getElementById('editAreaForm').style.display = 'none';")


# 8. Modals for deletion
modals_orig = """function openDeleteAreaModal(areaId) {
    deleteAreaId = areaId;
    document.getElementById('deleteAreaModal').classList.add('visible');
}"""

modals_new = """function openDeleteAreaModal(areaId) {
    deleteAreaId = areaId;
    document.getElementById('deleteAreaModal').classList.add('visible');
}

function openDeleteTextModal(textId) {
    deleteTextId = textId;
    document.getElementById('deleteTextModal').classList.add('visible');
}"""

text = text.replace(modals_orig, modals_new)

# 9. Outside clicks for editPanel
text = text.replace("const editArea = e.target.closest('.organaizer-area');", "const editArea = e.target.closest('.organaizer-area');\n        const editText = e.target.closest('.organaizer-text');")
text = text.replace("!editButton && !editArea && !e.target.closest('.context-menu')) {", "!editButton && !editArea && !editText && !e.target.closest('.context-menu')) {")

# 10. Event listeners bindings
bindings = """    // Тексты: Контекстное меню
    document.getElementById('editTextCtxBtn').addEventListener('click', (e) => {
        e.stopPropagation();
        const tId = contextMenuTextId;
        hideContextMenu();
        if (tId) showEditTextPanel(tId);
    });
    
    document.getElementById('deleteTextCtxBtn').addEventListener('click', () => {
        if (contextMenuTextId) openDeleteTextModal(contextMenuTextId);
        hideContextMenu();
    });
    
    // Создание текста
    document.getElementById('createTextCtxBtn').addEventListener('click', (e) => {
        // Создаем дефолтный текст в позиции контекстного меню
        const menu = document.getElementById('sheetSpaceContextMenu');
        const container = document.getElementById('sheetContainer');
        const rect = container.getBoundingClientRect();
        
        let x = parseInt(menu.style.left) - rect.left + container.scrollLeft;
        let y = parseInt(menu.style.top) - rect.top + container.scrollTop;
        if (x < 0) x = 50;
        if (y < 0) y = 50;

        createText({
            text_content: "Новый текст",
            color: "#000000",
            font_size: 16,
            is_bold: false,
            position_x: x,
            position_y: y
        });
        hideContextMenu();
    });
    
    // Подтверждение удаления
    document.getElementById('confirmDeleteTextBtn').addEventListener('click', () => {
        if (deleteTextId) deleteText(deleteTextId);
        closeModal('deleteTextModal');
    });
    
    document.getElementById('cancelDeleteTextBtn').addEventListener('click', () => {
        closeModal('deleteTextModal');
        deleteTextId = null;
    });

    document.getElementById('deleteTextBtn').addEventListener('click', () => {
        const tId = parseInt(document.getElementById('editTextId').value);
        openDeleteTextModal(tId);
    });
    
    document.getElementById('cancelTextEditBtn').addEventListener('click', hideEditPanel);

    // Сохранение текста
    document.getElementById('editTextForm').addEventListener('submit', (e) => {
        e.preventDefault();
        const tId = parseInt(document.getElementById('editTextId').value);
        updateText(tId, {
            text_content: document.getElementById('editTextInput').value,
            color: document.getElementById('editTextColor').value,
            font_size: parseInt(document.getElementById('editTextFontSize').value),
            is_bold: document.getElementById('editTextIsBold').checked
        });
    });
"""

text = text.replace("// Форма добавления кнопки", bindings + "\n    // Форма добавления кнопки")

with open(app_js_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("app.js patched.")
