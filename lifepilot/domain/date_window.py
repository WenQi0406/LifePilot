from dataclasses import dataclass
from datetime import date

from lifepilot.domain.errors import InvalidDateWindowError


@dataclass(frozen=True)
class DateWindow:
    start_date: date
    end_date_exclusive: date

    def __post_init__(self) -> None:
        if self.start_date >= self.end_date_exclusive:
            raise InvalidDateWindowError("Start date must be before end date")
