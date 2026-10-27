from datetime import UTC, datetime

from lifepilot.application.ports.clock import Clock
from lifepilot.infrastructure.clock import SystemClock

FIXED_TIME = datetime(2026, 10, 27, 8, 0, tzinfo=UTC)


class FixedClock:
    # 保存测试指定的时间，避免测试依赖真实时间流逝。
    def __init__(self, current_time: datetime) -> None:
        self._current_time = current_time

    # 每次都返回测试预先指定的同一时间。
    def now(self) -> datetime:
        return self._current_time


# 验证测试时钟无需继承 Protocol 也能满足 Clock 接口。
def test_fixed_clock_matches_clock_port() -> None:
    clock: Clock = FixedClock(FIXED_TIME)

    assert clock.now() == FIXED_TIME


# 验证真实时钟返回当前范围内带 UTC 时区的时间。
def test_system_clock_returns_current_utc_time() -> None:
    clock: Clock = SystemClock()
    before = datetime.now(UTC)

    current_time = clock.now()

    after = datetime.now(UTC)
    assert before <= current_time <= after
    assert current_time.tzinfo is UTC
