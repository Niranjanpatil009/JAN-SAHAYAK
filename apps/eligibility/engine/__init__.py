"""
JAN SAHAYAK ELIGIBILITY ENGINE  -  pure Python, NO Django imports (a test enforces this).

    facts (what the citizen told us)  +  scheme (rules read from the database)   ->   GREEN / YELLOW / RED with reasons

Why pure Python?  The engine can be unit-tested in milliseconds, reused from a script, an API or a notebook, and - most importantly -
no AI model ever decides eligibility: the decision is plain, auditable if/else logic.
"""
from .evaluate import check_documents, evaluate_condition, evaluate_rule, evaluate_scheme
from .facts import build_facts
from .operators import apply_operator
from .types import (ConditionResult, DocumentCheck, DocumentReq, EvaluationResult, MemberResult, Outcome, Rule, Scheme, Status)

ENGINE_VERSION = 1      # bump when the decision logic changes: stored results with an older version are recalculated automatically

__all__ = ["ENGINE_VERSION", "apply_operator", "build_facts", "check_documents", "evaluate_condition", "evaluate_rule", "evaluate_scheme",
           "ConditionResult", "DocumentCheck", "DocumentReq", "EvaluationResult", "MemberResult", "Outcome", "Rule", "Scheme", "Status"]
