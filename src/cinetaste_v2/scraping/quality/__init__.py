"""
Quality gates for data validation.

This module provides strict validation for movie data:
- DateValidationGate: Validates dates from detail page headings
- DetailPageGate: Ensures every movie page is visited
- CrossValidationGate: Cross-validates dates across sources
- QualityPipeline: Orchestrates all gates with graceful degradation
"""

from cinetaste_v2.scraping.quality.gates import (
    DateValidationGate,
    DetailPageGate,
    CrossValidationGate,
    QualityPipeline,
    ValidationReport,
)

__all__ = [
    "DateValidationGate",
    "DetailPageGate",
    "CrossValidationGate",
    "QualityPipeline",
    "ValidationReport",
]
