"""
Контракт асинхронного обработчика задач
"""
from typing import Protocol, runtime_checkable
from src.contracts.task import Task


@runtime_checkable
class TaskHandler(Protocol):
    """
    Протокол асинхронного обработчика задач
    """
    async def handle(self, task: Task) -> None:
        ...
