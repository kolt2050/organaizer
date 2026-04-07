import re

with open(r'v:\git\organaizer\frontend\index.html', 'r', encoding='utf-8') as f:
    text = f.read()

# Add context menu item for texts
ctx_text = """        <!-- Контекстное меню для области текста -->
        <div class="context-menu" id="textContextMenu">
            <button class="context-menu-item" id="editTextCtxBtn">Редактировать</button>
            <button class="context-menu-item danger" id="deleteTextCtxBtn">Удалить</button>
        </div>"""
text = text.replace('<!-- Контекстное меню для пустого пространства листа -->', ctx_text + '\n        <!-- Контекстное меню для пустого пространства листа -->')

# Add "Create text" in space context menu
create_text_item = '<button class="context-menu-item" id="createTextCtxBtn">Создать текст</button>'
text = text.replace('<button class="context-menu-item" id="createAreaCtxBtn">Создать область (или зажмите мышь)</button>', create_text_item + '\n            <button class="context-menu-item" id="createAreaCtxBtn">Создать область (или зажмите мышь)</button>')

# Add Edit text section in aside
edit_text_form = """        <form id="editTextForm" style="display: none;">
            <input type="hidden" id="editTextId">
            
            <div class="form-group">
                <label for="editTextInput">Текст:</label>
                <textarea id="editTextInput" class="form-control" rows="3" style="width: 100%; padding: 10px; border: 1px solid var(--border-color); border-radius: 5px; background-color: var(--form-input-bg); color: var(--text-color); resize: vertical;"></textarea>
            </div>
            
            <div class="form-group">
                <label for="editTextColor">Цвет текста:</label>
                <input type="color" id="editTextColor" value="#000000">
            </div>
            
            <div class="form-group">
                <label for="editTextFontSize">Размер шрифта (px):</label>
                <input type="number" id="editTextFontSize" min="8" max="200" value="16">
            </div>
            
            <div class="form-group" style="display: flex; align-items: center; gap: 10px;">
                <input type="checkbox" id="editTextIsBold">
                <label for="editTextIsBold" style="margin-bottom: 0;">Жирный шрифт</label>
            </div>
            
            <div class="form-actions">
                <button type="button" class="btn btn-secondary" id="cancelTextEditBtn">Отмена</button>
                <button type="submit" class="btn btn-primary" id="saveTextBtn">Сохранить</button>
                <button type="button" class="btn btn-danger" id="deleteTextBtn">Удалить</button>
            </div>
        </form>"""

text = text.replace('<form id="editAreaForm" style="display: none;">', edit_text_form + '\n        <form id="editAreaForm" style="display: none;">')

# Update deleting modal logic, add text deletion confirmation
delete_text_modal = """    <!-- Модальное окно подтверждения удаления текста -->
    <div class="modal" id="deleteTextModal">
        <div class="modal-content">
            <h2 style="margin-bottom: 15px;">Удалить текст?</h2>
            <p style="margin-bottom: 20px;">Вы уверены, что хотите удалить этот текстовый элемент? Это действие нельзя отменить.</p>
            <div class="form-actions" style="justify-content: flex-end; margin-top: 0;">
                <button type="button" class="btn btn-secondary" id="cancelDeleteTextBtn">Отмена</button>
                <button type="button" class="btn btn-danger" id="confirmDeleteTextBtn">Удалить</button>
            </div>
        </div>
    </div>"""

text = text.replace('<!-- Модальное окно удаления области -->', delete_text_modal + '\n    <!-- Модальное окно удаления области -->')

with open(r'v:\git\organaizer\frontend\index.html', 'w', encoding='utf-8') as f:
    f.write(text)

print("index.html patched.")
