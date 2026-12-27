#!/usr/bin/env python3
"""Parse and construct production GRIM dataset filenames."""

import math
import os
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple


ROLE_FEATURED = "OPN"
ROLE_CLEAN = "FRD"
ROLES = (ROLE_FEATURED, ROLE_CLEAN)


_PARAM_RE = re.compile(r"^(-?[0-9]+(?:\.[0-9]+)?)([A-Za-z][A-Za-z0-9]*)$")


def parse_variation(name: 'str') -> 'Tuple[str, Optional[str]]':
    """``SEAL-00-01_0.010gap_OPN`` -> ("SEAL-00-01_0.010gap", "OPN").
    A name with no role marker is a delta and returns (base, None)."""
    stem = _stem(name)
    parts = stem.split("_")
    if len(parts) > 1 and parts[-1].upper() in ROLES:
        return "_".join(parts[:-1]), parts[-1].upper()
    return stem, None


def parse_base(name: 'str') -> 'Tuple[str, Dict[str, float], Dict[str, int]]':
    """``SEAL-00-01_0.010gap`` -> ("SEAL-00-01", {"gap": 0.010}, {"gap": 3}).

    The first chunk is the study id (categorical).  Every later chunk must be a
    <value><key> parameter token, so a typo is an error here rather than a
    silently-lost parameter."""
    base, _role = parse_variation(name)
    parts = base.split("_")
    study = parts[0]
    if _PARAM_RE.match(study):
        raise ValueError(f"{base}: first chunk {study!r} looks like a parameter "
                         f"token, not a study id (expected e.g. SEAL-00-01).")
    vals: 'Dict[str, float]' = {}
    decs: 'Dict[str, int]' = {}
    for tok in parts[1:]:
        m = _PARAM_RE.match(tok)
        if not m:
            raise ValueError(f"{base}: chunk {tok!r} is not <value><key> "
                             f"(e.g. 0.010gap).")
        num, key = m.group(1), m.group(2)
        if key in vals:
            raise ValueError(f"{base}: key {key!r} appears twice.")
        vals[key] = float(num)
        decs[key] = len(num.split(".")[1]) if "." in num else 0
    if not vals:
        raise ValueError(f"{base}: no parameter tokens (expected e.g. "
                         f"{study}_0.010gap).")
    return study, vals, decs


def variation_name(base: 'str', role: 'Optional[str]' = None) -> 'str':
    """base (+ optional OPN/FRD) -> a .grim filename."""
    if role is None:
        return f"{base}.grim"
    if str(role).upper() not in ROLES:
        raise ValueError(f"role must be one of {ROLES} or None, got {role!r}.")
    return f"{base}_{str(role).upper()}.grim"


def _stem(path: 'str') -> 'str':
    b = os.path.basename(str(path))
    return b[: -len(".grim")] if b.lower().endswith(".grim") else b


def pair_variants(paths: 'Sequence[str]'
                  ) -> 'Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]':
    """Match each OPN to the most-specific compatible FRD.

    Returns (pairs, unmatched).  Each pair is
    {base, study, params, decimals, featured, clean, delta_name}; unmatched
    entries carry the reason, because a lone OPN or FRD is the most common
    reason an automated library comes out short.

    Compatibility means that the study IDs match and every FRD parameter
    key/value is present in the OPN. One baseline FRD may therefore serve many
    OPN cases that carry additional feature-only variables. An exact or more
    specific baseline wins over a broader one. Equal-specificity ambiguity is
    refused instead of being resolved by filename order.
    """
    byrole: 'Dict[str, Dict[str, Dict[str, Any]]]' = {
        ROLE_FEATURED: {}, ROLE_CLEAN: {}
    }
    others: 'List[Dict[str, Any]]' = []
    for p in sorted(paths):
        base, role = parse_variation(p)
        if role is None:
            others.append({"path": str(p), "base": base,
                           "reason": "no OPN/FRD marker (already a delta?)"})
            continue
        if base in byrole[role]:
            raise ValueError(f"two {role} files for {base}: "
                             f"{os.path.basename(byrole[role][base]['path'])} and "
                             f"{os.path.basename(str(p))}.")
        study, params, decimals = parse_base(base)
        byrole[role][base] = {
            "path": str(p), "base": base, "study": study,
            "params": params, "decimals": decimals,
        }

    pairs: 'List[Dict[str, Any]]' = []
    used_clean: 'set[str]' = set()
    for base, featured in sorted(byrole[ROLE_FEATURED].items()):
        compatible = []
        for clean in byrole[ROLE_CLEAN].values():
            if clean["study"] != featured["study"]:
                continue
            if all(
                key in featured["params"]
                and math.isclose(
                    float(featured["params"][key]), float(value),
                    rel_tol=0.0, abs_tol=1e-15,
                )
                for key, value in clean["params"].items()
            ):
                compatible.append(clean)
        if not compatible:
            others.append({
                "path": featured["path"], "base": base,
                "reason": "no compatible FRD whose parameters are a subset "
                          "of this OPN",
            })
            continue
        specificity = max(len(clean["params"]) for clean in compatible)
        best = [
            clean for clean in compatible
            if len(clean["params"]) == specificity
        ]
        if len(best) != 1:
            candidates = [
                clean["base"] + "_FRD"
                for clean in sorted(best, key=lambda item: item["base"])
            ]
            raise ValueError(
                f"{base}_OPN has ambiguous equally-specific FRD baselines: "
                f"{candidates}"
            )
        clean = best[0]
        used_clean.add(clean["base"])
        pairs.append({
            "base": base,
            "study": featured["study"],
            "params": featured["params"],
            "decimals": featured["decimals"],
            "featured": featured["path"],
            "clean": clean["path"],
            "clean_base": clean["base"],
            "delta_name": variation_name(base),
        })
    for base, clean in sorted(byrole[ROLE_CLEAN].items()):
        if base not in used_clean:
            others.append({
                "path": clean["path"], "base": base,
                "reason": "FRD is not used by any compatible OPN",
            })
    return pairs, others
