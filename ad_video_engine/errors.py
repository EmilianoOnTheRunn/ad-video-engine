class AdGenError(Exception):
    """Base application error with user-facing message."""


class BriefValidationError(AdGenError):
    """Raised when a promotion brief is missing required fields."""


class PlannerError(AdGenError):
    """Raised when the planning backend cannot generate a campaign."""


class RenderError(AdGenError):
    """Raised when video rendering fails."""
