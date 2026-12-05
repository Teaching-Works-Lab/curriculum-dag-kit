# Curriculum DAG Kit｜高校培养方案多维透视与重构 DAG 标准模板引擎

把任意专业经过结构化校验的培养方案数据（`program.json` / 透视与重构 JSON）编译为**统一 UI、数据驱动、离线自包含、零外部运行时依赖**的两套标准交互式工作台：

1. **现状多维透视图（Baseline Perspective）**：11+ 内容域 2D 透视、选修池单选互斥实修核算、跨期倒挂与挤压审计、原子双链检查器。
2. **版本重构对比与沙盒（Revision Workbench）**：能力模块/内容域双泳道切换、跨学期拖拽调期实时拓扑校验、新旧版本学分/集中实践周对比图、全量课程演变追溯、核心重构大纲与交付链。

- 在线成品示例（智能制造工程 2025 / 2027 v2）：[Teaching-Works-Lab/curriculum-dag-showcase](https://github.com/Teaching-Works-Lab/curriculum-dag-showcase)（[GitHub Pages 门户](https://teaching-works-lab.github.io/curriculum-dag-showcase/)）

---

## 目录结构

```text
curriculum-dag-kit/
├── .codex-plugin/plugin.json                 # Codex Marketplace 插件声明
├── agents/openai.yaml                        # Codex/Agent UI 入口声明
├── SKILL.md                                  # WorkBuddy Skill 入口
├── skills/curriculum-dag-kit/SKILL.md        # Codex Skill 入口
├── schemas/
│   ├── baseline-perspective.schema.json      # 现状多维透视 JSON Schema
│   └── revision-workbench.schema.json        # 版本重构对比与沙盒 JSON Schema
├── templates/
│   ├── theme-tokens.css                      # 亮/暗双主题语义 Token
│   ├── assets/workbench.css                  # 预编译最小化 Tailwind CSS（零运行时 CDN）
│   ├── baseline-pivot.template.html          # 现状透视通用壳模板
│   └── revision-workbench.template.html      # 版本重构通用壳模板
├── scripts/
│   ├── scaffold_from_program.py              # 从 *-syllabus/data/program.json 生成草稿
│   ├── validate.py                           # 学分守恒/选修单选/零冲突/脱敏校验器
│   └── build_workbench.py                    # 独立 HTML 编译器 + node --check
└── tests/
    └── test_kit.py                           # 全套自动化回归测试
```

---

## 快速开始（零第三方 Python 依赖，Python >= 3.9）

```bash
# 1. 从其他专业 *-syllabus/data/program.json 生成透视草稿与内容域核查表
python3 scripts/scaffold_from_program.py \
  --program ../mechanical-engineering-syllabus/data/program.json \
  --out-dir ./work/mechanical

# 2. 校验现状透视 JSON
python3 scripts/validate.py --mode baseline --data <baseline.json>

# 3. 编译独立可用的 2025 透视 HTML（需本机 node 以开启 --verify-js）
python3 scripts/build_workbench.py baseline \
  --data <baseline.json> \
  --out ./dist/2025-perspective.html \
  --verify-js

# 4. 编译版本重构对比与沙盒 HTML
python3 scripts/build_workbench.py revision \
  --data <revision.json> \
  --out ./dist/2027-workbench.html \
  --verify-js

# 5. 运行套件测试
python3 -m unittest discover -s tests -v
```

---

## 安装为 Skill / Plugin

**WorkBuddy 本地安装：**

```bash
git clone https://github.com/Teaching-Works-Lab/curriculum-dag-kit.git ~/.workbuddy/skills/curriculum-dag-kit
```

**Codex Marketplace 安装：**

```text
codex plugin marketplace add Teaching-Works-Lab/.github
codex plugin add curriculum-dag-kit@teaching-works-lab
```
