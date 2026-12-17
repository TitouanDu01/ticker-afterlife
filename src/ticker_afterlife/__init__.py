"""Ticker Afterlife: point-in-time US ticker identity.

    import ticker_afterlife as ta
    ta.resolve("S", "2004-06-01")     # Sears Roebuck
    ta.history("S")                   # Sears -> Sprint -> SentinelOne
    ta.issuer(101830)                 # every ticker Sprint used
    ta.audit(prices_df)               # flag rows whose ticker points to another company
"""
from .api import audit, audit_report, evidence, history, issuer, load, resolve
from .security import assess_security, audit_security, security_history

__all__ = ["audit", "audit_report", "evidence", "history", "issuer", "load", "resolve",
           "assess_security", "audit_security", "security_history"]
__version__ = "0.1.0"
