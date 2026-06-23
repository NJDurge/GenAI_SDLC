"""General-purpose helper functions."""


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text to max_length characters.
    Adds '...' suffix when truncated.
    Useful for log messages and preview strings.
    """
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def safe_get(data: dict, *keys: str, default=None):
    """
    Safely read a nested key from a dict without KeyError.

    Example:
        safe_get(state, "analysis_output", "api_endpoints", default=[])
    """
    value = data
    for key in keys:
        if not isinstance(value, dict):
            return default
        value = value.get(key, default)
    return value
