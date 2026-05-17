"""
Обработчик задач с симуляцией отправки уведомлений
"""
import asyncio
import logging
from src.contracts.task import Task

logger = logging.getLogger(__name__)


class NotifyHandler:
    """
    Симулирует отправку уведомления по задаче
    """

    def __init__(self, delay: float = 0.02) -> None:
        self._delay = delay

    async def handle(self, task: Task) -> None:
        await asyncio.sleep(self._delay)
        logger.info("NOTIFY | уведомление о задаче %d: payload=%r", task.id, task.payload)
