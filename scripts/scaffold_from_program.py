#!/usr/bin/env python3
"""Scaffold starter domain-mapping & baseline-draft JSON from *-syllabus/data/program.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List


CAT_LABELS = {
    "general_required": "通识必修课",
    "general_elective": "通识选修课",
    "discipline_foundation": "学科基础类",
    "professional_required": "专业必修课",
    "professional_elective": "专业选修课",
    "concentrated_practice": "集中实践环节",
    "innovation_entrepreneurship": "创新创业与自主类",
}

DEFAULT_DOMAINS = [
    {"id": "DOM-DRAWING", "title": "制图与数字化设计", "st": "制图与CAD", "ig": 0, "ci": 1},
    {"id": "DOM-MECH", "title": "机械基础与力学", "st": "机械与力学", "ig": 0, "ci": 2},
    {"id": "DOM-MFG", "title": "制造工艺与加工", "st": "制造工艺", "ig": 0, "ci": 3},
    {"id": "DOM-MECHATRONICS", "title": "机电控制与自动化", "st": "机电控制", "ig": 0, "ci": 4},
    {"id": "DOM-SW", "title": "软件编程与数据计算", "st": "软件与数据", "ig": 0, "ci": 1},
    {"id": "DOM-AI", "title": "智能感知、诊断与AI", "st": "感知与AI", "ig": 0, "ci": 6},
    {"id": "DOM-CAPSTONE", "title": "专业导论与综合实践", "st": "导论与综合", "ig": 0, "ci": 3},
    {"id": "DOM-MATH", "title": "数理基础", "st": "数理基础", "ig": 0, "ci": 6},
    {"id": "DOM-GEN", "title": "公共通识与素质", "st": "公共通识", "ig": 1, "ci": 4},
]


def guess_initial_domain(course: Dict[str, Any]) -> str:
    """Initial heuristic placeholder ONLY — must be manually audited against syllabus content."""
    cat = course.get("category", "")
    title = course.get("title", "")
    if cat in ("general_required", "general_elective"):
        if any(k in title for k in ("高等数学", "线性代数", "概率论", "大学物理")):
            return "DOM-MATH"
        return "DOM-GEN"
    if any(k in title for k in ("高等数学", "线性代数", "概率论", "大学物理")):
        return "DOM-MATH"
    if any(k in title for k in ("Python", "C&C++", "程序设计", "数据库", "软件", "Linux")):
        return "DOM-SW"
    if any(k in title for k in ("制图", "CAD", "图学")):
        return "DOM-DRAWING"
    if any(k in title for k in ("实践", "实习", "毕业设计", "导论", "专创")):
        return "DOM-CAPSTONE"
    return "DOM-MECH"


def scaffold(program_path: Path, out_dir: Path) -> None:
    prog_data = json.loads(program_path.read_text(encoding="utf-8"))
    p_info = prog_data.get("program", {})
    courses = prog_data.get("courses", [])
    groups = prog_data.get("course_groups", [])
    relations = prog_data.get("relations", [])

    # 1. Domain mapping template (human/AI syllabus audit required before publishing)
    domain_mapping = {
        "major": p_info.get("major", ""),
        "code": p_info.get("code", ""),
        "domains": DEFAULT_DOMAINS,
        "course_domains": [
            {
                "id": c["id"],
                "title": c["title"],
                "semester": c.get("semester"),
                "category": c.get("category"),
                "suggested_dom": guess_initial_domain(c),
                "classification_rationale": "待核对课程大纲实际授课内容后确认",
            }
            for c in courses
        ],
    }

    # 2. Detect elective pools (multi-choose-one groups) vs series groups
    pool_groups = [
        g for g in groups
        if g.get("id", "").startswith("SEL-") or "选" in g.get("title", "")
    ]
    default_picks = {
        g["id"]: g["course_ids"][0]
        for g in pool_groups
        if g.get("course_ids")
    }

    nodes: List[Dict[str, Any]] = []
    for o in prog_data.get("training_objectives", []):
        nodes.append({"id": o["id"], "ty": "objective", "t": o.get("title", o["id"]), "d": o.get("description", "")})
    for gr in prog_data.get("graduation_requirements", []):
        nodes.append({"id": gr["id"], "ty": "grad_req", "t": f"{gr['id']} {gr.get('title', '')}", "d": gr.get("description", "")})
    for ind in prog_data.get("indicators", []):
        nodes.append({"id": ind["id"], "ty": "indicator", "t": f"指标点 {ind['id']}", "gr": ind.get("requirement_id", ""), "d": ind.get("description", "")})
    for s in range(1, 9):
        nodes.append({"id": f"SEM-{s}", "ty": "semester", "sn": s, "t": f"第{s}学期", "yl": f"大{(s+1)//2}{'上' if s%2==1 else '下'}"})
    for d in DEFAULT_DOMAINS:
        nodes.append({"id": d["id"], "ty": "domain", "t": d["title"], "st": d["st"], "ig": d["ig"], "ci": d["ci"]})
    for g in groups:
        is_pool = g["id"] in default_picks
        nodes.append({
            "id": g["id"],
            "ty": "group",
            "gk": "选修池" if is_pool else "系列课程组",
            "t": g.get("title", g["id"]),
            "ch": 1 if is_pool else None,
            "of": len(g.get("course_ids", [])) if is_pool else None,
            "cr": g.get("credits"),
            "cids": g.get("course_ids", []),
        })

    c_dom_map = {x["id"]: x["suggested_dom"] for x in domain_mapping["course_domains"]}
    for c in courses:
        h_obj = c.get("hours") or {}
        h_arr = [
            int(h_obj.get("lecture_hours", 0) or 0),
            int(h_obj.get("experiment_hours", 0) or 0),
            int(h_obj.get("computer_hours", 0) or 0),
            int(h_obj.get("practice_hours", 0) or 0),
            int(h_obj.get("other_hours", 0) or 0),
            int(h_obj.get("total_hours", 0) or 0),
            int(h_obj.get("total_practical_hours", 0) or 0),
        ]
        sem = c.get("semester")
        sb = "cross" if c.get("category") == "general_elective" else f"S{sem}"
        nodes.append({
            "id": c["id"],
            "ty": "course",
            "t": c["title"],
            "cat": c.get("category", "professional_required"),
            "dom": c_dom_map.get(c["id"], "DOM-GEN"),
            "dr": "",
            "req": "e" if c.get("requirement_type") == "elective" else "r",
            "core": 1 if c.get("core_course") else 0,
            "cr": float(c.get("credits", 0) or 0),
            "sem": int(sem or 8),
            "sb": sb,
            "h": h_arr,
            "wk": int(c.get("weeks", 0) or 0),
            "as": c.get("assessment", ""),
            "u": c.get("offering_unit", ""),
            "syl": 0,
            "les": 0,
        })

    edges: List[List[Any]] = []
    node_ids = {n["id"] for n in nodes}
    for r in relations:
        s, t, rtype = r.get("source"), r.get("target"), r.get("type")
        if s not in node_ids or t not in node_ids:
            continue
        if rtype == "course_supports_indicator":
            edges.append([s, t, "supports_indicator", ""])
        elif rtype == "requirement_supports_objective":
            edges.append([s, t, "supports_objective", ""])
        elif rtype == "curriculum_sequence_link":
            edges.append([s, t, "prerequisite_of", "培养方案流程图"])

    for c in courses:
        cid = c["id"]
        edges.append([cid, c_dom_map.get(cid, "DOM-GEN"), "in_domain", ""])
        edges.append([cid, f"SEM-{c.get('semester') or 8}", "in_semester", ""])

    agg = prog_data.get("aggregates", {})
    baseline_draft = {
        "prog": {
            "id": p_info.get("id", f"PROGRAM-{p_info.get('code', 'DRAFT')}"),
            "title": p_info.get("title", "专业人才培养方案（草稿）"),
            "major": p_info.get("major", "未命名专业"),
            "code": p_info.get("code", ""),
            "edition": str(p_info.get("edition", "2025")),
            "credits_display": str(p_info.get("credits_display", agg.get("curricular_credits", 0))),
            "curricular_credits": float(agg.get("curricular_credits", 0) or 0),
            "second_classroom_credits": float(agg.get("second_classroom_credits", 0) or 0),
            "total_hours": int(agg.get("total_hours", 0) or 0),
            "practical_credits": float(agg.get("practical_credits", 0) or 0),
            "practical_ratio": float(agg.get("practical_ratio", 0) or 0),
        },
        "defaultPicks": default_picks,
        "audit": {},
        "stats": {
            "node_counts": {"course": len(courses), "domain": len(DEFAULT_DOMAINS)},
            "edge_counts": {"total": len(edges)},
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "matched_syllabi": 0,
        },
        "catOrder": [k for k in CAT_LABELS if any(c.get("category") == k for c in courses)],
        "catLabels": CAT_LABELS,
        "domOrder": [d["id"] for d in DEFAULT_DOMAINS],
        "domLabels": {d["id"]: d["title"] for d in DEFAULT_DOMAINS},
        "domMeta": {d["id"]: {"st": d["st"], "ig": d["ig"], "ci": d["ci"]} for d in DEFAULT_DOMAINS},
        "nodes": nodes,
        "edges": edges,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "domain-mapping.template.json").write_text(
        json.dumps(domain_mapping, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "baseline-draft.json").write_text(
        json.dumps(baseline_draft, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"SCAFFOLDED -> {out_dir} ({len(courses)} courses, {len(default_picks)} pools, {len(edges)} edges)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, required=True, help="Path to *-syllabus/data/program.json")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for starter JSONs")
    args = parser.parse_args()
    scaffold(args.program, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
