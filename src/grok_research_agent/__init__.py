"""Structured summarisation of papers and research notes."""

from .schema import Summary
from .summarize import summarize_text

__version__ = "0.1.0"

__all__ = ["Summary", "summarize_text", "__version__"]
