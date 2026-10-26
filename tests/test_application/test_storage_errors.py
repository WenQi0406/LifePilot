from uuid import uuid4

import pytest

from lifepilot.application.errors import (
    ObjectAlreadyExistsError,
    ObjectNotFoundError,
    StorageError,
    StorageUnavailableError,
    UnexpectedStorageError,
    VersionConflictError,
)


# 验证重复对象错误保留对象标识，并属于统一存储错误契约。
def test_object_already_exists_error_keeps_object_id() -> None:
    object_id = uuid4()

    error = ObjectAlreadyExistsError(object_id=object_id)

    assert isinstance(error, StorageError)
    assert error.object_id == object_id
    assert str(object_id) in str(error)


# 验证写操作未找到对象时可以携带目标对象标识。
def test_object_not_found_error_keeps_object_id() -> None:
    object_id = uuid4()

    error = ObjectNotFoundError(object_id=object_id)

    assert isinstance(error, StorageError)
    assert error.object_id == object_id
    assert str(object_id) in str(error)


# 验证版本冲突只记录调用方已知的对象和预期版本。
def test_version_conflict_error_keeps_known_context() -> None:
    object_id = uuid4()

    error = VersionConflictError(object_id=object_id, expected_version=3)

    assert isinstance(error, StorageError)
    assert error.object_id == object_id
    assert error.expected_version == 3
    assert str(object_id) in str(error)
    assert "version 3" in str(error)
    assert not hasattr(error, "actual_version")


# 验证系统类存储故障只提供稳定、安全的分类消息。
@pytest.mark.parametrize(
    ("error", "expected_message"),
    [
        (StorageUnavailableError(), "Storage service is unavailable"),
        (UnexpectedStorageError(), "Unexpected storage failure"),
    ],
)
def test_system_storage_errors_use_safe_messages(
    error: StorageError,
    expected_message: str,
) -> None:
    assert str(error) == expected_message
