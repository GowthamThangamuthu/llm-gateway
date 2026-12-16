class LLMUnavailableError(Exception):
    """Raised when the LLM provider is unavailable."""


class LLMBadResponseError(Exception):
    """Raised when the LLM provider returns an invalid response."""
