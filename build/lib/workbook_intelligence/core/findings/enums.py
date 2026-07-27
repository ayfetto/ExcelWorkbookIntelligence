from enum import Enum


class FindingCategory(Enum):
    STRUCTURAL = "Structural"
    IDENTIFIER = "Identifier"
    SCHEMA = "Schema"
    RELATIONSHIP = "Relationship"
    ENTITY = "Entity"
    QUALITY = "Quality"
    GOVERNANCE = "Governance"
    EXPLAINABILITY = "Explainability"
    PERFORMANCE = "Performance"
    OTHER = "Other"


class FindingSeverity(Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    INFO = "Info"


class FindingSource(Enum):
    UNDERSTAND_ENGINE = "UnderstandEngine"
    RULE_ENGINE = "RuleEngine"
    RELATIONSHIP_ENGINE = "RelationshipEngine"
    ENTITY_ENGINE = "EntityEngine"
    QUALITY_ENGINE = "QualityEngine"
    GOVERNANCE_ENGINE = "GovernanceEngine"
    EXPLAIN_ENGINE = "ExplainEngine"
    AI_ENGINE = "AIEngine"
    OTHER = "Other"
