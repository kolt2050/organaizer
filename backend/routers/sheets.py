"""
API роутер для управления листами органайзера.
"""
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Sheet, Button
from backend.schemas import SheetCreate, SheetUpdate, SheetResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/sheets", tags=["sheets"])


@router.get("", response_model=List[SheetResponse])
def get_all_sheets(db: Session = Depends(get_db)):
    """
    Получить все листы органайзера.
    
    Returns:
        List[SheetResponse]: Список всех листов с кнопками
    """
    logger.info("Получение всех листов")
    sheets = db.query(Sheet).all()
    return sheets


@router.get("/{sheet_id}", response_model=SheetResponse)
def get_sheet(sheet_id: int, db: Session = Depends(get_db)):
    """
    Получить лист по ID.
    
    Args:
        sheet_id: Идентификатор листа
        
    Returns:
        SheetResponse: Данные листа с кнопками
        
    Raises:
        HTTPException: Если лист не найден
    """
    logger.info(f"Получение листа с ID: {sheet_id}")
    sheet = db.query(Sheet).filter(Sheet.id == sheet_id).first()
    
    if not sheet:
        logger.warning(f"Лист с ID {sheet_id} не найден")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Лист с ID {sheet_id} не найден"
        )
    
    return sheet


@router.post("", response_model=SheetResponse, status_code=status.HTTP_201_CREATED)
def create_sheet(sheet_data: SheetCreate, db: Session = Depends(get_db)):
    """
    Создать новый лист.
    
    Args:
        sheet_data: Данные для создания листа
        
    Returns:
        SheetResponse: Созданный лист
    """
    logger.info(f"Создание нового листа: {sheet_data.name}")
    
    sheet = Sheet(
        name=sheet_data.name,
        background_color=sheet_data.background_color
    )
    
    db.add(sheet)
    db.commit()
    db.refresh(sheet)
    
    logger.info(f"Лист создан с ID: {sheet.id}")
    return sheet


@router.put("/{sheet_id}", response_model=SheetResponse)
def update_sheet(sheet_id: int, sheet_data: SheetUpdate, db: Session = Depends(get_db)):
    """
    Обновить данные листа.
    
    Args:
        sheet_id: Идентификатор листа
        sheet_data: Данные для обновления
        
    Returns:
        SheetResponse: Обновленный лист
        
    Raises:
        HTTPException: Если лист не найден
    """
    logger.info(f"Обновление листа с ID: {sheet_id}")
    
    sheet = db.query(Sheet).filter(Sheet.id == sheet_id).first()
    
    if not sheet:
        logger.warning(f"Лист с ID {sheet_id} не найден")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Лист с ID {sheet_id} не найден"
        )
    
    # Обновление полей
    update_data = sheet_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(sheet, field, value)
    
    db.commit()
    db.refresh(sheet)
    
    logger.info(f"Лист с ID {sheet_id} обновлен")
    return sheet


@router.delete("/{sheet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sheet(sheet_id: int, db: Session = Depends(get_db)):
    """
    Удалить лист.
    
    Args:
        sheet_id: Идентификатор листа
        
    Raises:
        HTTPException: Если лист не найден
    """
    logger.info(f"Удаление листа с ID: {sheet_id}")
    
    sheet = db.query(Sheet).filter(Sheet.id == sheet_id).first()
    
    if not sheet:
        logger.warning(f"Лист с ID {sheet_id} не найден")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Лист с ID {sheet_id} не найден"
        )
    
    db.delete(sheet)
    db.commit()
    
    logger.info(f"Лист с ID {sheet_id} удален")
