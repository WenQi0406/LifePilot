class DomainError(Exception):
    """Base exception for violations of domain rules."""


class InvalidDateWindowError(DomainError):
    """The end of a date window is not after its start."""
