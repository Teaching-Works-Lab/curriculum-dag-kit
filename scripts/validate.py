#!/usr/bin/env python3
"""Stdlib-only validator for curriculum-dag-kit baseline & revision datasets."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List


DEFAULT_PRIVACY_PATTERNS = [
    r"/Users/",
    r"C:\\\\",
    r"机械与动力工程",
    r"姜启龙",
    r"孙建军",
    r"孙立城",
]


def check_privacy_text(raw_text: str, extra_patterns: List[str] | None = None) -> List[str]:
    """Scan serialized JSON text for leaked local paths or private institutional identities."""
    errors: List[str] = []
    for pat in DEFAULT_PRIVACY_PATTERNS + (extra_patterns or []):
        if re.search(pat, raw_text):
            errors.append(f"Privacy pattern matched in dataset: {pat!r}")
    return errors


def validate_baseline(data: Dict[str, Any]) -> List[str]:
    """Validate baseline multi-dimensional perspective JSON."""
    errors: List[str] = []
    req = [
        "prog", "defaultPicks", "audit", "stats",
        "catOrder", "catLabels", "domOrder", "domLabels", "domMeta",
        "nodes", "edges",
    ]
    for k in req:
        if k not in data:
            errors.append(f"Missing top-level key: {k}")
    if errors:
        return errors

    nodes = data["nodes"]
    node_map: Dict[str, Dict[str, Any]] = {}
    for n in nodes:
        nid = n.get("id")
        if not nid:
            errors.append("Node missing non-empty id")
            continue
        if nid in node_map:
            errors.append(f"Duplicate node id: {nid}")
        node_map[nid] = n

    for idx, e in enumerate(data["edges"]):
        if not isinstance(e, list) or len(e) < 3:
            errors.append(f"Edge[{idx}] must be a list of >=3 elements")
            continue
        if e[0] not in node_map or e[1] not in node_map:
            errors.append(f"Edge[{idx}] references missing endpoint: {e[0]} -> {e[1]}")

    # Verify defaultPicks & single-pick credit sum
    pool_members: Dict[str, set] = {}
    picked_ids = set(data["defaultPicks"].values())
    for gid, picked in data["defaultPicks"].items():
        g = node_map.get(gid)
        if not g:
            errors.append(f"defaultPicks pool not found in nodes: {gid}")
            continue
        cids = set(g.get("cids") or [])
        pool_members[gid] = cids
        if picked not in cids:
            errors.append(f"defaultPicks[{gid}] = {picked} is not a member of group cids")

    all_pool_cids = set().union(*pool_members.values()) if pool_members else set()
    sel_credits = 0.0
    for n in nodes:
        if n.get("ty") != "course":
            continue
        cid = n["id"]
        if cid in all_pool_cids and cid not in picked_ids:
            continue
        sel_credits += float(n.get("cr", 0) or 0)

    expected_cr = float(data["prog"].get("curricular_credits", 0))
    if abs(sel_credits - expected_cr) > 0.01:
        errors.append(
            f"Default single-pick credit sum {sel_credits:.2f} != prog.curricular_credits {expected_cr:.2f}"
        )

    for dom in data["domOrder"]:
        if dom not in data["domLabels"] or dom not in data["domMeta"]:
            errors.append(f"Domain {dom} missing from domLabels or domMeta")

    return errors


def validate_revision(data: Dict[str, Any], allow_conflicts: bool = False) -> List[str]:
    """Validate revision comparison & sandbox DAG JSON."""
    errors: List[str] = []
    req = [
        "meta", "compare", "modules", "domains",
        "pools_2027", "pools_2025", "c27", "e27", "syl", "c25", "e25",
    ]
    for k in req:
        if k not in data:
            errors.append(f"Missing top-level key: {k}")
    if errors:
        return errors

    c27_map: Dict[str, list] = {}
    for row in data["c27"]:
        if len(row) != 14:
            errors.append(f"c27 row expected 14 fields, got {len(row)}: {row[:2]}")
            continue
        cid = row[0]
        if cid in c27_map:
            errors.append(f"Duplicate c27 id: {cid}")
        c27_map[cid] = row

    c25_map: Dict[str, list] = {}
    for row in data["c25"]:
        if len(row) != 10:
            errors.append(f"c25 row expected 10 fields, got {len(row)}: {row[:2]}")
            continue
        cid = row[0]
        if cid in c25_map:
            errors.append(f"Duplicate c25 id: {cid}")
        c25_map[cid] = row

    # Pools validation & credit/hour sum on default path
    picks27 = set()
    pool_map = {}
    for p in data["pools_2027"]:
        pool_map[p["id"]] = p
        dp = p.get("default_pick")
        if dp not in c27_map or c27_map[dp][8] != p["id"]:
            errors.append(f"pools_2027[{p['id']}] default_pick {dp!r} invalid")
        else:
            picks27.add(dp)

    tot_cr = 0.0
    tot_h = 0
    prac_h = 0
    covered_c25 = set()
    for cid, row in c27_map.items():
        for oid in row[12]:
            covered_c25.add(oid)
        if row[8] and cid not in picks27:
            continue
        tot_cr += float(row[4])
        tot_h += int(row[5])
        prac_h += int(row[6])

    p27 = data["compare"].get("p2027", {})
    if abs(tot_cr - float(p27.get("credits", -1))) > 0.01:
        errors.append(f"Selected c27 credits {tot_cr} != compare.p2027.credits {p27.get('credits')}")
    if tot_h != int(p27.get("tot_h", -1)):
        errors.append(f"Selected c27 tot_h {tot_h} != compare.p2027.tot_h {p27.get('tot_h')}")
    if prac_h != int(p27.get("prac_h", -1)):
        errors.append(f"Selected c27 prac_h {prac_h} != compare.p2027.prac_h {p27.get('prac_h')}")

    missing_lineage = sorted(set(c25_map.keys()) - covered_c25)
    if missing_lineage:
        errors.append(f"c25 courses missing from c27 from_2025 lineage: {missing_lineage}")

    # Edges & topology conflict counts
    backward_cnt = 0
    pool_conf_cnt = 0
    same_sem_pre_cnt = 0
    for idx, e in enumerate(data["e27"]):
        s, t, r = e[0], e[1], e[2]
        if s not in c27_map or t not in c27_map:
            errors.append(f"e27[{idx}] references missing course: {s} -> {t}")
            continue
        sc, tc = c27_map[s], c27_map[t]
        if sc[8] and sc[8] == tc[8]:
            pool_conf_cnt += 1
        elif sc[2] > tc[2]:
            backward_cnt += 1
        elif r == "prerequisite_of" and sc[2] == tc[2]:
            same_sem_pre_cnt += 1

    if not allow_conflicts:
        if backward_cnt or pool_conf_cnt or same_sem_pre_cnt:
            errors.append(
                f"Topology conflicts in e27: backward={backward_cnt}, "
                f"pool_conflicts={pool_conf_cnt}, same_sem_prereqs={same_sem_pre_cnt}"
            )

    # Syllabus hour integrity check
    for cid, syl in data["syl"].items():
        if cid not in c27_map:
            errors.append(f"Syllabus course id not in c27: {cid}")
            continue
        row = c27_map[cid]
        u_tot = sum(int(u[1]) + int(u[2]) for u in syl["u"])
        u_prac = sum(int(u[2]) for u in syl["u"])
        if u_tot != int(row[5]) or u_prac != int(row[6]):
            errors.append(
                f"Syllabus {cid} hour mismatch: units total={u_tot}/prac={u_prac} vs course {row[5]}/{row[6]}"
            )

    # Validate meta pbl_chain links if provided
    for item in (data["meta"].get("pbl_chain") or []):
        cid = item.get("cid")
        if cid not in data["syl"]:
            errors.append(f"meta.pbl_chain references unknown syllabus id: {cid}")

    return errors


def validate_file(mode: str, path: Path, allow_conflicts: bool = False, check_privacy: bool = True) -> List[str]:
    raw_text = path.read_text(encoding="utf-8")
    data = json.loads(raw_text)
    errors: List[str] = []
    if check_privacy:
        errors.extend(check_privacy_text(raw_text))
    if mode == "baseline":
        errors.extend(validate_baseline(data))
    elif mode == "revision":
        errors.extend(validate_revision(data, allow_conflicts=allow_conflicts))
    else:
        errors.append(f"Unknown validation mode: {mode}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["baseline", "revision"], required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--allow-conflicts", action="store_true")
    parser.add_argument("--no-privacy-check", action="store_true")
    args = parser.parse_args()

    errors = validate_file(
        args.mode,
        args.data,
        allow_conflicts=args.allow_conflicts,
        check_privacy=not args.no_privacy_check,
    )
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(f"VALIDATION PASSED ({args.mode}): {args.data}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
