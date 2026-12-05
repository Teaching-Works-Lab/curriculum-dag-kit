---
name: curriculum-dag-kit
description: >
  Standard toolkit and methodology for building curriculum multi-dimensional perspective workbenches
  (Baseline Pivot) and cross-edition revision sandboxes (Revision Workbench). Use when creating,
  validating, or compiling interactive 2D swimlane DAGs, single-pick elective calculators, or
  2025-to-2027 curriculum comparison portals from *-syllabus/data/program.json datasets.
---

# Curriculum DAG Kit

将各专业 `*-syllabus/data/program.json` 培养方案数据转换为**标准、可校验、离线自包含**的两套交互式工作台：

1. **现状多维透视图（Baseline Perspective, `mode=baseline`）**
   - 2D 多维透视矩阵（内容域 × 学期 / 行政品类 / 指标点）
   - 选修池「多选一」单选推演与选中高亮
   - 跨学期先修倒挂、同池互斥、同学期挤压自动审计
   - 课程—大纲单元—知识点双链图谱与检查器
2. **版本重构与对比沙盒（Revision Workbench, `mode=revision`）**
   - 能力模块 / 学科内容域双泳道切换，支持 S1–S8 跨列拖拽调期实时检冲突
   - 新旧版本负荷对比图（学分 & 集中实践周数消峰填谷）
   - 全量课程演变血缘追溯表（增/删/并/拆/移/升格/降选修）
   - 核心重构模拟大纲目录与全栈交付链

---

## 核心教研方法论（强制遵守）

1. **按实际授课内容归类内容域，禁止仅凭课程名称关键词机械归类**：
   - 使用 `scripts/scaffold_from_program.py` 生成的 `domain-mapping.template.json` 只是草稿，必须结合课程大纲教学单元与实验项目逐门核对。
   - 若大纲简介与实际单元不一致（如某门控制课误植力学简介），以实际单元与实验内容为准并记入 `audit.syllabus_content_notes`。
2. **选修池「多选一」单选口径与学分守恒**：
   - 同池选修课不得重复累计学分；实修口径必须按“每池仅取 1 门”核算。
   - 调整新版方案时严守课内总学分上限不膨胀，释放冗余学分定向反哺薄弱实操课。
3. **拓扑零冲突三原则 & 负荷消峰填谷**：
   - 不允许跨学期先修倒挂（`sem(先修) > sem(后续)`）与同池互斥引用。
   - 理论与强先修课尽量前置，S1–S6 集中实践周数压入均衡区间（避免某学期 0 周断档或 10 周爆仓）。
   - 遵循认知次序（如：先面向过程再面向对象、先 Linux/数据库再工业上位机、先单机装备再产线集成）。
4. **公开脱敏边界**：
   - 禁止提交 `/Users/`、`C:\` 本地路径、真实校名/二级学院全称、教师姓名、私有原 PDF 及任何凭证。

---

## 标准工作流与命令

### 1. 从现有 `*-syllabus/data/program.json` 生成脚手架草稿

```bash
python3 scripts/scaffold_from_program.py \
  --program ../mechanical-engineering-syllabus/data/program.json \
  --out-dir ./work/mechanical
```

产出 `domain-mapping.template.json` 与 `baseline-draft.json`。

### 2. 数据合规与拓扑门禁校验

```bash
# 校验现状透视 JSON（允许含原版既有冲突提示）
python3 scripts/validate.py --mode baseline --data <baseline.json>

# 校验新版重构 JSON（强制 0 倒挂、0 同池冲突、0 挤压、100% 旧课血缘覆盖、大纲学时精确守恒）
python3 scripts/validate.py --mode revision --data <revision.json>
```

### 3. 编译生成独立 HTML（内置浅色/深色双主题与全部 CSS，离线双击/Pages 直接可用）

```bash
# 生成现状透视 HTML
python3 scripts/build_workbench.py baseline \
  --data <baseline.json> \
  --out ./dist/2025-perspective.html \
  --verify-js

# 生成版本重构对比与沙盒 HTML
python3 scripts/build_workbench.py revision \
  --data <revision.json> \
  --out ./dist/2027-workbench.html \
  --verify-js
```
