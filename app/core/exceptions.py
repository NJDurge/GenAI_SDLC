"""
exceptions.py
-------------
Custom exception classes for the application.

Having specific exception types means:
  - We can handle them differently in the API layer
  - Error messages are clear and meaningful
  - No raw Python exceptions bubble up to users
"""


class AppBaseException(Exception):
    """Base class for all custom app exceptions."""

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class WorkflowNotFoundException(AppBaseException):
    """Raised when a requested workflow does not exist in the DB."""
    pass


class WorkflowAlreadyRunningException(AppBaseException):
    """Raised when trying to start a workflow that is already running."""
    pass


class AgentExecutionException(AppBaseException):
    """Raised when an agent fails during its execution."""

    def __init__(self, agent_name: str, message: str, details: dict | None = None):
        self.agent_name = agent_name
        super().__init__(
            message=f"Agent '{agent_name}' failed: {message}",
            details=details,
        )


class LLMProviderException(AppBaseException):
    """Raised when the LLM provider (DIAL) returns an error."""
    pass


class LLMTimeoutException(LLMProviderException):
    """Raised when an LLM API call times out."""
    pass


class DatabaseException(AppBaseException):
    """Raised when a database operation fails unexpectedly."""
    pass


class CacheException(AppBaseException):
    """Raised when a Redis operation fails."""
    pass


class ValidationException(AppBaseException):
    """Raised when input data fails business-level validation."""
    pass


class ConfigurationException(AppBaseException):
    """Raised when a required configuration value is missing."""
    pass
