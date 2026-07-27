"""
rule_metadata.py
----------------------------------------
Reusable metadata contract for business rules.
"""

from dataclasses import dataclass, field, replace
from typing import Optional, Tuple

from workbook_intelligence.core.utils.rule_result import Severity


@dataclass(frozen=True)
class RuleMetadata:
    """Self-describing metadata for a rule, independent of execution."""

    rule_id: str
    name: str
    version: str
    category: str
    severity: Severity
    description: str
    recommendation: str
    tags: Tuple[str, ...] = field(default_factory=tuple)
    enabled: bool = True
    owner: Optional[str] = None

    def with_runtime_values(
        self,
        *,
        severity: Optional[Severity] = None,
        enabled: Optional[bool] = None,
    ) -> "RuleMetadata":
        """Return metadata with configuration-level overrides applied."""
        return replace(
            self,
            severity=self.severity if severity is None else severity,
            enabled=self.enabled if enabled is None else enabled,
        )