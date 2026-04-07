from typing import List
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import TextElement, Sheet
from backend.schemas import TextCreate, TextUpdate, TextResponse

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("", response_model=List[TextResponse])
def get_all_texts(db: Session = Depends(get_db)):
    """Получить список всех текстовых элементов."""
    return db.query(TextElement).all()

@router.post("", response_model=TextResponse, status_code=status.HTTP_201_CREATED)
def create_text(text_data: TextCreate, db: Session = Depends(get_db)):
    """Создать новый текстовый элемент."""
    logger.info(f"Получены данные для создания текста: {text_data}")
    
    sheet = db.query(Sheet).filter(Sheet.id == text_data.sheet_id).first()
    if not sheet:
        logger.error(f"Лист с ID {text_data.sheet_id} не найден")
        raise HTTPException(status_code=404, detail="Лист не найден")

    text_item = TextElement(
        sheet_id=text_data.sheet_id,
        text_content=text_data.text_content,
        color=text_data.color,
        font_size=text_data.font_size,
        is_bold=text_data.is_bold,
        position_x=text_data.position_x,
        position_y=text_data.position_y
    )
    
    db.add(text_item)
    db.commit()
    db.refresh(text_item)
    
    return text_item


@router.put("/{text_id}", response_model=TextResponse)
def update_text(text_id: int, text_data: TextUpdate, db: Session = Depends(get_db)):
    """Обновить текстовый элемент."""
    text_item = db.query(TextElement).filter(TextElement.id == text_id).first()
    if not text_item:
        raise HTTPException(status_code=404, detail="Текст не найден")

    update_data = text_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(text_item, field, value)

    db.commit()
    db.refresh(text_item)
    return text_item


@router.delete("/{text_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_text(text_id: int, db: Session = Depends(get_db)):
    """Удалить текстовый элемент."""
    text_item = db.query(TextElement).filter(TextElement.id == text_id).first()
    if not text_item:
        raise HTTPException(status_code=404, detail="Текст не найден")
        
    db.delete(text_item)
    db.commit()
    return None
