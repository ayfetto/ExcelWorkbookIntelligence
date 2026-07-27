"""
workbook_knowledge_model.py
----------------------------------------
Domain model for the Workbook Knowledge Model (WKM).
Excel Anomaly Detector

This module defines the WorkbookKnowledgeModel as a pure data model
that represents the workbook using metadata and profile information
already available in the application.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class SheetKnowledgeModel:
    """Representation of a single worksheet within a workbook."""

    sheet_name: str
    row_count: int
    column_count: int
    column_names: List[str]


@dataclass(frozen=True)
class WorkbookKnowledgeModel:
    """Pure data model representing a workbook and its known structure."""

    file_name: Optional[str]
    sheet_count: int
    total_rows: int
    sheets: List[SheetKnowledgeModel]
    common_columns: List[str]
    specific_columns: Dict[str, List[str]]
    metadata: Dict[str, Any] = field(default_factory=dict)
    profile: Dict[str, Any] = field(default_factory=dict)
    structural_insights: Dict[str, Any] = field(default_factory=dict)

    # The constructor itself does not perform any profiling or metadata
    # discovery. It only composes already computed workbook information.

    @classmethod
    def from_existing(
        cls,
        metadata: Dict[str, Any],
        profile: Dict[str, Any],
        file_name: Optional[str] = None,
    ) -> "WorkbookKnowledgeModel":
        """Builds a WorkbookKnowledgeModel from already computed workbook data."""
        return cls(
            file_name=file_name,
            sheet_count=len(metadata.get("sheet_names", [])),
            total_rows=metadata.get("total_rows", 0),
            sheets=[
                SheetKnowledgeModel(
                    sheet_name=sheet_name,
                    row_count=metadata["sheet_row_counts"][sheet_name],
                    column_count=len(metadata["sheet_columns"][sheet_name]),
                    column_names=metadata["sheet_columns"][sheet_name],
                )
                for sheet_name in metadata.get("sheet_names", [])
            ],
            common_columns=metadata.get("common_columns", []),
            specific_columns=metadata.get("specific_columns", {}),
            metadata=metadata,
            profile=profile,
            structural_insights=metadata.get("structural_insights", {}),
        )
