"""
Pydantic схемы для валидации данных API.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ==================== Схемы для кнопок ====================

class ButtonBase(BaseModel):
    """Базовая схема для кнопки."""
    title: str = Field(..., min_length=1, max_length=200, description="Заголовок кнопки")
    url: Optional[str] = Field(None, description="URL или команда для запуска")
    color: str = Field(default="#007bff", pattern=r"^#[0-9A-Fa-f]{6}$", description="Цвет кнопки (hex)")
    text_color: str = Field(default="#ffffff", pattern=r"^#[0-9A-Fa-f]{6}$", description="Цвет текста (hex)")
    width: int = Field(default=150, ge=50, le=500, description="Ширина кнопки")
    height: int = Field(default=60, ge=30, le=300, description="Высота кнопки")
    position_x: int = Field(default=0, ge=0, description="Позиция по оси X")
    position_y: int = Field(default=0, ge=0, description="Позиция по оси Y")


class ButtonCreate(ButtonBase):
    """Схема для создания кнопки."""
    sheet_id: int = Field(..., gt=0, description="Идентификатор листа")


class ButtonUpdate(BaseModel):
    """Схема для обновления кнопки."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    url: Optional[str] = None
    color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    text_color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    width: Optional[int] = Field(None, ge=50, le=500)
    height: Optional[int] = Field(None, ge=30, le=300)
    position_x: Optional[int] = Field(None, ge=0)
    position_y: Optional[int] = Field(None, ge=0)


class ButtonResponse(ButtonBase):
    """Схема ответа с данными кнопки."""
    id: int
    sheet_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==================== Схемы для листов ====================

class SheetBase(BaseModel):
    """Базовая схема для листа."""
    name: str = Field(..., min_length=1, max_length=100, description="Название листа")
    background_color: str = Field(default="#ffffff", pattern=r"^#[0-9A-Fa-f]{6}$", description="Цвет фона (hex)")


class SheetCreate(SheetBase):
    """Схема для создания листа."""
    pass


class SheetUpdate(BaseModel):
    """Схема для обновления листа."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    background_color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")


class SheetResponse(SheetBase):
    """Схема ответа с данными листа."""
    id: int
    created_at: datetime
    updated_at: datetime
    buttons: List[ButtonResponse] = []

    class Config:
        from_attributes = True


# ==================== Схемы для команд ====================

class CommandRequest(BaseModel):
    """Схема запроса на выполнение команды."""
    command: str = Field(..., min_length=1, max_length=500, description="Команда для выполнения")


class CommandResponse(BaseModel):
    """Схема ответа после выполнения команды."""
    success: bool
    message: str
    output: Optional[str] = None


# ==================== Схемы для версии ====================

class VersionResponse(BaseModel):
    """Схема ответа с версией приложения."""
    version: str
    name: str
    build_date: Optional[str] = None
