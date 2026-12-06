class RalleStudioError(Exception):
    """Base error for the raster animation studio."""


class MissingReferenceError(RalleStudioError):
    """Raised when the locked original drawing is not available."""


class InvalidAssetError(RalleStudioError):
    """Raised when an imported image or audio file cannot be used."""


class ProjectError(RalleStudioError):
    """Raised when a production description is invalid."""


class ProductionError(RalleStudioError):
    """Raised when frames, audio or MP4 encoding fail."""
