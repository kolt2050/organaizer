"""
Скрипт миграции базы данных.
Добавляет колонку text_color в таблицу buttons.
"""
import sqlite3
from pathlib import Path

def migrate():
    """Выполняет миграцию базы данных."""
    db_path = Path("/app/data/organaizer.db")
    
    if not db_path.exists():
        print(f"База данных не найдена: {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Проверяем, существует ли колонка text_color
    cursor.execute("PRAGMA table_info(buttons)")
    columns = [column[1] for column in cursor.fetchall()]
    
    if "text_color" not in columns:
        print("Добавление колонки text_color...")
        cursor.execute("ALTER TABLE buttons ADD COLUMN text_color TEXT DEFAULT '#ffffff'")
        conn.commit()
        print("Миграция успешно выполнена!")
    else:
        print("Колонка text_color уже существует.")
    
    conn.close()

if __name__ == "__main__":
    migrate()
