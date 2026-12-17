"""One spelling for every ticker, whatever the source.

Sources write share classes, preferreds, units, warrants and rights differently:

    SEC          BRK-B   ABR-PD   AAC-UN   AAC-WT   XYZ-RI
    Massive      BRK.B   ABRpD    AAC.U    AAC.WS   XYZ.RT
    Nasdaq dir.  BRK.B   ABR$D    AAC.U    AAC.W    XYZ.R
    rreichel3    BRK.B   ABR.PD / ABR.PRD
    Tiingo       BRK-B   ABR-P-D

Canonical form (CQS-like, dots): BRK.B, ABR.PRD, AAC.U, AAC.WS, XYZ.RT.
Nasdaq-listed fifth-letter suffixes (ABCDW) carry no separator and are left alone.
"""
from __future__ import annotations

import re

_VALID = re.compile(r"^[A-Z0-9][A-Z0-9.]{0,14}$")
_SUFFIX = {"UN": "U", "WT": "WS", "W": "WS", "RI": "RT", "R": "RT"}


def canonical(raw: str) -> str:
    """Canonical ticker, or "" when the text is not a ticker."""
    # Do not turn a missing CSV / parquet cell into a real symbol (NAN / NAT),
    # and do not evaluate pd.NA as a boolean.  A literal string "NAN" is still
    # allowed: symbols can legitimately happen to spell a missing-value marker.
    if raw is None or (not isinstance(raw, str) and str(raw) in {"nan", "NaT", "<NA>"}):
        return ""
    t = str(raw).strip()
    if not t:
        return ""
    t = re.sub(r"(?<=[A-Z])p(?=[A-Z]?$)", ".PR", t)          # Massive preferred: ABRpD
    t = t.upper().replace("$", ".PR").replace("-", ".").replace("/", ".").replace("^", ".PR")
    # Collapse separators before interpreting preferred suffixes. Otherwise
    # IMH-P--B becomes IMH.P.B first, then IMH.PRB only on a second pass.
    t = re.sub(r"\.{2,}", ".", t).strip(".")
    t = re.sub(r"\.P(?!R$)\.?([A-Z])$", r".PR\1", t)          # ABR.PD, ABR.P.D -> ABR.PRD
    t = re.sub(r"\.P$", ".PR", t)
    t = re.sub(r"\.PR\.", ".PR", t)
    t = re.sub(r"\.{2,}", ".", t).strip(".")
    root, _, suffix = t.partition(".")
    if suffix in _SUFFIX:
        t = f"{root}.{_SUFFIX[suffix]}"
    return t if _VALID.match(t) else ""


def split_glued(raw: str) -> tuple[str, str]:
    """'ACEL/ALFACELL CORPORATION' or 'AFFM<TAB>AFFIRMATIVE ...' -> (ticker, name)."""
    m = re.match(r"^([A-Z]{1,5})[/\t ]+(.{4,})$", str(raw or "").strip())
    return (m.group(1), m.group(2).strip()) if m else (str(raw or ""), "")
