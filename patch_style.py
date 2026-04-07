import re

with open(r'v:\git\organaizer\frontend\css\style.css', 'r', encoding='utf-8') as f:
    text = f.read()

text_classes = """
/* ==================== Текстовые элементы ==================== */
.organaizer-text {
    position: absolute;
    cursor: default;
    user-select: none;
    z-index: 15;
    white-space: pre-wrap;
    padding: 5px;
    box-sizing: border-box;
}

.organaizer-text.edit-mode {
    cursor: move;
    outline: 2px dashed rgba(0, 123, 255, 0.5);
    outline-offset: 2px;
}

.organaizer-text.edit-mode:hover {
    outline: 2px dashed rgba(0, 123, 255, 1);
}
"""

text += text_classes

with open(r'v:\git\organaizer\frontend\css\style.css', 'w', encoding='utf-8') as f:
    f.write(text)

print("style.css patched.")
