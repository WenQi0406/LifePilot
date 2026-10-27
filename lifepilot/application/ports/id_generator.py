from typing import Protocol
from uuid import UUID


class IdGenerator(Protocol):
    # 生成一个新的内部对象标识。
    def new_id(self) -> UUID: ...
