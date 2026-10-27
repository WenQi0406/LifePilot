class DomainError(Exception):
    """Base exception for violations of domain rules."""


class InvalidDateWindowError(DomainError):
    """The end of a date window is not after its start."""


class InvalidTitleError(DomainError):
    """A life object title is empty after trimming whitespace."""


class InvalidTimestampError(DomainError):
    """A timestamp is missing timezone information."""


class InvalidEventDateError(DomainError):
    """Event date is not valid for this event."""


class InvalidConfidenceError(DomainError):
    """Confidence value is not valid for this event."""


class InvalidLifeObjectStatusTransitionError(DomainError):
    """LifeObject current status does not allow the requested transition."""


class InvalidVersionError(DomainError):
    """A persisted version does not immediately follow the current version."""
