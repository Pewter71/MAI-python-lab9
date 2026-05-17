"""
Асинхронный исполнитель задач
"""
import asyncio
import logging
from types import TracebackType
from typing import Type
from src.contracts.task import Task
from src.contracts.task_handler import TaskHandler
from src.errors import InvalidHandlerError

logger = logging.getLogger(__name__)


class AsyncTaskExecutor:
    """
    Асинхронный исполнитель задач с пулом воркеров
    """
    def __init__(self, handlers: list[TaskHandler], workers: int = 3) -> None:
        for handler in handlers:
            if not isinstance(handler, TaskHandler):
                raise InvalidHandlerError()
        self._handlers: list[TaskHandler] = list(handlers)
        self._workers: int = workers
        self._queue: asyncio.Queue[Task | None] = asyncio.Queue()
        self._processed: int = 0
        self._errors: int = 0


    async def submit(self, task: Task) -> None:
        """Поставить одну задачу в очередь на обработку"""
        logger.debug("Задача %d добавлена в очередь", task.id)
        await self._queue.put(task)

    async def submit_many(self, tasks: list[Task]) -> None:
        """Поставить несколько задач в очередь на обработку"""
        for task in tasks:
            await self.submit(task)

    async def run(self) -> None:
        """Запустить пул воркеров и дождаться обработки всех задач в очереди"""
        worker_tasks = [
            asyncio.create_task(self._worker(), name=f"worker-{i}")
            for i in range(self._workers)
        ]
        await self._queue.join()
        for _ in range(self._workers):
            await self._queue.put(None)
        await asyncio.gather(*worker_tasks)
        logger.info(
            "Исполнитель завершил работу. Обработано: %d, ошибок: %d",
            self._processed,
            self._errors,
        )
        
    async def __aenter__(self) -> "AsyncTaskExecutor":
        """Инициализация ресурсов при входе в контекст"""
        logger.info(
            "AsyncTaskExecutor запущен (обработчиков=%d, воркеров=%d)",
            len(self._handlers),
            self._workers,
        )
        return self

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Освобождение ресурсов при выходе из контекста"""
        logger.info(
            "AsyncTaskExecutor остановлен. Обработано: %d, ошибок: %d",
            self._processed,
            self._errors,
        )

    @property
    def processed(self) -> int:
        """Количество успешно обработанных задач"""
        return self._processed

    @property
    def errors(self) -> int:
        """Количество задач, при обработке которых возникли ошибки в хотя бы одном обработчике"""
        return self._errors


    async def _worker(self) -> None:
        """Рабочий цикл одного воркера, бесконечно читает задачи из очереди"""
        while True:
            task = await self._queue.get()
            if task is None:
                self._queue.task_done()
                break
            try:
                await self._process_task(task)
            finally:
                self._queue.task_done()

    async def _process_task(self, task: Task) -> None:
        """Применить все обработчики к одной задаче"""
        task_had_error = False
        for handler in self._handlers:
            try:
                await handler.handle(task)
            except Exception as exc:
                task_had_error = True
                logger.error(
                    "Ошибка в обработчике %s для задачи %d: %s",
                    type(handler).__name__,
                    task.id,
                    exc,
                )
        if task_had_error:
            self._errors += 1
        else:
            self._processed += 1