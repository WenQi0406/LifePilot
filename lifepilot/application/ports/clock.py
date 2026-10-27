from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    # 返回带时区的当前 UTC 时间。
    def now(self) -> datetime: ...
