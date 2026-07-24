"""
decision_rule.py
----------------------------------------
Abstract base class for decision rules.
Excel Workbook Intelligence Platform
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from workbook_intelligence.decision.decision_context import DecisionContext


class DecisionRule(ABC):
    """
    Abstract base class defining the decision rule contract.

    Every decision rule inherits from DecisionRule.

    Responsibilities:
    - Define public decide(...) method
    - Provide protected extension points
    - Isolate business logic in _run()
    """

    def decide(self, context: DecisionContext) -> Optional[object]:
        """
        Execute decision rule.

        Args:
            context: DecisionContext containing all execution state.

        Returns:
            Decision object if rule triggers, None otherwise.
        """
        return self._run(context)

    @abstractmethod
    def _run(self, context: DecisionContext) -> Optional[object]:
        """
        Protected abstract method for decision rule implementation.

        Subclasses override _run() to implement business logic.

        Args:
            context: DecisionContext containing all execution state.

        Returns:
            Decision object if rule triggers, None otherwise.
        """
        pass
