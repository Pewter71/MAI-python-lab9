"""
Обработчик задач с логированием
"""
import asyncio
import logging
from src.contracts.task import Task

logger = logging.getLogger(__name__)

class LogHandler:
    """
    Записывает информацию о каждой задаче в лог
    """

    async def handle(self, task: Task) -> None:
        await asyncio.sleep(0)
        logger.info("LOG | задача обработана: %r", task)
