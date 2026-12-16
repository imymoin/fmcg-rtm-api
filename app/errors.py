class DomainError(Exception):
    """A business failure with a stable machine-readable code."""

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

    @classmethod
    def not_found(cls, code: str, message: str) -> "DomainError":
        return cls(code, message, status=404)
