import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT_ROOT / "scripts"))

from build_workbench import build_html  # noqa: E402
from scaffold_from_program import scaffold  # noqa: E402
from validate import validate_baseline, validate_revision  # noqa: E402


def minimal_baseline_fixture() -> dict:
    return {
        "prog": {
            "id": "PROG-TEST-2025",
            "title": "测试专业人才培养方案（2025版）",
            "major": "测试工程",
            "code": "080000T",
            "edition": "2025",
            "credits_display": "5+0",
            "curricular_credits": 5.0,
            "second_classroom_credits": 0,
            "total_hours": 80,
            "practical_credits": 1.5,
            "practical_ratio": 30.0,
        },
        "defaultPicks": {"SEL-S5-1": "C02"},
        "audit": {
            "pool_conflicts": [],
            "selected_plan_summary": {
                "actual_courses_plus_placeholder": "2门课程",
                "practical_hours": 24,
            },
        },
        "stats": {
            "node_counts": {"course": 3, "domain": 2, "theory_unit": 0, "practice_unit": 0, "concept": 0},
            "edge_counts": {"prerequisite_of": 1},
            "total_nodes": 7,
            "total_edges": 3,
            "matched_syllabi": 0,
        },
        "catOrder": ["professional_required", "professional_elective"],
        "catLabels": {"professional_required": "专业必修课", "professional_elective": "专业选修课"},
        "domOrder": ["DOM-MECH", "DOM-SW"],
        "domLabels": {"DOM-MECH": "机械基础", "DOM-SW": "软件数据"},
        "domMeta": {
            "DOM-MECH": {"st": "机械基础", "ig": 0, "ci": 1},
            "DOM-SW": {"st": "软件数据", "ig": 0, "ci": 2},
        },
        "nodes": [
            {"id": "SEM-1", "ty": "semester", "sn": 1, "t": "第1学期", "yl": "大1上"},
            {"id": "SEM-2", "ty": "semester", "sn": 2, "t": "第2学期", "yl": "大1下"},
            {"id": "DOM-MECH", "ty": "domain", "t": "机械基础", "st": "机械基础", "ig": 0, "ci": 1},
            {"id": "DOM-SW", "ty": "domain", "t": "软件数据", "st": "软件数据", "ig": 0, "ci": 2},
            {"id": "SEL-S5-1", "ty": "group", "gk": "选修池", "t": "二选一", "ch": 1, "of": 2, "cr": 2.0, "cids": ["C02", "C03"]},
            {"id": "C01", "ty": "course", "t": "基础工程课", "cat": "professional_required", "dom": "DOM-MECH", "req": "r", "core": 1, "cr": 3.0, "sem": 1, "sb": "S1", "h": [32, 0, 16, 0, 0, 48, 16], "wk": 0, "as": "考试", "u": "测试学院", "syl": 0, "les": 0},
            {"id": "C02", "ty": "course", "t": "选修方向A", "cat": "professional_elective", "dom": "DOM-SW", "req": "e", "core": 0, "cr": 2.0, "sem": 2, "sb": "S2", "h": [24, 0, 8, 0, 0, 32, 8], "wk": 0, "as": "考查", "u": "测试学院", "syl": 0, "les": 0},
            {"id": "C03", "ty": "course", "t": "选修方向B", "cat": "professional_elective", "dom": "DOM-SW", "req": "e", "core": 0, "cr": 2.0, "sem": 2, "sb": "S2", "h": [24, 0, 8, 0, 0, 32, 8], "wk": 0, "as": "考查", "u": "测试学院", "syl": 0, "les": 0},
        ],
        "edges": [
            ["C01", "C02", "prerequisite_of", "test edge"],
            ["C01", "DOM-MECH", "in_domain", ""],
            ["C02", "DOM-SW", "in_domain", ""],
        ],
    }


def minimal_revision_fixture() -> dict:
    sem_stats_25 = {f"S{i}": {"count": 1 if i <= 2 else 0, "credits": 3.0 if i == 1 else (2.0 if i == 2 else 0), "tot_h": 48 if i == 1 else (32 if i == 2 else 0), "prac_h": 16 if i == 1 else (8 if i == 2 else 0), "conc_w": 0} for i in range(1, 9)}
    sem_stats_25["cross"] = {"count": 0, "credits": 0, "tot_h": 0, "prac_h": 0, "conc_w": 0}
    sem_stats_27 = {f"S{i}": {"count": 1 if i <= 2 else 0, "credits": 3.0 if i == 1 else (2.0 if i == 2 else 0), "tot_h": 48 if i == 1 else (32 if i == 2 else 0), "prac_h": 24 if i == 1 else (16 if i == 2 else 0), "conc_w": 2 if i in (3, 4) else 0} for i in range(1, 9)}
    sem_stats_27["cross"] = {"count": 0, "credits": 0, "tot_h": 0, "prac_h": 0, "conc_w": 0}
    return {
        "meta": {"major": "测试工程 (080000T)", "baseline": "2025版", "target": "2027模拟版"},
        "compare": {
            "p2025": {
                "credits": 5.0, "second_class": 0, "tot_h": 80, "prac_h": 24, "prac_pct": 30.0,
                "backward_prereqs": 1, "pool_conflicts": 0, "same_sem_syllabus_prereqs": 0,
                "sem_stats": sem_stats_25,
            },
            "p2027": {
                "credits": 5.0, "second_class": 0, "tot_h": 80, "prac_h": 40, "prac_pct": 50.0,
                "backward_prereqs": 0, "pool_conflicts": 0, "same_sem_syllabus_prereqs": 0,
                "sem_stats": sem_stats_27,
            },
        },
        "modules": [
            {"id": "MOD-CORE", "o": 1, "t": "核心能力模块", "s": "重构示范", "g": "目标", "c": "平台", "in": ["前置"], "out": ["交付"]},
        ],
        "domains": [
            {"id": "DOM-MECH", "title": "机械基础", "short": "机械", "is_gen": False, "cidx": 1},
            {"id": "DOM-SW", "title": "软件数据", "short": "软件", "is_gen": False, "cidx": 2},
        ],
        "pools_2027": [{"id": "SEL27-1", "title": "二选一池", "sem": 2, "choose": 1, "credits": 2.0, "default_pick": "N02"}],
        "pools_2025": [{"id": "SEL25-1", "title": "二选一池", "sem": 2, "credits": 2.0, "default_pick": "C02"}],
        "c27": [
            ["N01", "先修核心课", 1, "S1", 3.0, 48, 24, 0, "", "DOM-MECH", "MOD-CORE", "upgraded", ["C01"], "重构说明"],
            ["N02", "后续选修A", 2, "S2", 2.0, 32, 16, 0, "SEL27-1", "DOM-SW", "MOD-CORE", "kept", ["C02"], ""],
            ["N03", "后续选修B", 2, "S2", 2.0, 32, 16, 0, "SEL27-1", "DOM-SW", "MOD-CORE", "kept", ["C03"], ""],
        ],
        "e27": [["N01", "N02", "prerequisite_of", "正常跨期先修"]],
        "syl": {
            "N01": {
                "pos": "定位说明",
                "car": "实验载体",
                "ass": "考核方式",
                "u": [["第一单元", 12, 12, "单元内容"], ["第二单元", 12, 12, "实操交付"]],
            }
        },
        "c25": [
            ["C01", "先修课", 1, "S1", 3.0, 48, 16, 0, "", "DOM-MECH"],
            ["C02", "选修A", 2, "S2", 2.0, 32, 8, 0, "SEL25-1", "DOM-SW"],
            ["C03", "选修B", 2, "S2", 2.0, 32, 8, 0, "SEL25-1", "DOM-SW"],
        ],
        "e25": [["C01", "C02", "prerequisite_of", "原版边"]],
    }


class CurriculumDagKitTests(unittest.TestCase):
    def test_templates_have_no_hardcoded_major_tokens(self):
        forbidden = ("智能制造", "080213T", "25JD", "27JD", "27JX", "3D打印", "机械学院", "gstatic.com")
        for fn in ("baseline-pivot.template.html", "revision-workbench.template.html"):
            txt = (KIT_ROOT / "templates" / fn).read_text(encoding="utf-8")
            for tok in forbidden:
                self.assertNotIn(tok, txt, f"{fn} unexpectedly contains {tok}")

    def test_validate_fixtures(self):
        self.assertEqual(validate_baseline(minimal_baseline_fixture()), [])
        self.assertEqual(validate_revision(minimal_revision_fixture()), [])

        bad_rev = minimal_revision_fixture()
        bad_rev["e27"] = [["N02", "N01", "prerequisite_of", "倒挂测试"]]
        errs = validate_revision(bad_rev)
        self.assertTrue(any("backward=1" in e for e in errs), errs)

    def test_build_standalone_workbenches(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            b_json = tmp_p / "b.json"
            r_json = tmp_p / "r.json"
            b_json.write_text(json.dumps(minimal_baseline_fixture(), ensure_ascii=False), encoding="utf-8")
            r_json.write_text(json.dumps(minimal_revision_fixture(), ensure_ascii=False), encoding="utf-8")

            b_html = build_html("baseline", b_json, tmp_p / "baseline.html", verify_js=True)
            r_html = build_html("revision", r_json, tmp_p / "revision.html", verify_js=True)

            self.assertIn("测试工程", b_html.read_text(encoding="utf-8"))
            self.assertIn("测试工程 (080000T)", r_html.read_text(encoding="utf-8"))

    def test_scaffold_from_program(self):
        sample_prog = {
            "program": {"id": "P-1", "title": "演示方案", "major": "示例机械", "code": "080202", "edition": "2025", "credits_display": "5+0"},
            "aggregates": {"curricular_credits": 5.0, "total_hours": 80},
            "training_objectives": [{"id": "OBJ-1", "title": "目标1", "description": "desc"}],
            "graduation_requirements": [{"id": "GR-1", "title": "工程知识", "description": "desc"}],
            "indicators": [{"id": "1.1", "requirement_id": "GR-1", "description": "desc"}],
            "course_groups": [{"id": "SEL-S5-1", "title": "S5二选一", "credits": 2.0, "course_ids": ["C02", "C03"]}],
            "courses": [
                {"id": "C01", "title": "高等数学Ⅰ", "category": "discipline_foundation", "requirement_type": "required", "core_course": True, "credits": 3.0, "semester": 1, "hours": {"total_hours": 48, "lecture_hours": 48}},
                {"id": "C02", "title": "Python编程", "category": "professional_elective", "requirement_type": "elective", "core_course": False, "credits": 2.0, "semester": 5, "hours": {"total_hours": 32, "lecture_hours": 16, "computer_hours": 16, "total_practical_hours": 16}},
                {"id": "C03", "title": "机械制图", "category": "professional_elective", "requirement_type": "elective", "core_course": False, "credits": 2.0, "semester": 5, "hours": {"total_hours": 32, "lecture_hours": 24, "computer_hours": 8, "total_practical_hours": 8}},
            ],
            "relations": [{"source": "C01", "target": "C02", "type": "curriculum_sequence_link"}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            p_in = tmp_p / "program.json"
            p_in.write_text(json.dumps(sample_prog, ensure_ascii=False), encoding="utf-8")
            scaffold(p_in, tmp_p / "out")
            draft = json.loads((tmp_p / "out" / "baseline-draft.json").read_text(encoding="utf-8"))
            self.assertEqual(draft["prog"]["major"], "示例机械")
            self.assertEqual(draft["defaultPicks"], {"SEL-S5-1": "C02"})
            self.assertEqual(validate_baseline(draft), [])


if __name__ == "__main__":
    unittest.main()
