"""A Risk: an event that may happen, the kind of work item whose ids are written `R-0001`."""

from flowgraph.risk.model import RISK, is_risk_id, make_risk_id

__all__ = ["RISK", "is_risk_id", "make_risk_id"]
