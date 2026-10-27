from datetime import UTC, datetime


class SystemClock:
    # 从操作系统读取带时区的当前 UTC 时间。
    def now(self) -> datetime:
        return datetime.now(UTC)
