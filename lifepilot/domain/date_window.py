from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DateWindow:
    start_date: date
    end_date_exclusive: date

    def __post_init__(self) -> None:
        if self.start_date >= self.end_date_exclusive:
            raise ValueError("Start date must be before end date")
