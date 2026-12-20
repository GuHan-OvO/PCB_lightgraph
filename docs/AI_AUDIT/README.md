# AI_AUDIT — 文档索引

PCB_lightgraph 审计（分支 `audit/v1.8.0-quality`，起点 `5dc6567` = v1.8.0）的全部报告。

> **总结论：部分完成，未通过完整验收。** 缺陷台账已全部关闭（除 R5 定为已知不修）；仍有**未运行验证**项（需硬件/外部软件，本机做不了），详见下文。

## 怎么读

三类的写法不同，别混着引：

| 类别 | 文件 | 性质 |
|---|---|---|
| **当前状态**（以这些为准） | `AUDIT_SUMMARY.md`、`FINAL_ACCEPTANCE.md`、`BUG_AUDIT.md`、`RISK_REGISTER.md`、`TEST_PLAN.md`、`TEST_REPORT.md` | 结论与数字随进度**更新** |
| **只增不改的记录** | `CHANGELOG.md`、`VERIFICATION_REPORT.md`、`PERFORMANCE_OPTIMIZATION.md` | 按轮追加，**历史条目保留原文**；后来的更正另起条目 |
| **时点审计快照** | `ALGORITHM_AUDIT.md`、`ARCHITECTURE_REVIEW.md`、`PCB_MANUFACTURING_AUDIT.md`、`UI_UX_AUDIT.md`、`PROJECT_OVERVIEW.md`、`FUNCTION_INVENTORY.md`、`PERFORMANCE_BASELINE.md` | 审计当时（约第 3–34 轮）的结论，文中「未修」只代表当时 |

## 文件一览

- **`AUDIT_SUMMARY.md`**：**总账**——改了什么 / 优化了什么 / 修了什么，一页看完（本目录其余文档按主题分散，这份做压缩汇总）。
- **`PR_BODY.md`**：**PR 正文**——可直接贴进 Pull Request 的变更说明：修了什么、优化了什么、新增了什么工程能力、怎么验证的。
- **`FINAL_ACCEPTANCE.md`**：最终验收报告（主文档）。判据表、已验证交付物、明确不做的项、未运行验证项。
- **`BUG_AUDIT.md`**：缺陷台账（ID / 位置 / 现象 / 处置）。**除 R5 外全部有明确处置**（已修 / 已定案不修 / 已否决）。
- **`RISK_REGISTER.md`**：风险登记（R-xx / 可能性 / 影响 / 当前缓解）。
- **`TEST_PLAN.md`**：测试策略与验收入口清单（含 `run_all` 一键全跑）。
- **`TEST_REPORT.md`**：逐轮的单测、动态回归、长稳结果。
- **`CHANGELOG.md`**：全部改动的逐轮记录（含提交号与实测数字）。
- **`VERIFICATION_REPORT.md`**：独立验证与回归证据（等价性、基线对比、长稳、3D 目视、`.eprj3` 校验）。
- **`PERFORMANCE_OPTIMIZATION.md`** / **`PERFORMANCE_BASELINE.md`**：优化记录与前后实测、基准。
- **`ALGORITHM_AUDIT.md`** / **`UI_UX_AUDIT.md`** / **`PCB_MANUFACTURING_AUDIT.md`** / **`ARCHITECTURE_REVIEW.md`**：四个方向的审计快照。
- **`PROJECT_OVERVIEW.md`** / **`FUNCTION_INVENTORY.md`**：项目现状与功能清单。

## 当前关键数字（复核于第 77 轮）

- 单测 **13 套 99 项全过**；变异自检 8/8
- `tests/tools/run_all.py` 一键全跑 **7/7 套通过**（单测 → 文档体检 → 冒烟 39/39 → 动态 15 PASS → 导出矩阵 9/9 → 长稳）
- **CPU/GPU 一致性 13/13 逐字节相同**；100 轮长稳 `fails=0`（工作集 281.1 → 274.0 MiB 无增长）
- 相对 v1.8.0：`default_enig` 差 **516 px**（= 第 4 轮有意 GPU 色相修正，全落 Top 三层）；与旧快照 13/13 逐字节相同
- `.eprj3` 双轨校验：自写校验器 selftest 8/8 + 官方 Schema 9 配置 0 error / 0 warning

## 仍未验证（本机做不了，不是漏做）

- HASL / OSP 的实板与第三方确认（仅离线数值模型与像素方向佐证）
- `.eprj3` 在嘉立创 EDA 中实际加载（本机未装 JLCEDA）
- 多显示器跨屏（本机仅 1 个逻辑显示器）

## 工具与入口

- 一键验证：`python tests\tools\run_all.py`
- 文档一致性体检：`python tests\tools\doc_audit.py`
- 其它脚本见 `tests/tools/README.md`；打包/新鲜度见 `scripts\`（`build-and-package.bat`、`check-dist-freshness.bat`、`build-tests.bat`）
