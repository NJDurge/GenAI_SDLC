"""Utility functions for generating IDs."""

import uuid


def generate_uuid() -> str:
    """Generate a new random UUID4 as a string."""
    return str(uuid.uuid4())
