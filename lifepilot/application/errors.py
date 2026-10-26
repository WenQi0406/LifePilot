from uuid import UUID


class StorageError(Exception):
    """Base exception for failures exposed by storage ports."""


class ObjectAlreadyExistsError(StorageError):
    """An object cannot be added because its ID is already stored."""

    # 保存发生重复的对象标识，并生成不包含数据库细节的错误信息。
    def __init__(self, *, object_id: UUID) -> None:
        self.object_id = object_id
        super().__init__(f"Object {object_id} already exists")


class ObjectNotFoundError(StorageError):
    """An existing object required by a write operation was not found."""

    # 保存写操作没有找到的对象标识。
    def __init__(self, *, object_id: UUID) -> None:
        self.object_id = object_id
        super().__init__(f"Object {object_id} was not found")


class VersionConflictError(StorageError):
    """An object changed after the caller read it."""

    # 保存发生冲突的对象及调用方提交的预期版本。
    def __init__(self, *, object_id: UUID, expected_version: int) -> None:
        self.object_id = object_id
        self.expected_version = expected_version
        super().__init__(
            f"Object {object_id} changed after version {expected_version} was read"
        )


class StorageUnavailableError(StorageError):
    """The storage service cannot currently complete an operation."""

    # 生成不包含连接地址或底层异常正文的安全错误信息。
    def __init__(self) -> None:
        super().__init__("Storage service is unavailable")


class UnexpectedStorageError(StorageError):
    """A storage failure cannot be classified safely."""

    # 生成不猜测具体故障原因的安全错误信息。
    def __init__(self) -> None:
        super().__init__("Unexpected storage failure")
