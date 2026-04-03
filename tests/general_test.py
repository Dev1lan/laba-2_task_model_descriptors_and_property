import json
from datetime import datetime
from pathlib import Path

import pytest

from src.protocols import TaskSource
from src.receiver import receive_tasks
from src.sources import APISource, FileSource, GeneratorSource
from src.task import Task
from src.exceptions import (
    InvalidCreatedAtError,
    InvalidDescriptionError,
    InvalidPriorityError,
    InvalidStatusError,
    InvalidTaskIdError,
)


def test_task_creation_success() -> None:
    created_at = datetime(2026, 4, 6, 12, 0, 0)

    task = Task(
        id=1,
        description="Test task",
        priority=3,
        status="new",
        created_at=created_at,
    )

    assert task.id == 1
    assert task.description == "Test task"
    assert task.priority == 3
    assert task.status == "new"
    assert task.created_at == created_at


def test_task_creation_without_created_at() -> None:
    task = Task(
        id=1,
        description="Task without explicit datetime",
        priority=2,
        status="new",
    )

    assert isinstance(task.created_at, datetime)


def test_task_str() -> None:
    task = Task(
        id=1,
        description="Write tests",
        priority=5,
        status="new",
    )

    assert str(task) == "[new] Write tests (priority=5)"


def test_task_is_ready_property() -> None:
    task = Task(
        id=1,
        description="Ready task",
        priority=2,
        status="new",
    )

    assert task.is_ready is True
    assert task.is_completed is False


def test_task_is_completed_property() -> None:
    task = Task(
        id=1,
        description="Done task",
        priority=4,
        status="done",
    )

    assert task.is_ready is False
    assert task.is_completed is True


def test_task_invalid_id_type() -> None:
    with pytest.raises(InvalidTaskIdError, match="Task id must be an integer"):
        Task(
            id="1",  # type: ignore[arg-type]
            description="Bad id type",
            priority=3,
            status="new",
        )


def test_task_invalid_id_value() -> None:
    with pytest.raises(InvalidTaskIdError, match="Task id must be greater than 0"):
        Task(
            id=0,
            description="Bad id value",
            priority=3,
            status="new",
        )


def test_task_invalid_description_type() -> None:
    with pytest.raises(InvalidDescriptionError, match="Description must be a string"):
        Task(
            id=1,
            description=123,  # type: ignore[arg-type]
            priority=3,
            status="new",
        )


def test_task_invalid_description_empty() -> None:
    with pytest.raises(InvalidDescriptionError, match="Description must not be empty"):
        Task(
            id=1,
            description="   ",
            priority=3,
            status="new",
        )


def test_task_description_is_stripped() -> None:
    task = Task(
        id=1,
        description="   padded description   ",
        priority=3,
        status="new",
    )

    assert task.description == "padded description"


def test_task_invalid_priority_type() -> None:
    with pytest.raises(InvalidPriorityError, match="Priority must be an integer"):
        Task(
            id=1,
            description="Bad priority type",
            priority="high",  # type: ignore[arg-type]
            status="new",
        )


def test_task_invalid_priority_value() -> None:
    with pytest.raises(InvalidPriorityError, match="Priority must be between 1 and 5"):
        Task(
            id=1,
            description="Bad priority value",
            priority=10,
            status="new",
        )


def test_task_invalid_status_type() -> None:
    with pytest.raises(InvalidStatusError, match="Status must be a string"):
        Task(
            id=1,
            description="Bad status type",
            priority=3,
            status=123,  # type: ignore[arg-type]
        )


def test_task_invalid_status_value() -> None:
    with pytest.raises(InvalidStatusError, match="Status must be one of:"):
        Task(
            id=1,
            description="Bad status value",
            priority=3,
            status="unknown",
        )


def test_task_status_is_normalized() -> None:
    task = Task(
        id=1,
        description="Normalized status",
        priority=3,
        status="  IN_PROGRESS  ",
    )

    assert task.status == "in_progress"


def test_task_invalid_created_at() -> None:
    with pytest.raises(
        InvalidCreatedAtError,
        match="created_at must be a datetime instance",
    ):
        Task(
            id=1,
            description="Bad datetime",
            priority=3,
            status="new",
            created_at="2026-04-06",  # type: ignore[arg-type]
        )


def test_task_descriptor_validates_on_assignment() -> None:
    task = Task(
        id=1,
        description="Initial task",
        priority=3,
        status="new",
    )

    task.description = "Updated task"
    task.priority = 5
    task.status = "done"

    assert task.description == "Updated task"
    assert task.priority == 5
    assert task.status == "done"
    assert task.is_completed is True


def test_task_descriptor_raises_on_invalid_assignment() -> None:
    task = Task(
        id=1,
        description="Initial task",
        priority=3,
        status="new",
    )

    with pytest.raises(InvalidPriorityError, match="Priority must be between 1 and 5"):
        task.priority = 0


def test_generator_source_is_task_source() -> None:
    source = GeneratorSource(count=3)

    assert isinstance(source, TaskSource)


def test_api_source_is_task_source() -> None:
    source = APISource()

    assert isinstance(source, TaskSource)


def test_file_source_is_task_source(tmp_path: Path) -> None:
    file_path = tmp_path / "tasks.json"
    file_path.write_text(
        json.dumps(
            [{"id": 1, "payload": {"source": "file", "message": "task from file"}}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    source = FileSource(file_path)

    assert isinstance(source, TaskSource)


def test_generator_source_returns_tasks() -> None:
    source = GeneratorSource(count=3)

    tasks = list(source.get_tasks())

    assert len(tasks) == 3
    assert all(isinstance(task, Task) for task in tasks)
    assert [task.id for task in tasks] == [1, 2, 3]
    assert [task.description for task in tasks] == [
        "Generated task #1",
        "Generated task #2",
        "Generated task #3",
    ]
    assert all(task.priority == 3 for task in tasks)
    assert all(task.status == "new" for task in tasks)


def test_api_source_returns_tasks() -> None:
    source = APISource()

    tasks = list(source.get_tasks())

    assert len(tasks) == 2
    assert tasks[0].id == 101
    assert tasks[0].description == "task one"
    assert tasks[0].priority == 2
    assert tasks[0].status == "new"

    assert tasks[1].id == 102
    assert tasks[1].description == "task two"
    assert tasks[1].priority == 2
    assert tasks[1].status == "new"


def test_file_source_returns_tasks(tmp_path: Path) -> None:
    data = [
        {"id": 1, "payload": {"source": "file", "message": "alpha task"}},
        {"id": 2, "payload": {"source": "file", "message": "beta task"}},
    ]
    file_path = tmp_path / "tasks.json"
    file_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    source = FileSource(file_path)
    tasks = list(source.get_tasks())

    assert len(tasks) == 2
    assert tasks[0].id == 1
    assert tasks[0].description == "alpha task"
    assert tasks[0].priority == 1
    assert tasks[0].status == "new"

    assert tasks[1].id == 2
    assert tasks[1].description == "beta task"
    assert tasks[1].priority == 1
    assert tasks[1].status == "new"


def test_receive_tasks_with_valid_source() -> None:
    source = APISource()

    tasks = receive_tasks(source)

    assert len(tasks) == 2
    assert all(isinstance(task, Task) for task in tasks)


def test_receive_tasks_with_invalid_source() -> None:
    class InvalidSource:
        pass

    with pytest.raises(TypeError, match="Object does not satisfy TaskSource protocol"):
        receive_tasks(InvalidSource())  # type: ignore[arg-type]


def test_generator_source_negative_count() -> None:
    with pytest.raises(ValueError, match="count must be non-negative"):
        GeneratorSource(count=-1)