from collections.abc import Iterable
from enum import StrEnum

MAX_IMPORTANT_FOR_APPROVAL = 3


class Severity(StrEnum):
  CRITICAL = "critical"
  IMPORTANT = "important"
  GOOD_PRACTICE = "good_practice"
  SUGGESTION = "suggestion"


class Verdict(StrEnum):
  APPROVE = "APPROVE"
  APPROVE_WITH_CAVEATS = "APPROVE_WITH_CAVEATS"
  REQUEST_CHANGES = "REQUEST_CHANGES"


def decide_verdict(severities: Iterable[Severity]) -> Verdict:
  count_critical = 0
  count_important = 0

  for severity in severities:
    if severity == Severity.CRITICAL:
      count_critical += 1
    elif severity == Severity.IMPORTANT:
      count_important += 1

  if count_critical >= 1 or count_important > MAX_IMPORTANT_FOR_APPROVAL:
    return Verdict.REQUEST_CHANGES

  if count_important >= 1:
    return Verdict.APPROVE_WITH_CAVEATS

  return Verdict.APPROVE
