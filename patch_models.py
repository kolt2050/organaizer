import re

with open(r'v:\git\organaizer\backend\models.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Add to Sheet
text = text.replace(
    'areas = relationship("Area", back_populates="sheet", cascade="all, delete-orphan")',
    'areas = relationship("Area", back_populates="sheet", cascade="all, delete-orphan")\n    # Связь с текстами (один ко многим)\n    texts = relationship("TextElement", back_populates="sheet", cascade="all, delete-orphan")'
)

# Add class TextElement at the end
text_class = """

class TextElement(Base):
    \"\"\"Модель для текстового элемента на листе.\"\"\"
    __tablename__ = "texts"

    id = Column(Integer, primary_key=True, index=True)
    sheet_id = Column(Integer, ForeignKey("sheets.id", ondelete="CASCADE"), nullable=False)
    text_content = Column(String(500), default="Новый текст")
    color = Column(String(20), default="#000000")
    font_size = Column(Integer, default=16)
    is_bold = Column(Boolean, default=False)
    position_x = Column(Integer, default=0)
    position_y = Column(Integer, default=0)

    sheet = relationship("Sheet", back_populates="texts")

    def __repr__(self):
        return f"<TextElement(id={self.id}, sheet_id={self.sheet_id})>"
"""

text += text_class

with open(r'v:\git\organaizer\backend\models.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("models.py patched.")
