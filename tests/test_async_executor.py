"""
Тесты для AsyncTaskExecutor
"""
import asyncio
import pytest
from src.contracts.task import Task
from src.contracts.task_handler import TaskHandler
from src.async_executor import AsyncTaskExecutor
from src.errors import InvalidHandlerError
from src.handlers.log_handler import LogHandler
from src.handlers.compute_handler import ComputeHandler
from src.handlers.notify_handler import NotifyHandler


def _make_task(id: int, payload: str = "test", priority: int = 3, status: str = "pending") -> Task:
    return Task(id=id, payload=payload, priority=priority, status=status)


class _RecordingHandler:
    """Тестовый обработчик, запоминающий обработанные задачи"""
    def __init__(self) -> None:
        self.handled: list[Task] = []

    async def handle(self, task: Task) -> None:
        self.handled.append(task)


class _FailingHandler:
    """Тестовый обработчик, который всегда выбрасывает исключение"""
    async def handle(self, task: Task) -> None:
        raise RuntimeError("Ошибка обработки задачи")


class _NotAHandler:
    """Объект, не реализующий протокол TaskHandler"""
    pass


def test_task_handler_protocol_success():
    """_RecordingHandler реализует протокол TaskHandler"""
    handler = _RecordingHandler()
    assert isinstance(handler, TaskHandler)


def test_task_handler_protocol_not_success():
    """_NotAHandler не реализует протокол TaskHandler"""
    obj = _NotAHandler()
    assert not isinstance(obj, TaskHandler)


def test_log_handler_protocol_success():
    """LogHandler реализует протокол TaskHandler"""
    assert isinstance(LogHandler(), TaskHandler)


def test_compute_handler_protocol_success():
    """ComputeHandler реализует протокол TaskHandler"""
    assert isinstance(ComputeHandler(), TaskHandler)


def test_notify_handler_protocol_success():
    """NotifyHandler реализует протокол TaskHandler"""
    assert isinstance(NotifyHandler(), TaskHandler)


def test_executor_invalid_handler_raises():
    """Передача объекта без протокола TaskHandler вызывает InvalidHandlerError"""
    with pytest.raises(InvalidHandlerError):
        AsyncTaskExecutor(handlers=[_NotAHandler()])


def test_executor_initial_state():
    """Начальное состояние счётчиков"""
    executor = AsyncTaskExecutor(handlers=[_RecordingHandler()])
    assert executor.processed == 0
    assert executor.errors == 0


def test_executor_all_tasks():
    """Все задачи обрабатываются ровно один раз"""
    async def _run():
        handler = _RecordingHandler()
        tasks = [_make_task(i) for i in range(5)]
        executor = AsyncTaskExecutor(handlers=[handler], workers=2)
        await executor.submit_many(tasks)
        await executor.run()
        return handler, executor

    handler, executor = asyncio.run(_run())
    assert len(handler.handled) == 5
    assert executor.processed == 5
    assert executor.errors == 0


def test_executor_single_task():
    """Одна задача обрабатывается корректно"""
    async def _run():
        handler = _RecordingHandler()
        executor = AsyncTaskExecutor(handlers=[handler], workers=1)
        await executor.submit(_make_task(42))
        await executor.run()
        return handler

    handler = asyncio.run(_run())
    assert len(handler.handled) == 1
    assert handler.handled[0].id == 42


def test_executor_empty_queue():
    """Исполнитель корректно завершает работу с пустой очередью"""
    async def _run():
        executor = AsyncTaskExecutor(handlers=[_RecordingHandler()], workers=2)
        await executor.run()
        return executor

    executor = asyncio.run(_run())
    assert executor.processed == 0
    assert executor.errors == 0


def test_executor_failing_handler_counts_errors():
    """Тест: ошибка в обработчике фиксируется в счётчике errors."""
    async def _run():
        executor = AsyncTaskExecutor(handlers=[_FailingHandler()], workers=1)
        await executor.submit_many([_make_task(i) for i in range(3)])
        await executor.run()
        return executor

    executor = asyncio.run(_run())
    assert executor.errors == 3
    assert executor.processed == 0


def test_executor_partial_failure():
    """Ошибка в одном обработчике не останавливает другие"""
    async def _run():
        good = _RecordingHandler()
        executor = AsyncTaskExecutor(handlers=[_FailingHandler(), good], workers=1)
        await executor.submit(_make_task(1))
        await executor.run()
        return good, executor

    good, executor = asyncio.run(_run())
    assert len(good.handled) == 1
    assert executor.errors == 1


def test_executor_context_manager_returns_self():
    """__aenter__ возвращает сам объект исполнителя"""
    async def _run():
        executor = AsyncTaskExecutor(handlers=[_RecordingHandler()])
        result = await executor.__aenter__()
        await executor.__aexit__(None, None, None)
        return result is executor

    assert asyncio.run(_run())


def test_notify_handler_does_not_raise():
    """NotifyHandler не выбрасывает исключений при нормальной задаче"""
    async def _run():
        await NotifyHandler().handle(_make_task(7))

    asyncio.run(_run())