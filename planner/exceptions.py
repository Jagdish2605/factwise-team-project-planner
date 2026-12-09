
class PlannerError(Exception):
    """Base exception for the project planner."""
    pass


class ValidationError(PlannerError):
    """Raised when request data is invalid."""
    pass


class NotFoundError(PlannerError):
    """Raised when a requested object does not exist."""
    pass


class ConflictError(PlannerError):
    """Raised when data conflicts with existing records."""
    pass


class BusinessRuleError(PlannerError):
    """Raised when a business rule is violated."""
    pass


class ExportError(PlannerError):
    """Raised when a board report cannot be exported."""
    pass
