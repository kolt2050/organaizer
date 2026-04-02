"""
API роутер для управления кнопками органайзера.
"""
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Button, Sheet
from backend.schemas import ButtonCreate, ButtonUpdate, ButtonResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/buttons", tags=["buttons"])


@router.get("", response_model=List[ButtonResponse])
def get_all_buttons(db: Session = Depends(get_db)):
    """
    Получить все кнопки.
    
    Returns:
        List[ButtonResponse]: Список всех кнопок
    """
    logger.info("Получение всех кнопок")
    buttons = db.query(Button).all()
    return buttons


@router.get("/sheet/{sheet_id}", response_model=List[ButtonResponse])
def get_buttons_by_sheet(sheet_id: int, db: Session = Depends(get_db)):
    """
    Получить все кнопки для конкретного листа.
    
    Args:
        sheet_id: Идентификатор листа
        
    Returns:
        List[ButtonResponse]: Список кнопок листа
    """
    logger.info(f"Получение кнопок для листа с ID: {sheet_id}")
    buttons = db.query(Button).filter(Button.sheet_id == sheet_id).all()
    return buttons


@router.get("/{button_id}", response_model=ButtonResponse)
def get_button(button_id: int, db: Session = Depends(get_db)):
    """
    Получить кнопку по ID.
    
    Args:
        button_id: Идентификатор кнопки
        
    Returns:
        ButtonResponse: Данные кнопки
        
    Raises:
        HTTPException: Если кнопка не найдена
    """
    logger.info(f"Получение кнопки с ID: {button_id}")
    button = db.query(Button).filter(Button.id == button_id).first()
    
    if not button:
        logger.warning(f"Кнопка с ID {button_id} не найдена")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Кнопка с ID {button_id} не найдена"
        )
    
    return button


@router.post("", response_model=ButtonResponse, status_code=status.HTTP_201_CREATED)
def create_button(button_data: ButtonCreate, db: Session = Depends(get_db)):
    """
    Создать новую кнопку.
    
    Args:
        button_data: Данные для создания кнопки
        
    Returns:
        ButtonResponse: Созданная кнопка
        
    Raises:
        HTTPException: Если лист не найден
    """
    logger.info(f"Создание новой кнопки: {button_data.title}")
    
    # Проверка существования листа
    sheet = db.query(Sheet).filter(Sheet.id == button_data.sheet_id).first()
    if not sheet:
        logger.warning(f"Лист с ID {button_data.sheet_id} не найден")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Лист с ID {button_data.sheet_id} не найден"
        )
    
    button = Button(
        sheet_id=button_data.sheet_id,
        title=button_data.title,
        url=button_data.url,
        color=button_data.color,
        text_color=button_data.text_color,
        width=button_data.width,
        height=button_data.height,
        position_x=button_data.position_x,
        position_y=button_data.position_y
    )
    
    db.add(button)
    db.commit()
    db.refresh(button)
    
    logger.info(f"Кнопка создана с ID: {button.id}")
    return button


@router.put("/{button_id}", response_model=ButtonResponse)
def update_button(button_id: int, button_data: ButtonUpdate, db: Session = Depends(get_db)):
    """
    Обновить данные кнопки.
    
    Args:
        button_id: Идентификатор кнопки
        button_data: Данные для обновления
        
    Returns:
        ButtonResponse: Обновленная кнопка
        
    Raises:
        HTTPException: Если кнопка не найдена
    """
    logger.info(f"Обновление кнопки с ID: {button_id}")
    
    button = db.query(Button).filter(Button.id == button_id).first()
    
    if not button:
        logger.warning(f"Кнопка с ID {button_id} не найдена")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Кнопка с ID {button_id} не найдена"
        )
    
    # Обновление полей
    update_data = button_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(button, field, value)
    
    db.commit()
    db.refresh(button)
    
    logger.info(f"Кнопка с ID {button_id} обновлена")
    return button


@router.delete("/{button_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_button(button_id: int, db: Session = Depends(get_db)):
    """
    Удалить кнопку.
    
    Args:
        button_id: Идентификатор кнопки
        
    Raises:
        HTTPException: Если кнопка не найдена
    """
    logger.info(f"Удаление кнопки с ID: {button_id}")
    
    button = db.query(Button).filter(Button.id == button_id).first()
    
    if not button:
        logger.warning(f"Кнопка с ID {button_id} не найдена")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Кнопка с ID {button_id} не найдена"
        )
    
    db.delete(button)
    db.commit()
    
    logger.info(f"Кнопка с ID {button_id} удалена")
