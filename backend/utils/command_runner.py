"""
Модуль для запуска команд и программ на компьютере.
"""
import subprocess
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


def run_command(command: str) -> Tuple[bool, str, Optional[str]]:
    """
    Запускает команду или программу на компьютере.
    
    Args:
        command: Команда для выполнения (URL, ms-settings, путь к программе)
    
    Returns:
        Tuple[success, message, output]
            - success: True если команда выполнена успешно
            - message: Сообщение о результате
            - output: Вывод команды (если есть)
    """
    try:
        logger.info(f"Выполнение команды: {command}")
        
        # Определяем тип команды
        if command.startswith(("http://", "https://", "ms-", "file://")):
            # Для URL и специальных протоколов используем start
            result = subprocess.run(
                ["start", "", command],
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
        else:
            # Для обычных команд выполняем напрямую
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
        
        if result.returncode == 0:
            logger.info(f"Команда выполнена успешно: {command}")
            return True, f"Команда '{command}' выполнена успешно", result.stdout
        else:
            error_msg = result.stderr or f"Код возврата: {result.returncode}"
            logger.warning(f"Команда выполнена с ошибкой: {command} - {error_msg}")
            return False, f"Ошибка выполнения команды: {error_msg}", result.stderr
            
    except subprocess.TimeoutExpired:
        logger.error(f"Превышено время ожидания для команды: {command}")
        return False, "Превышено время ожидания выполнения команды", None
    except Exception as e:
        logger.error(f"Ошибка при выполнении команды {command}: {str(e)}")
        return False, f"Ошибка: {str(e)}", None
