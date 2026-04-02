"""
API роутер для выполнения команд.
"""
import logging
from fastapi import APIRouter, HTTPException, status
from backend.schemas import CommandRequest, CommandResponse
from backend.utils.command_runner import run_command

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/commands", tags=["commands"])


@router.post("/execute", response_model=CommandResponse)
def execute_command(command_request: CommandRequest):
    """
    Выполнить команду или открыть URL/программу.
    
    Args:
        command_request: Запрос с командой для выполнения
        
    Returns:
        CommandResponse: Результат выполнения команды
    """
    logger.info(f"Запрос на выполнение команды: {command_request.command}")
    
    success, message, output = run_command(command_request.command)
    
    if not success:
        logger.warning(f"Не удалось выполнить команду: {command_request.command}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    logger.info(f"Команда успешно выполнена: {command_request.command}")
    return CommandResponse(
        success=success,
        message=message,
        output=output
    )
