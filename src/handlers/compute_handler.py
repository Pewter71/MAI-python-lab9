"""
Обработчик задач с симуляцией вычислений
"""
import asyncio
import logging
from src.contracts.task import Task

logger = logging.getLogger(__name__)


class ComputeHandler:
    """
    Симулирует вычислительную нагрузку.
    """

    def __init__(self, delay: float = 0.05) -> None:
        self._delay = delay

    async def handle(self, task: Task) -> None:
        logger.info("COMPUTE | старт задачи %d (приоритет=%d)", task.id, task.priority)
        await asyncio.sleep(self._delay * task.priority) 
        logger.info("COMPUTE | задача %d завершена", task.id)
