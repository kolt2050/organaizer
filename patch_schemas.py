import re

with open(r'v:\git\organaizer\backend\schemas.py', 'r', encoding='utf-8') as f:
    text = f.read()

text_classes = """

# ==================== Схемы для текстовых элементов ====================

class TextBase(BaseModel):
    \"\"\"Базовая схема для текстового элемента.\"\"\"
    text_content: str = Field(default="Новый текст", description="Отображаемый текст")
    color: str = Field(default="#000000", description="Цвет текста (hex)")
    font_size: int = Field(default=16, ge=8, le=200, description="Размер шрифта")
    is_bold: bool = Field(default=False, description="Жирный шрифт")
    position_x: int = Field(default=0, ge=0, description="Позиция по оси X")
    position_y: int = Field(default=0, ge=0, description="Позиция по оси Y")


class TextCreate(TextBase):
    \"\"\"Схема для создания текстового элемента.\"\"\"
    sheet_id: int = Field(..., description="ID листа, к которому принадлежит элемент")


class TextUpdate(BaseModel):
    \"\"\"Схема для обновления текстового элемента.\"\"\"
    text_content: Optional[str] = None
    color: Optional[str] = None
    font_size: Optional[int] = Field(None, ge=8, le=200)
    is_bold: Optional[bool] = None
    position_x: Optional[int] = Field(None, ge=0)
    position_y: Optional[int] = Field(None, ge=0)


class TextResponse(TextBase):
    \"\"\"Схема ответа с данными текстового элемента.\"\"\"
    id: int
    sheet_id: int

    model_config = ConfigDict(from_attributes=True)
"""

# Insert Text schemas before SheetBase
text = text.replace("# ==================== Схемы для листов ====================", text_classes + "\n# ==================== Схемы для листов ====================")

# Add texts to SheetResponse
sheet_resp_old = """    buttons: List[ButtonResponse] = []
    areas: List[AreaResponse] = []"""
sheet_resp_new = """    buttons: List[ButtonResponse] = []
    areas: List[AreaResponse] = []
    texts: List[TextResponse] = []"""
text = text.replace(sheet_resp_old, sheet_resp_new)

with open(r'v:\git\organaizer\backend\schemas.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("schemas.py patched.")
