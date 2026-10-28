from typing import Protocol
from uuid import UUID


class EventMatchFinder(Protocol):
    # 在指定用户范围内查找已关联同一可信输入记录的 Event。
    def find_by_input_record_id(
        self,
        *,
        user_id: UUID,
        input_record_id: UUID,
    ) -> UUID | None: ...

    # 在指定用户范围内查找标题相同的潜在 Event。
    def find_by_title(self, *, user_id: UUID, title: str) -> tuple[UUID, ...]: ...
