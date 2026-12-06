"""Plain data containers (dataclasses) passed into and out of the engine. They contain no database or web code."""
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Status(str, Enum):
    GREEN = "green"       # eligible: every verified mandatory condition is satisfied
    YELLOW = "yellow"     # possibly eligible: something is missing, unclear, unverified or needs a human check
    RED = "red"           # not eligible: at least one verified mandatory condition is NOT satisfied


class Outcome(str, Enum):
    """What happened when ONE condition was checked against the citizen's answers."""
    MET = "met"
    NOT_MET = "not_met"
    MISSING = "missing"     # the citizen has not answered
    UNCLEAR = "unclear"     # the citizen answered "Not sure" / "Prefer not to say"
    PENDING = "pending"     # e.g. certificate applied for but not received yet
    INVALID = "invalid"     # the stored answer cannot be understood (bad date, wrong type...)
    MANUAL = "manual"       # a condition software cannot check (needs a human / the official office)


@dataclass(frozen=True)
class Rule:
    """One condition of a scheme, exactly as stored in the database."""
    id: Any
    field: str
    operator: str                   # eq ne in not_in gte lte between manual
    value: Any = None
    mandatory: bool = True
    verified: bool = False          # only verified rules may decide RED or GREEN
    group: str = ""                 # rules sharing a non-empty group are OR-ed; ungrouped rules are AND-ed
    synthetic: bool = False         # True = derived from the scheme record (e.g. "scheme is for residents of State X"), not a stored rule
    description_en: str = ""
    description_hi: str = ""


@dataclass(frozen=True)
class DocumentReq:
    code: str                       # matches the citizen's "documents I have" checklist; "" = cannot be matched automatically
    name_en: str
    name_hi: str = ""
    mandatory: bool = True


@dataclass(frozen=True)
class Scheme:
    key: Any
    rules: tuple = ()
    documents: tuple = ()


@dataclass
class MemberResult:
    rule_id: Any
    field: str
    operator: str
    expected: Any
    actual: Any
    outcome: Outcome


@dataclass
class ConditionResult:
    """The result for one condition = a single rule, or an OR-group of rules."""
    ids: list
    fields: list
    operator: str                   # the rule operator, or "any" for an OR-group
    outcome: Outcome
    mandatory: bool
    verified: bool
    synthetic: bool
    description_en: str
    description_hi: str
    members: list = field(default_factory=list)
    optional: bool = False


@dataclass
class DocumentCheck:
    code: str
    name_en: str
    name_hi: str
    mandatory: bool
    state: str                      # have | not_listed | manual
    # NOTE: this never influences the eligibility status - holding a document is not proof of eligibility.


@dataclass
class EvaluationResult:
    status: Status
    summary_code: str               # all_met | blocked | missing_info | manual_check | unverified_rules | no_rules
    matched: list = field(default_factory=list)
    failed: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    manual: list = field(default_factory=list)
    unverified: list = field(default_factory=list)
    documents: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)
