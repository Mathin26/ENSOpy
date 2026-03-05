"""Custom exceptions for the ENSOpy library."""


class ENSOError(Exception):
    """Base exception for ENSOpy library."""
    pass


class APIError(ENSOError):
    """Raised when an API request fails."""
    def __init__(self, message: str, status_code: int = None, api_name: str = None):
        super().__init__(message)
        self.status_code = status_code
        self.api_name = api_name

    def __str__(self):
        parts = [super().__str__()]
        if self.api_name:
            parts.append(f"API: {self.api_name}")
        if self.status_code:
            parts.append(f"Status Code: {self.status_code}")
        return " | ".join(parts)


class DataFetchError(ENSOError):
    """Raised when data cannot be fetched or parsed."""
    pass


class ConfigurationError(ENSOError):
    """Raised for invalid configuration or missing API keys."""
    pass


class AnalysisError(ENSOError):
    """Raised when ENSO analysis fails."""
    pass
