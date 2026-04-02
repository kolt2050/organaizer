"""
Модели данных SQLAlchemy для таблиц sheets и buttons.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from backend.database import Base


class Sheet(Base):
    """
    Модель листа органайзера.
    
    Атрибуты:
        id: Уникальный идентификатор листа
        name: Название листа
        background_color: Цвет фона листа (hex)
        created_at: Дата создания
        updated_at: Дата последнего обновления
        buttons: Связь с кнопками
    """
    __tablename__ = "sheets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, default="Новый лист")
    background_color = Column(String(20), default="#ffffff")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Связь с кнопками (один ко многим)
    buttons = relationship("Button", back_populates="sheet", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Sheet(id={self.id}, name='{self.name}')>"


class Button(Base):
    """
    Модель кнопки на листе органайзера.
    
    Атрибуты:
        id: Уникальный идентификатор кнопки
        sheet_id: Идентификатор листа, к которому принадлежит кнопка
        title: Заголовок кнопки
        url: URL или команда для запуска
        color: Цвет кнопки (hex)
        text_color: Цвет текста кнопки (hex)
        width: Ширина кнопки (в пикселях или процентах)
        height: Высота кнопки (в пикселях или процентах)
        position_x: Позиция по оси X
        position_y: Позиция по оси Y
        created_at: Дата создания
        updated_at: Дата последнего обновления
    """
    __tablename__ = "buttons"

    id = Column(Integer, primary_key=True, index=True)
    sheet_id = Column(Integer, ForeignKey("sheets.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False, default="Кнопка")
    url = Column(Text, nullable=True)
    color = Column(String(20), default="#007bff")
    text_color = Column(String(20), default="#ffffff")
    width = Column(Integer, default=150)
    height = Column(Integer, default=60)
    position_x = Column(Integer, default=0)
    position_y = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Связь с листом
    sheet = relationship("Sheet", back_populates="buttons")

    def __repr__(self):
        return f"<Button(id={self.id}, title='{self.title}', sheet_id={self.sheet_id})>"
