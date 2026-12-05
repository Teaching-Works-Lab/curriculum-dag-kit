#!/usr/bin/env python3
"""Compile standalone or stylesheet-linked curriculum DAG workbenches from JSON."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import re

from validate import validate_file


KIT_ROOT = Path(__file__).resolve().parents[1]
TPL_DIR = KIT_ROOT / "templates"


def escape_inline_json(payload: dict) -> str:
    """Serialize compact JSON safe for embedding inside HTML <script> tags."""
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/")


def check_inline_scripts(html_text: str) -> None:
    """Syntax-check all inline <script> blocks via `node --check`."""
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html_text, flags=re.S)
    if not scripts:
        raise RuntimeError("No inline <script> blocks found in compiled HTML")
    for idx, sc in enumerate(scripts):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(sc)
            tpath = Path(tf.name)
        try:
            subprocess.run(["node", "--check", str(tpath)], check=True)
        finally:
            tpath.unlink(missing_ok=True)


def build_html(
    mode: str,
    data_path: Path,
    out_path: Path,
    css_href: str | None = None,
    theme_href: str | None = None,
    title: str | None = None,
    skip_validate: bool = False,
    allow_conflicts: bool = False,
    verify_js: bool = False,
) -> Path:
    if not skip_validate:
        errors = validate_file(mode, data_path, allow_conflicts=allow_conflicts, check_privacy=True)
        if errors:
            raise ValueError("Validation failed:\n" + "\n".join(errors))

    data = json.loads(data_path.read_text(encoding="utf-8"))

    if mode == "baseline":
        tpl_path = TPL_DIR / "baseline-pivot.template.html"
        placeholder = "/*__BASELINE_DATA__*/"
        p = data.get("prog", {})
        default_title = f"{p.get('major', '培养方案')} ({p.get('edition', '')}版) 多维透视工作台"
    elif mode == "revision":
        tpl_path = TPL_DIR / "revision-workbench.template.html"
        placeholder = "/*__REVISION_DATA__*/"
        m = data.get("meta", {})
        default_title = f"{m.get('major', '培养方案')} · {m.get('target', '版本重构')} DAG 工作台"
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    html = tpl_path.read_text(encoding="utf-8")

    if css_href and theme_href:
        styles_block = (
            f'  <link rel="stylesheet" href="{theme_href}" />\n'
            f'  <link rel="stylesheet" href="{css_href}" />'
        )
    else:
        theme_css = (TPL_DIR / "theme-tokens.css").read_text(encoding="utf-8").strip()
        wb_css = (TPL_DIR / "assets" / "workbench.css").read_text(encoding="utf-8").strip()
        styles_block = f"  <style>\n{theme_css}\n  </style>\n  <style>\n{wb_css}\n  </style>"

    assert "<!--__WORKBENCH_STYLES__-->" in html, "Template missing style placeholder"
    assert placeholder in html, f"Template missing data placeholder {placeholder}"

    html = html.replace("{{PAGE_TITLE}}", title or default_title)
    html = html.replace("  <!--__WORKBENCH_STYLES__-->", styles_block)
    html = html.replace(placeholder, escape_inline_json(data), 1)

    for left in ("{{PAGE_TITLE}}", "<!--__WORKBENCH_STYLES__-->", placeholder):
        if left in html:
            raise RuntimeError(f"Unreplaced template marker remaining: {left}")

    if verify_js:
        check_inline_scripts(html)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["baseline", "revision"])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--css-href", default=None, help="External workbench.css href (defaults to inline standalone CSS)")
    parser.add_argument("--theme-href", default=None, help="External theme-tokens.css href (defaults to inline standalone CSS)")
    parser.add_argument("--title", default=None)
    parser.add_argument("--skip-validate", action="store_true")
    parser.add_argument("--allow-conflicts", action="store_true")
    parser.add_argument("--verify-js", action="store_true")
    args = parser.parse_args()

    out = build_html(
        mode=args.mode,
        data_path=args.data,
        out_path=args.out,
        css_href=args.css_href,
        theme_href=args.theme_href,
        title=args.title,
        skip_validate=args.skip_validate,
        allow_conflicts=args.allow_conflicts,
        verify_js=args.verify_js,
    )
    print(f"BUILT {args.mode} WORKBENCH -> {out} ({out.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
