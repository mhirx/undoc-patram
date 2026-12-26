"""The strict switch (suggestion 3): some answers always go to a person, also when the checks accept them.

These are the questions where wrong answers got through in our earlier tests: who must follow the circular, which document it changes, which document it replaces, and every rule change.
"""
from undoc_check import REVIEW
ALWAYS = ("applies_to", "amends", "replaces")
def strict(result):
    """The result with these answers and all rule changes sent to a person."""
    why = "in strict mode a person always checks this"
    return dict(result, fields=[dict(x, status=REVIEW, reason=x["reason"] or why) if x["field"] in ALWAYS else x for x in result["fields"]], changes=[dict(c, status=REVIEW, reason=c["reason"] or why) for c in result["changes"]])
