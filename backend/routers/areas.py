"""
API роутер для управления областями (areas) органайзера.
"""
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Area, Sheet
from backend.schemas import AreaCreate, AreaUpdate, AreaResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/areas", tags=["areas"])


@router.get("", response_model=List[AreaResponse])
def get_all_areas(db: Session = Depends(get_db)):
    """
    Получить все области.
    
    Returns:
        List[AreaResponse]: Список всех областей
    """
    logger.info("Получение всех областей")
    areas = db.query(Area).all()
    return areas


@router.get("/sheet/{sheet_id}", response_model=List[AreaResponse])
def get_areas_by_sheet(sheet_id: int, db: Session = Depends(get_db)):
    """
    Получить все области для конкретного листа.
    
    Args:
        sheet_id: Идентификатор листа
        
    Returns:
        List[AreaResponse]: Список областей листа
    """
    logger.info(f"Получение областей для листа с ID: {sheet_id}")
    areas = db.query(Area).filter(Area.sheet_id == sheet_id).all()
    return areas


@router.get("/{area_id}", response_model=AreaResponse)
def get_area(area_id: int, db: Session = Depends(get_db)):
    """
    Получить область по ID.
    
    Args:
        area_id: Идентификатор области
        
    Returns:
        AreaResponse: Данные области
        
    Raises:
        HTTPException: Если область не найдена
    """
    logger.info(f"Получение области с ID: {area_id}")
    area = db.query(Area).filter(Area.id == area_id).first()
    
    if not area:
        logger.warning(f"Область с ID {area_id} не найдена")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Область с ID {area_id} не найдена"
        )
    
    return area


@router.post("", response_model=AreaResponse, status_code=status.HTTP_201_CREATED)
def create_area(area_data: AreaCreate, db: Session = Depends(get_db)):
    """
    Создать новую область.
    
    Args:
        area_data: Данные для создания области
        
    Returns:
        AreaResponse: Созданная область
        
    Raises:
        HTTPException: Если лист не найден
    """
    logger.info(f"Создание новой области для листа ID: {area_data.sheet_id}")
    
    # Проверка существования листа
    sheet = db.query(Sheet).filter(Sheet.id == area_data.sheet_id).first()
    if not sheet:
        logger.warning(f"Лист с ID {area_data.sheet_id} не найден")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Лист с ID {area_data.sheet_id} не найден"
        )
    
    area = Area(
        sheet_id=area_data.sheet_id,
        color=area_data.color,
        border_radius=area_data.border_radius,
        border_width=area_data.border_width,
        border_color=area_data.border_color,
        border_style=area_data.border_style,
        width=area_data.width,
        height=area_data.height,
        position_x=area_data.position_x,
        position_y=area_data.position_y
    )
    
    db.add(area)
    db.commit()
    db.refresh(area)
    
    logger.info(f"Область создана с ID: {area.id}")
    return area


@router.put("/{area_id}", response_model=AreaResponse)
def update_area(area_id: int, area_data: AreaUpdate, db: Session = Depends(get_db)):
    """
    Обновить данные области.
    
    Args:
        area_id: Идентификатор области
        area_data: Данные для обновления
        
    Returns:
        AreaResponse: Обновленная область
        
    Raises:
        HTTPException: Если область не найдена
    """
    logger.info(f"Обновление области с ID: {area_id}")
    
    area = db.query(Area).filter(Area.id == area_id).first()
    
    if not area:
        logger.warning(f"Область с ID {area_id} не найдена")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Область с ID {area_id} не найдена"
        )
    
    # Обновление полей
    update_data = area_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(area, field, value)
    
    db.commit()
    db.refresh(area)
    
    logger.info(f"Область с ID {area_id} обновлена")
    return area


@router.delete("/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_area(area_id: int, db: Session = Depends(get_db)):
    """
    Удалить область.
    
    Args:
        area_id: Идентификатор области
        
    Raises:
        HTTPException: Если область не найдена
    """
    logger.info(f"Удаление области с ID: {area_id}")
    
    area = db.query(Area).filter(Area.id == area_id).first()
    
    if not area:
        logger.warning(f"Область с ID {area_id} не найдена")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Область с ID {area_id} не найдена"
        )
    
    db.delete(area)
    db.commit()
    
    logger.info(f"Область с ID {area_id} удалена")
