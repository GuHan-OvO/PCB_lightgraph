# VERIFICATION_REPORT — 独立验证与回归结论

> 验证对象：`audit/v1.8.0-quality` 相对基线 `5dc6567` 的全部改动。
> 最近更新：2026-12-19（第 5 轮）。

## 第 4 轮：独立验证与回归结论

| 项 | 方法 | 结论 |
|---|---|---|
| ES-2 细线回归 | 探针直连 `edgesmoother.cpp`，2/3/5px 走线各跑一次 | 修复前 **3px 线 264→0 完全消失**、5px 丢 45%；修复后全部保留 |
| GPU/CPU 色相 | 全 RGB 立方体采样 225 万色，与 `QColor::hue()` 比对 | `round(hue)` 一致率 **53.97%**、金属翻转 **47436**；改 `round(hue*100)/100` 后 **100.0000%**、翻转 **0** |
| CPU/GPU 端到端 | 6 场景 ×（仅 CPU / 强制 GPU）各导出 4 层 | **6/6 场景 4 层 SHA-256 完全相同** |
| 差异归因 | `default_enig` 强制仅 CPU 对比两版本 | **SAME**（证明差异只来自 GPU 色相修正，不是已知外漂移） |
| AUD-04 前提 | numpy 复刻算子 + 直连 `EdgeSharpener` 探针双路验证 | **前提不成立**：缩放后 Laplacian 密度 162k→341k→436k、Sobel 443k→545k→658k，均**上升** |
| AUD-02 修复 | 新增 `buildSmootherLut`（32→16 投影）+ 新单测 | `newTupleUsesLutColor` PASS：平滑造出的新材质组合现在取权威表颜色 |
| LED 遮罩契约 | 小尺寸 / Grayscale8 / 空遮罩 3 用例 | 全部 PASS，不再越界读或错位读 |

## 第 5 轮（AUD-06 / F14 / F06 / AUD-13）

| 项 | 方法 | 结论 |
|---|---|---|
| AUD-06 提速 | 合成 1024² 灰度渐变 + 64 / 256 个矩形区域，全部启用自适应灰度网点（arrangement=0）；独立进程测 3 次 renderMs 中位数 | 64 区域 **138 → 93 ms（-33%）**；256 区域 **524 → 177 ms（-66%）**。区域数 ×4 时耗时增长由 ×3.8 降至 ×1.9（线性） |
| AUD-06 输出一致 | 64 / 256 区域导出 5 个 PNG 与优化前逐文件 SHA-256 | **完全相同** |
| AUD-06 持久化回归 | `adaptive_halftone_tests`：4 象限不同 pitch/polarity 的 128² 输入，金标哈希 `ec31602caf3c2908150091e788db0ec23da0e27eb42655edb2f9b90fbb745f69`；用 git 历史 `03119b0` 的重构前 `imageprocessor.cpp` 单独编译同一测试，得到**同一哈希** | 证明金标即重构前输出；分桶重构在合成场景同样逐字节一致 |
| F14 | `dxf_parse_tests`：LWPOLYLINE 闭合轮廓；4000 条乱序独立 LINE 拼成 100×100 方形；稀疏文件 >64 MB | 5 passed；4000 段解析 9 ms；超大文件被明确拒绝 |
| F06 | MCP `eprj3_export` on 1083×1160 真实插画：`100×100` / `100×107.13` / 只传 `100` / 默认 | 非等比被拒绝并给出原因；其余成功 |
| 第 5 轮全量回归 | 9 套单测；MCP 动态 15 项；12 类畸形工程；真实插画 11 场景与第 4 轮快照对比 | 51 项全过；动态 FAILED=0；畸形 12/12 恢复；真实插画 **11/11 与第 4 轮 patched 完全一致** |

## 第 6 轮：独立审查 verifier-round5 + AUD-10 修复

- 独立只读审查 `03119b0..3cdfea4`：AUD-06 主路径、AUD-13 主路径、F14 大小上限判定 OK；确认 F14 负坐标左移 UB 与等距 tie-break 风险（已修）；发现 **F06-1**（对话框 1 位小数舍入/5mm 下限会让合法等比导出被 1% 容差误拒）与 AUD06-1（无 owners 的 API 调用语义变化）——均已修复并复测。
- **AUD-10 修复**：`ui_act` 先直接执行，仅在 `Control is hidden` 且动作名合法时按自动化 ID（新增 `widgetForId`）展开分组后重试。实测：折叠状态下 `bogus` 动作失败且 `expanded=False`；合法 `set 100` 自动展开并成功、值=100。
- F06-1 动态复测：480×160 源图 `10×3.33`/`5×1.67`/`100×33.33` 通过、`100×100` 拒绝；2100×100 源图 `100×4.76` 通过、`100×4.9` 拒绝、默认通过。
- 回归：9 套 **52 项**全部通过；MCP 动态 15 项 PASS。
- 未修（审查指出）：AUD-13 只覆盖 `queue()` 路径，`animateSlider`/菜单 `open`/无 toggle 的 `expand` 等异步分支仍不记录拒绝；`m_lastRejected` 成功后不清空（调用方可凭 id/serial 区分）；AUD-06 每 job 栅格扩散仍 O(K×grid)；测试未覆盖 `dotBaseSilk=1` 底材桶与 `grayMin>0` 的 underLo 桶（仅 `meshWithoutOwnersStillApplies` 补充了无 owners 语义）。

## 第 7 轮：F15 回滚 + AUD-13 扩展 + R-15 澄清

- **F15 动态实测**：真实插画导出 `.eprj3` 成功（PCB 2,352,781 字节）→ 删除清单文件并在同路径建目录使清单无法写入 → 再次导出返回 `ok:false`，错误含“已恢复原 PCB 文件”，读回 `PCB1.epcb2` 字节与第一次**完全一致**。
- **AUD-13 扩展**：slider `ui_act` 返回 `applied:"pending"`；`queue`/`animateSlider`/菜单 `open` 统一经 `recordRejected` 记录被丢弃操作。
- **R-15 澄清**：基准原始结果 baseline 512/1024/2048/3968 的 `loadOk` 全为 `False`（loadMs 419/673/676/629 为失败耗时），patched 全为 `True`（255/405/559/1160 随尺寸增长）→ “patched 慢 84.5%”不成立，关闭。
- 回归：MCP 动态 15 项 PASS（含 slider `applied:pending` 检查）。

## 第 8 轮：彩色丝印/双面导出实测 + 自动化重入闸门

- **彩色丝印导出（真实插画 1083×1160）**：`silkMode=color` 时 `layers_export` 输出 `顶层丝印层(Top_Silk)_ENIG_Color.png`，PIL 读取为 **RGBA**、64×64 采样 1743 种颜色；其余层仍为 `_Inverted.png`。保存 `.pcblg` 重开后 `silkMode=color`。
- **双面普通丝印**：`project_open artMode=double_sided backPath=... silkMode=normal` → 导出 6 个 `_Inverted.png`（Top/Bottom × Copper/Mask/Silk），全部 P 模式 1-bit、1083×1160。保存重开后 `artMode=double_sided`、`sourceSize` 一致。
- **自动化重入闸门**：`automationCall` 入口 `m_automationInCall` 检测嵌套调用返回 busy。30 轮并发压测（A=`tutorial_control resize_window`，B=`app_state` 随机延迟 0.5–4ms）两侧均 30/30 成功、无 busy 拒绝、无异常——说明该时序下未实际重入；闸门为代码审查+编译验证，未动态命中。
- 回归：MCP 动态 15 项 PASS。

## 第 9 轮：稳定性循环发现只读源图缺陷 + 分桶测试补全

- **稳定性循环（修复前）**：30 轮混合操作 7 次失败，全部为 `project_open real_art.jpg` 返回 “Unable to load image/project”（每 4 轮一次）。最小复现 JPG→PNG→JPG 失败；temp 目录残留只读 `source.jpg`。
- **根因**：只读源文件经 `QFile::copy` 的临时副本继承只读属性，Windows 上 `QFile::remove` 失败且返回值被忽略，旧文件残留使再次 copy 失败。**修复**：`removeFileForcing()` 三处统一使用。
- **修复后**：JPG→PNG→JPG→JPG→512→JPG→PNG 全部成功；30 轮稳定性循环 **fails=0**，工作集 274.2→280.8 MiB（中途含 4096² 导入峰值 296），句柄 471→476，ping 存活。
- **AUD-06 测试补全**：新增 `baseSilkAndGrayMinBuckets`（dotBaseSilk=1 白丝印底材 + grayMin=10% underLo 桶）；当前实现与旧实现（`03119b0`）均产出 `9fd0bee24655fa497073543808a2d7d6b9d7114338eccf58f294e426f38c98e6`。adaptive_halftone 6 项，合计 9 套 53 项。

## 第 10 轮：3D 预览与区域选区闭环实测 + close 分支 AUD-13

- **3D 预览**：真实插画下 `preview_screenshot view=3d` 返回 ok、文件 900×720、275,569 字节、64×64 采样 1071 种颜色、最大亮度 254（非全黑）；`preview_state view=3d` 含 distance/hasBoard/pitch/yaw 等字段。仅验证渲染产出，不做观感评价。
- **区域选区闭环**：`previewMode2D` 切回 2D → `expandPreviews` → `regionTool=矩形` → `preview_pointer` press/move/release 拖拽 → `regionEdges` 长度 1；`ui_act local_goldThresh=120` 成功 → 导出 Top_Copper/Top_Silk/Top_Mask 三层哈希变化；保存 `.pcblg` 中 `regions.items[0].offsets={'goldThresh':75}`；重开后 `regionEdges` 仍为 1。
- **AUD-13**：`close` 分支返回值加 `applied:"pending"`，被拒时记录 `lastRejected`；MCP 动态 15 项 PASS。

## 第 11 轮：AUD-13 无 toggle expand/collapse 补全 + 60 轮稳定性

- `automationui.cpp` 无 toggle 的 expand/collapse 改为 QTimer 排队 + 权限复查 + DirectConnection；实测 `groupBoardShape`/`groupEdgeSmooth`/`groupEdgeOperation` expand 均返回 `applied:"pending"`，MCP 动态 15 项 PASS。
- **60 轮稳定性循环**（4 图轮换导入、调参、每轮导出、每 10 轮保存/重开、cycle 31 导入 4096²）：**fails=0**；工作集 275.2→268.8→285.2→268.6 MiB，句柄 469→470→476→476；ping 存活。相比 30 轮循环，内存未随轮数持续增长。

## 第 12 轮：8192² 超大图路径实测

- 生成 8192×8192 PNG（1,990,331 B）；`project_open` 返回 ok，墙钟 692ms，sourceSize=**3999×3999**（程序按 1600 万像素上限自动缩放）；`renderMs=404`、`render.active=gpu`、device=AMD Radeon RX 9070 XT、error 空。
- 内存：工作集 176.5→1053.6 MiB，峰值 1104.3 MiB，句柄 460→471；`layers_export` ok、787ms、5 个文件；ping 存活。
- 边界：仅验证“8192 输入在程序 1600 万像素上限内自动缩放后可用”，未验证 67MP 原生全分辨率处理（程序设计上限）。

## 第 13 轮：R8 CPU 缓存释放

- `ImageProcessor::releaseBaseCache()` + `loadImageFromPath` 入口调用。实测工作集：1083 图 270.7 MiB → 8192 输入 1074.0 MiB（renderMs 317）→ 切回 512 图后 **236.1 MiB**（renderMs 43），表明大图缓存随换图释放，小图重新渲染正常。
- 回归：9 套 53 项单测全部通过；MCP 动态 15 项 PASS、FAILED=0。未对换图峰值做新旧构建对比，仅验证释放后内存回落与功能正常。

## 第 14 轮：R4 GPU 失败回落路径动态验证

- `gpurenderbackend.cpp` 新增 env-gated 故障注入 `PCBLG_TEST_FORCE_GPU_FAIL`（仅测试时设置）。
- 正常进程：open real_art ok、backend=auto、active=gpu、error 空、renderMs 22、导出 ok 5 文件。
- 注入失败进程：open ok、backend=auto、active=cpu、error=forced-gpu-failure-for-test、renderMs 43、导出 ok 5 文件。
- 两组 5 个 PNG 的 SHA-256 **完全相同**（0 差异图层）→ 失败被记录、正确回落 CPU、输出不变。R4 关闭。

## 第 15 轮：AUD-06 包围盒裁剪（第二轮性能优化）

| 区域数 | 原始 | 第 5 轮分桶 | 第 15 轮包围盒 | 第 15 轮 renderMs 样本 |
|---|---|---|---|---|
| 64（8×8） | 138 ms | 93 ms | **64 ms** | [64, 56, 76] |
| 256（16×16） | 524 ms | 177 ms | **66 ms** | [66, 66, 65] |

- 输出一致：N=8 与 N=16 各导出 5 个 PNG，与第 5 轮 `after_8`/`after_16` 的 SHA-256 **全部相同（0 差异）**。
- 单测：9 套 **53 项**全部通过（含 `adaptive_halftone_tests` 6 项金标：多区域金标 `ec31602c…`、baseSilk/grayMin 金标 `9fd0bee2…` 等）；MCP 动态 15 项 PASS、FAILED=0。
- 区域数 ×4 耗时从 ×1.9 降到 ×1.03。

## 第 16 轮：独立审查 verifier-round6plus + 两项跟进修复

独立只读审查 `65a0993..dd1c2ae`（AUD-10/AUD-13/重入闸门/RO-1/R8/GPU 注入/AUD-06 包围盒/F06/F15）：AUD-13、重入闸门、RO-1、R8、GPU 注入、AUD-06 包围盒、F15 判为 OK；发现 2 个缺陷并已修：

| 项 | 审查发现 | 修复与实测 |
|---|---|---|
| AUD-10 | 折叠分组会禁用内部控件，`permissionError` 先查 `enabled` 返回 `Control is disabled`，不等于 `Control is hidden` → 新流程不重试，旧流程能成功（自动化 API 回归，中） | 重试条件扩为 `hidden || disabled`，且仅当 `expandCollapsibleGroupFor()` 返回 true 才重试。实测折叠 `QGroupBox_1` 后 `speckMinArea` `visible=False, enabled=False` → `set` 成功、分组展开、值 0→1 |
| F06 | 极端长宽比默认值自拒：99×20000 源图默认 `0.5×100`，`expectedH=101.01`、`tolH=1.0`，差 1.01 被拒（低） | 容差改 `expectedH×1% + 0.005 + 0.005/srcAspect`；下界 `<0.1` 与对话框统一；默认值低于下限时由短边反推。实测 99×20000 `0.5×100` 通过 / `100×100` 拒绝；20000×99 `100×0.5` 通过 / `100×100`、`0.1×0.1` 拒绝 |

- 另验证 UI 缩放：点击 150%/100%/75% 均返回 ok 且窗口截图哈希随缩放变化（150% 298,204 B、75% 268,679 B、100% 280,773 B），恢复 100% 后哈希与初始一致。
- 回归：MCP 动态 15 项 PASS。

## 第 17 轮：F14 上限测试补全 + AUD-13 ack 语义

- `dxf_parse_tests` 新增 2 项，套件 5 → **7 passed**（838ms）：`excessiveEntityPairsAreRejected` 生成 2,000,004 组（约 16 MB）→ `!ok` 且错误含“过多”；`negativeCoordinatesStillStitch` 负坐标方形 4 段乱序 → `ok` 且归一化轮廓覆盖 0..1（minX<0.01、maxX>0.99、minY<0.01、maxY>0.99）。
- AUD-13 ack：`app_state.automation` 现同时暴露 `lastApplied` 与 `lastRejected`，共用单调递增 serial。实测滑块 → `lastApplied={id:goldThreshold, serial:1}`；expand → serial 2；collapse → serial 3；`lastRejected` 全程 `{}`。
- 回归：9 套 **55 项**全部通过；MCP 动态 15 项 PASS。

## 第 18 轮：R-23 重入闸门确定性验证

- 新增 env-gated 探针 `PCBLG_TEST_NESTED_CALL`：最外层 `automationCall` 置位后主动递归调用一次，模拟 `processEvents` 期间被派发的第二请求。
- 设置探针：`app_state.automation.nestedProbe = {"rejected":true,"error":"Automation busy: nested call rejected while another call is in progress"}`；`project_open` 仍 ok、sourceSize 1083×1160、renderMs 20（状态未被嵌套请求改写）。
- 不设置探针：`nestedProbe = {}`，行为不变。
- 回归：MCP 动态 15 项 PASS、FAILED=0；12 类畸形工程 12/12 恢复。

## 第 19 轮：.eprj3 几何分支测试 + DPI 缩放矩阵

- 新增 `eprj3_geometry_tests`（5 passed）：`customOutlineWritesPolygonPath`（DXF 归一化轮廓写入 layerId 11，首点 `"L"`，100×50mm 下首点 (0, 1968.5) mil、第二点 (3937, 1968.5) mil）、`holeExportsRoundHoleAndPad`（ROUND hole + layerId 12 + ELLIPSE pad）、`mismatchedAspectIsRejected`（2:1 源图 100×100mm 拒绝、100×50mm 通过）。
- 合计 **10 套 60 项**全过。
- **DPI 缩放矩阵**（此前未验证）：`QT_SCALE_FACTOR` 默认 / 1.25 / 1.5 / 2.0 四组独立进程；窗口截图 1500×1000 / 1875×1250 / 2000×1227 / 2000×1080（maxWidth 2000 上限生效），每档导出 5 图层 SHA-256 与默认**完全一致（0 差异）**——界面缩放不影响导出像素。

## 第 20 轮：.eprj3 数字格式化优化被实测否决

- 假设：`fmtNum()` 每顶点 3 次临时 `QByteArray` 分配，改 `snprintf` + 预分配应更快。
- 实测（自建 `eprj3bench`，每档 6 次取最小值）：3000×2000 原 247ms vs 新 322ms（**慢 30%**）；2000×1500 原 109 vs 新 118（慢 8%）；1000×800 原 27 vs 新 30（慢 11%）。
- **结论：回退。已 `git checkout` 撤销，代码保持原实现。** 同时记录测量方法教训：该基准单次波动可达 30%+，首次 3 样本与 5 样本分别得出相反结论，必须以多档 min 比值一致方向为准。

## 第 21 轮：.eprj3 坐标格式化查表（已落地）

| 掩膜尺寸 | 原实现 min / 中位 | 查表版 min / 中位 | 比值 |
|---|---|---|---|
| 3000×2000（148,887 子路径） | 219 / 309 ms | **86 / 97.5 ms** | 0.393 |
| 2000×1500 | 101 / 118.5 ms | **40 / 47 ms** | 0.396 |
| 1000×800 | 28 / 32 ms | **13 / 21.5 ms** | 0.464 |

- **等价性**：新旧 `.epcb2` 原始哈希因随机 UUID/时间戳必然不同（字节数相同 2,374,012）；剔除这些字段与十六进制串后**归一化文本完全相同**（2,373,844 字符一致）。
- 真实应用：MCP `eprj3_export` 真实插画 1083×1160 → 39ms、10,848 子路径。
- 回归：10 套 60 项单测全过；MCP 动态 15 项 PASS、FAILED=0。

## 第 22 轮：.eprj3 轮廓追踪缓冲复用（已落地）

| 掩膜尺寸 | 原始 | 仅坐标表 | 坐标表+缓冲复用 | 本轮增益 | 累计 |
|---|---|---|---|---|---|
| 3000×2000 | 185 ms | 83 ms | **76 ms** | -8.4% | **-59%** |
| 2000×1500 | 90 ms | 43 ms | **39 ms** | -9.3% | **-57%** |
| 1000×800 | 27 ms | 14 ms | **13 ms** | -7.1% | **-52%** |

- **等价性**：三版 × 5 种配置（1200×900 simplify 0/1、2000×1500、999×1001 simplify 1、777×533），`.epcb2` 剔除随机 UUID/时间戳后三方归一化文本完全相同（如 1200×900 长度 2,373,844）。
- 真实应用：MCP `eprj3_export` 真实插画 1083×1160 → 60/30/42 ms（10,848 子路径）。
- 回归：10 套 60 项单测全过；MCP 动态 15 项 PASS、FAILED=0。

## 第 30 轮：累计改动 vs 基线的后端归因复核（13 场景）

**目的**：此前多轮只做「patched vs 上一轮 patched」，未做「全部累计改动 vs 基线 `5dc6567`」的整实验收；本轮补齐，并对差异做归因。

**结果一：13 场景默认（自动后端）对比**

全部 13 个真实插画/LED 场景，patched 与 baseline 在 `Top_Copper`/`Top_Silk`/`Top_Mask` 三层均有差异。逐像素统计（1083×1160）：

| 层 | 差异像素 | 占比 |
|---|---|---|
| Top_Copper | 257 | 0.020% |
| Top_Silk | 211 | 0.017% |
| Top_Mask | 48 | 0.004% |

**结果二：强制仅 CPU，同一场景再比**

| 对比 | 5 个导出文件 |
|---|---|
| baseline(CPU) vs patched(CPU) | **完全相同**（`bfee2c1a…` 等 5 项哈希逐一相等） |

**结果三：patched 的 CPU 与 GPU 一致性（13 场景 × 5 文件）**

**13/13 场景 CPU 与 GPU 输出逐字节完全相同**（含 Hasl/OSP/白阻焊/边缘两种/平滑/网点/碎点/彩色丝印阈值/JPEG 输入/LED 自动与手动）。

**归因结论**：
- baseline 的 GPU 输出与其自身 CPU 输出**不一致**（Top_Copper `d7a428b3…` vs `bfee2c1a…`）；
- patched 的 GPU 输出**已等于** CPU 输出；
- 因此「13 场景均与基线有差异」全部来自**第 4 轮刻意的 GPU 色相精度修正**（`int(round(hue*100))/100` 对齐 `QColor::hue()`），不是新回归；
- CPU 路径与基线**零差异**，说明 AUD-06/CORE-11/LED-F3/eprj3 三轮优化等改动均未改变 CPU 输出。

**方法教训**：此前「8/11 完全一致」的结论是在特定后端与场景子集下得出的；做整体验收时必须**固定后端**再比，否则 GPU/CPU 差异会被误读为回归。

**交叉验证**：本轮实测三层差异合计 `257 + 211 + 48 = 516` 像素，与第 4 轮记录的「`default_enig` 仅 GPU 模式两版本差 516 / 6.28M 像素（0.0082%）」**完全吻合**。两次独立测量互相印证，进一步确认差异来源就是 GPU 色相修正，而非其他改动。

## 1. 结论摘要

| 维度 | 结果 |
|---|---|
| 单元测试 | **7 套共 42 项全部通过**（progressive 12 / led 5 / edge 5 / board 4 / thin_wire 6 / hsv_parity 5 / led_composite_mask 5），0 failed |
| MCP 动态回归 | 15 项 PASS，FAILED=0 |
| 畸形工程矩阵 | 12 类全部被安全拒绝且服务恢复 |
| 协议攻击面 | 60 次畸形请求后句柄 delta=0；40 并发、9 MiB 请求体、半开连接均存活 |
| 合成素材等价性 | 20 个场景 17 个逐像素完全一致；3 个差异为刻意修复项 |
| 真实插画等价性 | 11 个场景 8 个完全一致；差异全部落在刻意修复路径 |
| 同构建确定性 | 两次独立运行 11 场景哈希全一致（差异非噪声） |
| 审查代理新发现 | 累计 4 个真实回归 + 若干 P3，已全部修复并复验 |

## 2. 审查代理发现的回归缺陷（已修）

| ID | 问题 | 严重度 | 修复 |
|---|---|---|---|
| V3 | 双面工程缺背面图时 `QMessageBox` 未受自动化抑制，MCP 调用弹模态阻塞服务（60s 超时） | **P1** | 4 处导入失败提示加 `m_automationSuppressDialogs` 守卫 |
| V1 | MCP 6 处协议早期错误路径设置 `m_processing=true` 后直接断开，socket 永不 `deleteLater` → 泄漏并绕过 32 上限 | **P2** | 全部改走 `finishRequest(socket)` |
| V4 | `project_open` 双面失败只回滚丝印，不回滚 `m_artMode` | **P2** | 预检两图可读性 + 失败回滚 art/silk |
| BS-2 | 孔被判越界禁用后，3D 预览仍打孔并做轮廓桥接 | **P2** | 3D 两处改用 `resolvePixelGeometry` 结论 |
| ES-2 | 细线判据退化为布尔阈值，**3px 走线被平滑完全抹掉** | **P2** | 改用「组件最大倒角距离 ≤ 平滑半径」 |
| V11/V12/V14 | 教程字号未激活不刷新；DXF 比例被二次钳制；`QFile::size()` 未 open 不可靠 | P3 | 已修 |

## 3. 等价性：合成素材（20 场景）

| 场景 | 结果 |
|---|---|
| plain / enig0 / enig45 / enig90 / enig180 / enig220 / osp / silk200 / silk_force / trans10 / mask4 / lap_edge / canny_edge / speck40 / mesh / size1024 | **逐像素完全一致** |
| enig359 | 差异（色相环绕修复） |
| hasl / hasl_g90 | 差异（HASL 银色判定修复） |
| smooth6 | 差异（曲线边缘修复） |

## 4. 等价性：真实插画（用户提供 1083×1160）

| 场景 | 结果 |
|---|---|
| default_enig（仅 CPU） | **完全一致** |
| edge_canny / mesh / speck60 / white_mask / silk220 / jpeg_input | **完全一致** |
| hasl / osp / edge_lap / smooth8 | 差异，均落在刻意修复路径 |

- **确定性**：同构建两次独立运行 11 场景哈希全一致。
- **差异归因**：`default_enig` 在仅 CPU 模式下两版本完全一致、只在 GPU 模式差 **0.0082%**（516/6.28M 像素），精确对应色相 ±1 度边界翻转的影响面。

## 5. 稳定性与攻击面

| 用例 | 结果 |
|---|---|
| 12 类畸形 .pcblg | 全部 `ok=false` 且 ≤400ms，12/12 恢复 |
| 重复导入 ×3 / 保存加载 ×5 / 导出 ×5 | 全部成功 |
| 快速改参 ×13 | 13/13 |
| 40 并发连接 / 9 MiB 请求体 / 半开请求 | 存活 |
| 60 次协议错误请求 | 句柄 delta=0 |
| 20 轮导入+改参内存 | delta 0.4 MiB |

## 6. 性能（3 次中位数，Qt 6.9.3 + MSVC 14.52，Auto→GPU）

| 尺寸 | 指标 | baseline | patched | 变化 |
|---|---|---|---|---|
| 512² | renderMs | 9.0 | 8.0 | -11.1% |
| 512² | exportMs | 33.4 | 15.3 | -54.1% |
| 512² | loadMs | 404.2 | 254.6 | -37.0% |
| 1024² | renderMs | 25.0 | 25.0 | 0.0% |
| 1024² | loadMs | 672.9 | 405.0 | -39.8% |
| 2048² | renderMs | 87.0 | 81.0 | -6.9% |
| 2048² | loadMs | 675.9 | 559.3 | -17.2% |
| 3968² | renderMs | 343.0 | 349.0 | +1.7% |
| 3968² | loadMs | 628.6 | 1159.8 | +84.5% |

**解读**：
- **无任何可宣称的性能提升**。renderMs 四档均在历史波动范围内。
- 载入耗时的大幅"改善"**不是算法优化**：基线用 `Expand-Archive`（本机 PowerShell 5.1 下不可用），patched 改 .NET `ZipFile`，是"修好原本坏掉的功能"。
- 3968² 载入 +84.5% 仅 3 次样本，原因未定位，已登记 R-15，不作为回退结论。

## 7. 本轮否决的一项审计结论（重要）

原报告 AUD-04 声称"阈值未随预览缩放，导致缩小图上边缘命中减少"。**实测证明相反**：

- Laplacian 密度（每百万像素）s=1.0/0.5/0.25：162,428 → 341,003 → 436,295（**上升**）
- Sobel 密度：443,312 → 545,494 → 658,173（**上升**）
- 原因：两算子**均未归一化**（`4c-四邻` 不除以 4），下采样把柔和过渡压缩成更陡的边，幅值反而增大。
- 按"阈值乘 1/s 或 1/s²"修复会让预览更差：以全分辨率掩码 max-pool 为真值，网格搜索 F1 从 0.527 单调掉到 0.000。

**结论**：AUD-04 标记为「前提错误，不修」，已在 `ALGORITHM_AUDIT.md §3.1` 记录并登记 R-16/R-17。这也说明"读码推断数值行为"的审计结论必须实测验证。

## 8. 仍未验证（第 34 轮更新）

早期此节列出的多数项目**已完成验证**，故按当前状态改写：

**已补上证据（原列于本节、现已验证）**

- GPU 失败回落：由 `PCBLG_TEST_FORCE_GPU_FAIL=1` 故障注入确定性验证（R4）。
- 彩色丝印导出、双面导出、DXF 板框导入：动态实测 + 单元测试（`layer_export_tests`、`board_import_dxf_tests`）。
- DPI/缩放矩阵：`QT_SCALE_FACTOR` 1.25/1.5/2.0 导出哈希不变；UI 缩放 75/100/150%。
- 8192×8192：按 1600 万像素上限自动缩放为 3999×3999 后验证（R-24）。
- 长时间稳定性：**100 轮**混合循环 fails=0。
- AUD-06、F14、AUD-10、AUD-13、R8、RO-1、LED-F3、LED-F6、CORE-11、AUD-15：均已修复并有单测或动态证据。

**仍然未验证（本机无法取得证据，不得默认成功）**

- HASL/OSP 的实板或第三方工具校验（现有仅离线数值模型与像素方向佐证）。
- `.eprj3` 在嘉立创 EDA 专业版中实际加载（结构层已由 `tests/tools/validate_eprj3.py` 独立校验，6 变体 PASS、变异自检 5/5）。
- 3D 预览观感目视；多显示器跨屏。
- F15 在「日志写出后立刻断电」极端场景仍需重新导出（其余路径已闭环）。

**已定案不做**：R5（R-25）、F06（见 BUG_AUDIT 第 34 轮定案）。

## 第 47 轮：3D 观感目视验证（此前一直标「未运行验证」）

**方法**：真实 GPU 后端（`app_state.render.active = gpu`，AMD Radeon RX 9070 XT），用 `preview_screenshot(view="3d")` 抓图后**逐张目视**，并对像素做量化统计。截图存于 `D:\Scratch\dsh\20261219-125500-PCB_lightgraph-audit\3dview\`。

| 场景 | 结论 |
|---|---|
| 沉金 + 蓝阻焊（默认） | 板框透视、圆角、走线边缘清晰；板面留白干净 |
| 沉金 + 黑阻焊 | 黑色阻焊正确覆盖，金色走线/细节保留 |
| 喷锡（银色） | 板面偏银灰，与沉金/OSP 明显可区分 |
| OSP（玫瑰金） | 走线呈玫瑰金调，与另两者可区分 |
| 透光模式 + 5 根灯条 | 板面出现暖白辉光，透光窗被点亮 |

**量化佐证（LED 背光）**：开启灯光前后全图平均色 R−B 由 **−11.4 变为 +7.9**（冷偏 → 暖偏，+19.3），方向与「暖白 LED 背光」一致，排除了「只是变亮/只是看起来像」的误判。

**排查过但不成立的疑点**：
1. 板面左侧一片金/暗色散点 —— 2D 合成图同位置同样存在，回溯源图确认那是**烟花棒的飞溅火花**，属忠实还原，非渲染缺陷。
2. `app_state.leds.back3DCount` 在读数为 0 时看似异常；实测切到 3D 后变为 5（与 2D 的 5 根一致），是 `m_3dDirty` 延迟刷新，符合设计。
3. 喷锡整块板面变银灰 —— 阻焊色 alpha 为 200–245（半透明），金属底色透出属预期行为；三档之间可清晰区分。

**仍未验证（客观受限）**：
- **多显示器跨屏**：本机当前会话只有 1 个逻辑显示器（`Screen::AllScreens` 仅返回 `\\.\DISPLAY6`，1463×823）。虚拟机显示适配器存在但未形成第二个逻辑屏，无法构造跨屏场景。
- `.eprj3` 在嘉立创 EDA 专业版打开：本机未安装该软件。

## 第 48 轮：CORE-10 缓存的回归面验证（100 轮长稳 / 小图 / 极端尺寸）

CORE-10 给每个行 band 在栈上加了 `MetalSimCache`：8192 槽 × (4+4+1+4) 字节 = **104 KiB**，且构造时要清零。这是一个**我自己引入的**新开销面，必须单独验证它没有带来回归。

| 验证 | 结果 |
|---|---|
| **100 轮混合循环**（开图→调参→图层导出→3D，4 张图轮换） | `fails=0`；工作集 283.4 → 276.6 MiB（**无增长趋势**）；句柄 474 → 479（趋稳）。104 KiB 缓存未造成泄漏。 |
| 小图逐帧（模拟拖动滑块，各 200 次取 min） | 128² **0.993 → 0.952 ms（-4%）**；256² **3.476 → 1.684 ms（-52%）**；512² **14.617 → 4.996 ms（-66%）**。**无小图回归**，缓存初始化开销远小于省下的计算。 |
| 极端小图 1/2/3/8/63 px | 全部正常输出同尺寸结果，无崩溃。 |
| 空图 `QImage()` | 正常返回空结果，无崩溃。 |
| 3999×3999（8192 源缩放后）渲染 + 图层导出 + `.eprj3` 导出 | 全程 2.3s 完成，工作集 184.0 → 1065.3 MiB，句柄 460 → 471；产出 5 个图层 PNG + 完整 `.eprj3`（含 `pcb/`）。 |

**一处自查纠错**：首次跑 8192 场景时我按 `files` 字段统计导出结果得到 0，误以为没导出；实际是**字段名猜错**（我是按猜测写的脚本），目录里 5 个 PNG 与 `.eprj3` 都在。属脚本缺陷，非产品缺陷——与第 36 轮踩过的同类问题一致。

## 第 49 轮：CORE-10 缓存参数的取舍依据 + 打包产物时效性

### 1. 缓存槽数 8192 是有实测依据的，不是拍脑袋

CORE-10 的 `MetalSimCache` 每个行 band 在栈上占 **104 KiB**（8192 槽 × 13 字节 + 对齐）。为确认这个尺寸该不该降，编了 512 / 2048 / 8192 槽三个变体（同一份 `real_art.png`，各 3 次取 min）：

| 槽数 | 栈占用 | `processImage` |
|---|---|---|
| 512 | ~6 KiB | 10.0 ms（比 8192 慢 **43%**） |
| 2048 | ~26 KiB | 8.2 ms（慢 **17%**） |
| **8192（当前）** | ~104 KiB | **7.0 ms** |

结论：**缩小槽数会明显变慢**，当前值不是过度配置；104 KiB 相对默认 1 MiB 线程栈（`PCB_lightgraph.pro` 与各测试 `.pro` 均未改栈大小）是安全的。三者都远快于无缓存的 24.7 ms。

### 2. `dist\` 打包产物已过期，已重建并验证

检查发现 `dist\PCB_lightgraph.exe` 时间戳为 02:15，而 HEAD 已到 03:54 —— **产物缺少 CORE-14 等修复**。已用 `scripts/build-and-package.bat` 重建（时间戳 04:07），并在**剥离 Qt 的干净 PATH**（`env -i`）下验证：

- `/health` 返回 ok；`tools/list` **14 个工具**；
- 打开 1083×1160 与 2048×2048 后 `render.active` 均为 **gpu**（AMD RX 9070 XT），`error` 为空 —— 说明 `windeployqt` 拷入的运行时足以支撑 GPU 路径，打包不缺件。

**一处需要说明的现象**：刚启动、尚未打开图片时 `render.active` 显示 `cpu`，一度怀疑 GPU 回落。查证后确认是**初始值**而非失败：GPU 只在真正渲染时初始化，打开图片后立刻变 `gpu`，`error` 始终为空。属正常设计。

## 第 50 轮：用官方格式规范给 `.eprj3` 校验器补外部基准

**动机**：此前的 `validate_eprj3.py` 只验证「内部自洽」（ticket 连续、BLOB 引用存在、SHA-256 对得上）。如果对格式本身理解错了，再自洽也说明不了什么。而「`.eprj3` 能否在编辑器打开」一直标为未验证。

**外部基准来源**（公开官方文档）：
- [嘉立创EDA 命令行客户端文档](https://prodocs.easyeda.com/cn/api/guide/cli.html)：`.eprj3` 是文件夹工程；`.esch2/.epcb2/.epan2` 统一记录格式 `{"type":…,"ticket":…,"id":…}||{载荷}|`，**行尾必须 `|` + LF，明确要求 LF 而非 CRLF**。
- [EasyEDA Format Reference](https://prodocs.lceda.cn/en/format/index/)：官方类型索引（含 `TPcbImage`、`TPcbPoly` 等全部原语）。

**核对结果（对导出文件的实测）**：

| 官方硬约束 | 实测 | 结论 |
|---|---|---|
| 每条记录以 `\|` + LF 结尾 | 36 行，`ends with b"\|\n"` = True | 符合 |
| 禁止 CRLF | `CRLF: 0`、`bare LF: 36` | 符合 |
| `\|\|` 分隔外壳与载荷 | 36 行全部恰有 1 处 `\|\|` | 符合 |
| 记录类型在官方索引内 | DOCHEAD/META/CANVAS/LAYER/LAYER_PHYS/ACTIVE_LAYER/D3_ATTRIBUTE/POLY/IMAGE 均在索引中 | 符合 |

**校验器增强（已落地）**：
- 新增 **CRLF 检测**（官方明文要求 LF）。
- 新增**元素类记录 `id` 必须为 16 位小写 hex**（`IMAGE`/`POLY`/`OBJ`）。

**两次自我更正（都是我加规则加过头）**：
1. 一开始对所有记录一刀切要求 `id` 为 16-hex → 实测发现本项目的 `META`/`CANVAS` id 是类型名、`LAYER` 是 `["LAYER",n]`、`DOCHEAD` 无 id，且官方 CLI 文档里 `ATTR` 也用复合 id。改为只校验元素类。
2. 随后把 `BLOB` 也纳入 16-hex → `color_silk` 变体立刻 FAIL，因为 `BLOB` 的 id 是 **64 位 SHA-256**（已有专门校验）。已排除。

**回归**：`r30-val` 六个导出变体（color_silk / plain / white_mask / rounded_hole / finish_hasl / finish_osp）全部 **PASS**；校验器自检 **7/7**（新增 CRLF 与空 id 两项）。

## 第 52 轮：把第 51 轮的位序教训固化为跨模块不变式测试

**背景**：第 51 轮发现 `speckfilter` 的 state 位序与 `buildSmootherLut` 的色表下标互为反序。这类错误不会被「内部自洽」的测试发现，只能在**模块边界**上直接对照。

**先把仓库里所有「状态/元组 → 色表下标」的消费方查了一遍**（`grep` 全部 `lut[`/`palette[` 索引点），共三处：

| 消费方 | 下标构造 | 结论 |
|---|---|---|
| `EdgeSmoother::applyImpl` | `tuple = (tuple<<1) \| before[i]`，i 依次 copper/mask/silk/bottom | 与 `buildSmootherLut` **一致**（既有代码本就正确） |
| `ImageProcessor`（CPU） | `(metal?16:0)\|(bare?8:0)\|(maskOpen?4:0)\|(copperUnder?2:0)\|(silk?1:0)` | 即 `buildCompositeLut` 的定义本身 |
| GPU 着色器 | 同上，`lut = v & 31`（正确忽略 bit5 的 `bottomOpen`） | 与 CPU **一致** |
| `SpeckFilter` | 本文件 state `1<<li`（copper=bit0） | **与上述相反**，须经 `lutIndexForState()`（第 51 轮已修） |

**顺带核实的两处越界疑虑（均无问题）**：
- `speckfilter` 的 `palette[8]`/`hasPalette[8]`：`topCount = qMin(3, layers.size())`，状态最大 7，安全。
- `EdgeSmoother` 的 `palette`/`hasColor`：`std::vector<...>(1u << layerCount)` 动态定尺寸，安全。

**新增测试 `lutIndexConventionsAgreeAcrossModules`**（`adaptive_halftone_tests` 8 → 9 项）：
- 断言色表本身四种「单层」状态的颜色两两不同（否则无法区分材质）；
- 对 10 组材质组合，同时验证 `EdgeSmoother` 式 tuple 构造与 `SpeckFilter::lutIndexForState` 的换算结果**都等于**语义下标 `copper<<3|mask<<2|silk<<1|bottom`；
- 端到端抽查「仅丝印」不得解析成「仅阻焊」的颜色。

**变异验证**：把 `lutIndexForState` 改回恒等映射后，**两个**用例同时失败——
`仅铜: state=0x1 -> lut index 1, expected 8` 与
`SpeckFilter::lutIndexForState(state): Actual 1, Expected 8`。

**回归**：13 套 **92 项**全过；冒烟 22/22；动态 15 项 PASS；**13 场景 × CPU/GPU 13/13 逐字节相同**。

## 第 53 轮：引入官方校验器作为外部基准，并据此修复 EPRJ-1

**为什么需要它**：`validate_eprj3.py` 只能证明「文件内部自洽」。字段名写错、必填字段缺失时，内部照样自洽——第 46/51 轮的位序 bug 与第 53 轮的 `folder` 缺失都属这一类。

**工具来源**：官方仓库 [`easyeda/easyeda-format-skill`](https://github.com/easyeda/easyeda-format-skill) 的 `skill_en/validate-source.js`，零 npm 依赖，内嵌官方类型定义与 JSON Schema。已原样收入 `tests/tools/official_validate_source.js`。

**首轮校验结果（修复前 → 修复后）**：

| 导出变体 | 修复前 | 修复后 |
|---|---|---|
| plain / white_mask / rounded_hole / finish_hasl / finish_osp / color_silk | 6/6 均 **1 error**（`SCHEMA_REQUIRED: 缺少必填字段 "folder"`） | **0 error / 0 warning** |

**说明**：唯一残留的 `INFO REF_UNVERIFIABLE` 是 `META.board` 指向工程内另一份文档（`.eprj3` 描述的工程树），单看 `.epcb2` 无法校验，属设计如此。官方校验器明确把它归为 info 而非 warning。

**结论更新**：`.eprj3` 导出的合规性此前只靠自洽 + 我读官方文档文本推断；现在有了**官方工具**的机器校验。**仍然未验证**的只剩「在嘉立创 EDA 专业版里实际打开」这一项（本机未安装该软件）。

## 第 56 轮：把官方校验的覆盖范围补齐到 9 种导出配置

**发现的覆盖缺口**：第 53/54 轮的官方校验只跑了 6 个变体（plain / white_mask / rounded_hole / finish_hasl / finish_osp / color_silk）。这 6 个**都不含层 13**，因为都没开灯光——也就是说之前从未用官方校验器验过 LED 灯条写入的 `POLY` 图元（`layerId=13`）。

**补测结果（两套校验器交叉验证）**：

| 导出配置 | 记录数 | 官方校验 |
|---|---|---|
| plain（默认） | 36 | 0 error / 0 warning |
| white_mask（白阻焊） | 36 | 0 error / 0 warning |
| rounded_hole（圆角+贯通孔） | 37 | 0 error / 0 warning |
| finish_hasl（喷锡） | 36 | 0 error / 0 warning |
| finish_osp（OSP） | 36 | 0 error / 0 warning |
| color_silk（彩色丝印，含 BLOB 段） | 41 | 0 error / 0 warning |
| **led5（5 根灯条，层 13）** | **41** | **0 error / 0 warning** |
| **double（双面艺术画）** | **38** | **0 error / 0 warning** |
| **double_color（双面+彩色丝印）** | **43** | **0 error / 0 warning** |

自写校验器（含清单↔PCB 身份闭合）对这 3 个新增配置同样 **PASS**。

**结论**：`.eprj3` 导出在 9 种典型配置下均符合官方 Schema；唯一残留提示是 `META.board` 指向工程内另一份文档（单文件不可校验，设计如此）。

**仍未验证**：在嘉立创 EDA 专业版里实际打开（本机未安装该软件）。

## 第 57 轮：9 种配置导出矩阵可重复执行 + **更正上一轮那批手导出的记录数**

### 更正（上一轮的第 53/56 轮数据有污染）

上一轮我手工逐档导出 9 种配置并记录「记录数」。经本轮新建的矩阵复核，发现那批手工导出**没有复位基线**，前一档的设置会泄漏到后一档，导致两处记录数不实：

| 配置 | 上一轮所记 | 实际（隔离后） | 原因 |
|---|---|---|---|
| `color_silk` | 41 | **40** | 多出的 `PAD` 来自前一档 `rounded_hole` 的「钥匙链贯通孔」设置泄漏 |
| `rounded_hole` | 37 | 37 | 与上一档 `white_mask` 无冲突，未受影响 |

**结论不变**：9 种配置在两套校验器下都是 0 error / 0 warning。变的只是记录数这一列，以及「这批数据是怎么产生的」这一认识。

### 新增 `tests/tools/eprj3_matrix.py`（可重复执行）

逐档导出 9 种配置，每档前**显式复位基线**（`silkMode=0 → surfaceFinish → maskColor → cornerRadius=0 → holeEnable=False`，顺序有意义：彩丝模式下工艺下拉被禁用，必须先退出彩丝），再施加本档选项，然后跑两套校验器。

**为什么必须做脚本而不是一次性手工**：应用内冒烟只覆盖一种配置；而导出格式的分支很多，`IMAGE` / `PAD` / `POLY@13` / `OBJ+BLOB` 各自只在特定配置下产出。若某缺陷只影响 LED 分支，单配置冒烟永远发现不了——第 53 轮缺 `folder` 是全配置共有才被顺带抓到。

### 实测（隔离后）

| 配置 | 记录数 | 自写校验器 | 官方校验器 |
|---|---|---|---|
| plain | 36 | ok | 0 error / 0 warning |
| white_mask | 36 | ok | 0 error / 0 warning |
| rounded_hole | 37 | ok | 0 error / 0 warning |
| finish_hasl | 36 | ok | 0 error / 0 warning |
| finish_osp | 36 | ok | 0 error / 0 warning |
| color_silk | 40 | ok | 0 error / 0 warning |
| led5 | 41 | ok | 0 error / 0 warning |
| double | 38 | ok | 0 error / 0 warning |
| double_color | 43 | ok | 0 error / 0 warning |

`MATRIX: 9/9 configurations passed`。

### 脚本自身的两处错误（都已修）

1. 素材目录写死为仓库根的 `real-assets`，实际在 `build-v180/real-assets` → 9 档全报「Image and output directory required」。已改为按候选列表查找并**在开始时打印实际使用路径**。
2. `project_open` 的返回值没检查，导致「缺图」推迟到导出时才以「导出失败」的形式暴露，误导排查方向。现在打开后立刻核对 `sourceSize`。

## 第 58 轮：冒烟脚本自身的状态污染（第 3–9 步实际跑在彩色丝印模式下）

**发现**：`smoke_matrix.py` 第 2 步把丝印模式设为**彩色丝印**后**从不复位**，而彩色丝印模式会（按设计）把「表面处理」强制为沉金并禁用若干控件（`mainwindow.cpp:2208`、`455-462`）。于是第 3–9 步全部跑在「彩丝 + 沉金」的组合状态里——**步骤名声称的配置与实际测试的配置不一致**。

性质与第 57 轮同一个：不是代码 bug，是**验证手段的缺陷**。之前 23/23 全过是真的，但它们覆盖的不是名字说的东西。

**处理**：

- 第 2 步之后插入复位：`silkMode=0`；
- 新增断言 `2c 退出彩丝后工艺可再设置`——不只是看「设置成功」，还**回读 `silkMode` 必须为 0**（`0=普通`）。只看设置返回值会被「控件已禁用但调用报 ok」这类情况骗过；
- 复位后复位点也顺带验证了「非彩丝模式下 `surfaceFinish` 可用」这条路径（彩丝模式它是禁用的）。

**结果**：冒烟 23 → **24 项，24/24 通过**；复位前后无既有用例由通转败，说明此前污染没有掩盖真实缺陷。

## 第 64 轮：在当前 HEAD 上重测与 v1.8.0 的等价性（自证，不引用旧快照）

**为什么重测**：此前「13 场景与基线一致」引用的是一份早先拍下的快照（`iso-final/patched`）。第 52–63 轮又有若干生产代码与测试改动，快照是否仍代表当前 HEAD，需要重新取证而不是沿用结论。

**两段实测**：

1. **当前 HEAD vs `patched` 快照**：13/13 场景哈希**完全相同** ⇒ 从拍快照到现在，导出输出没有漂移。
2. **当前 HEAD vs 现场重跑的 v1.8.0 基线**（`D:\Github\PCB_lightgraph-baseline` @ `5dc6567`，重新启动基线二进制测量 7 个场景）：

| 场景 | 差异文件数 | 差异像素（逐个文件） |
|---|---|---|
| default_enig | 3 | 257 / 211 / 48 = **516** |
| hasl | 3 | 同量级 |
| edge_canny | 3 | 同量级 |
| mesh | 3 | 同量级 |
| speck60 | 3 | 同量级 |
| light_auto | 4 | 516 + `LED_Placement_Reference` 2789（灯条位置参考图，属 F15/LED 修复预期变化） |
| smooth8 | 4 | 1752 / 3963 / 6435 / 1722（曲线平滑本身改进了边缘，属该功能预期变化） |

**差异性质的判定**：`default_enig` 合计正好 **516 px**，与既有记录「第 4 轮刻意 GPU 色相修正导致 516 px」**完全吻合**；差异全部落在 Top 三层（Copper/Silk/Mask），底层无差异，也对得上。

**顺带核实**：生产代码中**无遗留 TODO/FIXME**（仅第三方 `FluentUI3Style` 有两条，与本次审计无关）。

**结论**：当前 HEAD 相对 v1.8.0 的行为差异**仍限于已归因的几处（色相修正 516 px、平滑改进、LED 位置参考）**，未发现新的、未归因的漂移。

## 第 72 轮：EPRJ-2~5 之后的输出等价性与长稳复验

**为什么复验**：第 68–71 轮连续改了 `eprj3exporter.cpp` 的恢复/失败路径。须确认这些改动没有改变正常导出输出，也没引入内存/句柄增长。

- **13 场景导出哈希**（`iso_one.py`，当前 HEAD 重跑）：**13/13 与既有 `iso-final/patched` 快照逐文件一致** —— 对正常导出无影响。
- **100 轮长稳**（`tests/tools/stability_run.py --port 18765 --rounds 100`，当前 HEAD 重跑）：
  ```
  cycle 1:   workingSetMiB=281.1 handles=470
  cycle 26:  workingSetMiB=286.9 handles=470
  cycle 51:  workingSetMiB=1087.4 handles=476   ← 中途插入 4096² 大图
  cycle 76:  workingSetMiB=274.4 handles=477
  cycle 100: workingSetMiB=274.0 handles=477
  FINAL rounds=100 fails=0 workingSetMiB=274.0 handles=477 alive=True
  ```
  工作集 281.1 → **274.0 MiB** 无增长；句柄 470 → 477 趋稳。与第 60 轮（278.5→274.0、469→475）一致。

## 第 77 轮：CPU/GPU 一致性在最终 HEAD 上复验

**为什么**：`CPU/GPU 13/13 逐字节相同` 是第 45 轮结论；其后又有多次生产代码改动（EPRJ-2~5 等）。本轮在当前 HEAD 重跑全部 13 场景 × 2 后端（`parity_one.py`，每场景独立进程、`ui_act` 强制点击 `renderBackendCpu`/`renderBackendGpu`）。

| 项 | 结果 |
|---|---|
| `app_state.render.active` 实际值 | CPU 组全为 `cpu`、GPU 组全为 `gpu`（强制生效） |
| 每场景导出文件 | 5 个 PNG |
| 13 场景哈希比对 | **13/13 逐字节相同** |

## 第 81 轮：MCP 随机畸形输入 fuzz（一次性验证，脚本在 scratch）

**做法**：对运行中的服务发 300 次随机 `tools/call`——工具名随机取 14 个之一、`arguments` 随机给错误类型（null/数/数组/对象/超长串等，**不含任何可写路径**，避免副作用）；另加 5 个原始报文（非法 JSON、未知 method、params 类型错误）。seed 固定 1234。

**结果**：
- 305 个请求**全部**得到合法 JSON-RPC 响应（`result` 或 `error`），`bad=0`；
- 之后 `/health` 仍 200 `{"ok":true,"service":"mcp"}`，`app_state` 正常，进程存活。

## 第 82 轮：`.pcblg` 加载器随机文件 fuzz（一次性验证，脚本与样本在 scratch）

对 `project_open` 投喂 82 个畸形工程文件（seed 4321）：60 个随机字节（0–16 KB）、14 个**合法工程截断**（0 B 到倒数 1 字节）、8 个**位翻转**（1–20 处）。

**结果**：**82/82 全部返回 `ok:false`（干净拒绝），无 `rpc_error`、无崩溃**；另测目录路径 / 不存在路径 / 空串 → 均返回错误。之后 `/health` 200、`app_state` 正常。

## 第 83 轮：`ui_act` 随机操作 fuzz（一次性验证，脚本在 scratch）

**做法**（seed 777）：从 `ui_list` 的 276 个 enabled 控件里取 87 个可操作控件（QSlider/QCheckBox/QComboBox/QGroupBox），随机 200 次 `ui_act`（随机 action + 随机越界/合法 value）；再 50 次非法 id / 非法 action。

**结果**：
- 250 次调用 **transport 错误 0、rpc_error 0**；69 次成功、181 次带明确原因被拒（如 `Control is hidden` 49、`Slider value is out of range` 28、`Checkable button value must be a boolean` 26、`Combo option does not exist` 6、`value is required` 13）。
- 之后 `/health` 200、`app_state` 正常；`project_open` + `layers_export` 仍成功（导出 6 PNG + 1 DXF —— 随机点击把「导出板框」类选项打开了，属 fuzz 预期副作用）。

## 第 84 轮：preview/lighting/tutorial 数值边界 fuzz（发现 3D click 缺失并修）

**fuzz**（seed 99）：对 `preview_zoom`、`preview_screenshot`、`preview_pointer`、`lighting3d_set`、`tutorial_control`、`preview_state` 传极端数值（0 / 负数 / ±1e9 / 1e-9 / ±1e308）与越界组合，先载入真实插画后再跑。

- 64 次调用：**transport 0、rpc_error 0**；28 成功，36 带原因被拒（`zoom must be 0.2..8`、`maxWidth must be an integer in 1..8192`、`Center or anchor is outside...`、`Pointer is outside 3D viewport` 等）。之后 `/health` 200、`app_state` 正常。
- **发现**：`preview_pointer` 的 schema `phase` 枚举有 `click`（2D 分支也支持），但 **3D 分支没有** → 传 `view=3d, phase=click` 返回 `Unknown pointer phase`。
- **修复**：3D 分支补 `click`（press+release 两次事件）。实测 3D 下 `move/press/release/click` 全 `ok:true`，`bogus` → `Unknown pointer phase`，视口外 → `Pointer is outside 3D viewport`。
- 回归：`run_all` **6/6 套通过**。

## 第 86 轮：`preview_pointer` 的 button 枚举校验（发现 3D 分支缺校验并修）

逐枚举探测 `preview_pointer` 的 `button`（schema enum: left/middle/right）：

- **2D 分支**：`bogus` / 空串 → `Unknown button`（已校验）
- **3D 分支**：`bogus` / 空串 → **`ok:true`（静默当成 left）** ← 缺陷
- 修复：3D 分支补 `if (buttonName != "left" && != "middle" && != "right") return failure("Unknown button")`。
- 修复后实测：3D `left/middle/right` → ok；`bogus`/空串 → `Unknown button`；缺省 button 的 `click` 仍 ok。
- 回归：`run_all` **6/6 套通过**。

## 第 87 轮：`project_open` 的 artMode/silkMode 枚举校验（发现静默忽略未知值并修）

逐枚举探测（schema：`artMode` enum backlit/double_sided；`silkMode` enum normal/color）：

- 修复前：`artMode="bogus"`、`silkMode="bogus"` → **`ok:true`（未知值被静默忽略，当作未传）**
- 修复：`project_open` 加枚举校验——未知值返回 `Unknown silkMode (expected normal or color)` / `Unknown artMode (expected backlit or double_sided)`。
- 修复后实测：`bogus` → false（带上述消息）；`backlit` / `normal` / `color` / `double_sided`(+backPath) → true。
- 另核对：`tutorial_control` 5 个 action 全 `ok`、`bogus` → `Unknown tutorial_control action`；`ui_act` 的 7 个 action 均在 `automationui.cpp` 有实现（由各控件 `actions` 列表决定）。
- 回归：`run_all` **6/6 套通过**。

## 第 88 轮：路径错误健壮性探测（layers_export / project_save）

- `layers_export` directory 指向**已存在文件** → `Cannot create output directory` ✔
- directory 为空 → `Image and output directory required; wait for animations` ✔
- `project_save`：空串 / 非 `.pcblg` → `Loaded image and .pcblg path required` ✔；父目录不存在 → `Save failed` ✔
- ⚠ 本次探测**误以为 `Z:` 是不存在的盘**，实际 `Z:` 是映射网络盘（`\\DESKTOP-5G121L4\Backups`）；`layers_export` 按设计创建了 `Z:\no_such_dir\x` 并写入 5 个 PNG。**已立即删除该目录树（5 文件 + 2 目录）并核实 `exists=False`**。教训：探测路径一律只放在 scratch 目录内，不要假设某盘符不存在。

## 第 90 轮：中英文切换动态验证（原先只标「代码确认」）

用 `ui_list` 取当前控件名 → `ui_act langEn` → 再取 → `ui_act langZhCN` → 再取：

- 切换前：`QLabel_1` = `<b>核心参数控制</b>`、`groupRegions` = `区域选择/编辑`、`QLabel_2` = `画笔粗细: 24` …
- 切英文后：`<b>Core Parameters</b>`、`Region Selection / Edit`、`Brush Size: 24` …
- 切回中文后：**控件名集合与切换前完全相等**（`n2 == n0` True）。
- 三个 `ui_act` 均返回 `accepted:true, applied:pending, queued:true`（动画队列）。

## 第 91 轮：新手教程动态验证（原先只标「代码确认」）

- 教程卡片控件在 `ui_list` 中可见：`tutorialScale`、`tutorialChapters`、`tutorialCollapse`、`tutorialClose` 等。
- `tutorial_control start_basic` → `stepId=welcome`；随后 `goto 1/2/3` → `import_mode` / `preview_tools` / `mask_finish`（`canAdvance` 随步骤变化）。
- `resize_window(width=980,height=720)` 与 `set_scale(1.2)`（`cardScale=1.2`）均生效；`action=bogus` → `Unknown tutorial_control action`。

## 第 92 轮：界面缩放 75%–150% 动态验证（原先只标「代码确认」）

- `ui_list` 可见 7 个档位动作（75/80/90/100/110/125/150%），初始勾选 100%。
- `ui_act QAction_19`（125%）→ 勾选互斥切换到 125%；**该档下 5 个图层导出哈希与 100% 逐字节相同**；切回 100% 后哈希仍一致。
- **持久化**：设为 125% 后杀进程重启 → 启动时勾选仍是 125%（`QSettings ui/scale`），随后已恢复 100%。
- 仍未测：DPI 缩放矩阵与多屏（本机 1 屏）。

## 第 93 轮：区域撤销/重做动态验证（原先只标「代码确认」）

链路：`project_open` →（区域 0，撤销/重做按钮均禁用）→ `ui_act QPushButton_1`（自动一键分区）→ **区域 4**，撤销启用 → `撤销` → **区域 0**，撤销禁用 / 重做启用 → `重做` → **区域 4**，状态回到撤销启用。

- 三个按钮的状态翻转与 `regionmodel.cpp` 的 `undoCount()/redoCount()` 语义一致。
- 局限：50 步上限、Copy Local / Reset Local 等其他按钮未测。

## 第 94 轮：临时工作区残留回收（TEMP-1）

**发现**：`build-v180/release/temp/` 累积 **485 个 `<PID>` 目录 / 1005 文件 / 305.4 MiB**。确认「正常退出会清理」（`taskkill` 不带 `/F` 后该 PID 目录消失，485→484），故残留全部来自**非正常终止**（崩溃、强杀、断电）。

**修复**：`initTempWorkspace()` 启动时回收 owner 进程已不存在的 `temp/<PID>` 目录；只认纯数字目录名，跳过自身；用 `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` + `GetExitCodeProcess` 判活，能打开的一律保留。

**验证**：
- 启动后 **484 → 9 目录、305.4 → 4.9 MiB**（余下 9 个 PID 被系统其它存活进程复用，保守保留）。
- 显式用例：伪造死 PID 目录 `999999` → 启动后 **REMOVED**；伪造活 PID 目录（用 bash 的 PID）→ **KEPT**。
- 正常退出的析构清理未受影响；`run_all` **6/6**。

## 第 95 轮：实时图片联动动态验证（原先只标「代码确认」）

- 载入 `real_art.png`（1083×1160）后，`temp/<PID>/source.png` 为 824,047 B。
- 用 512×512 的 `eq_512.png` **覆盖**该临时文件（模拟外部画图软件保存）→ **0.6–1.2 s 内自动重载**，`app_state.sourceSize` 由 `{1083,1160}` 变为 `{512,512}`。
- 未测分支：写入非图片时走 `QMessageBox::warning`（模态框会阻塞自动化，故不触发）。

## 第 96 轮：`FUNCTION_INVENTORY` 与台账对账（DXF 板框导入行）

- 原行写「宽高独立钳制、O(n²) 拼接、孔落板外仍导出等问题，**未修**」，与台账矛盾：F03（越界孔不导出）、F08（保持纵横比）、F12（输出下限破坏长宽比）、F14（DXF 上限 + 端网格拼接）**均已修复**。
- 该行改为 **部分验证（单测）**：`board_hole_tests` 4 项、`dxf_parse_tests` 7 项、`board_import_dxf_tests` 5 项全过（本轮实跑确认）；**GUI 对话框内的图形交互仍未运行验证**。

## 第 97 轮：`FUNCTION_INVENTORY` 与台账对账（细碎小点 / 网孔灰度丝印）

- 两行原均写「未改」，与台账矛盾：CORE-14（细碎小点合成回填）第 46 轮已修（穷举 20 万例 35→0），AUD-06（网点 O(区域数×N)）第 5/15 轮已修（256 区域 524→66ms）、CORE-10 记忆化 `processImage` 四档 -68%~-93%。
- 已改为**已验证**并附实测数字；本轮实跑 `adaptive_halftone_tests` → **9 passed**；`lutIndexForState`/`lut16` 的跨模块不变式测试见 `tst_adaptive_halftone.cpp:254/262`。

## 第 98 轮：`FUNCTION_INVENTORY` 对账（光照模拟/叠加）

- 原写「未改；性能/内存与 API 尺寸契约问题见 BUG_AUDIT」，但 LED-F3 台账为「主要方向已修复（第 28 轮）」并有实测（2000×1500 峰值 109.8→74.8 MB、耗时 11→1 ms），LED-F6/F7 亦已修。
- 改为**部分验证（单测 + 实测）**：保留「残余 API 尺寸契约问题见 BUG_AUDIT」这一定性。

## 第 104 轮：MCP 空闲超时（R6）

- 实现：1s 定时器清扫；只断开「不在处理中 + 缓冲区为空 + 静默 >30s」的连接，走 `disconnectFromHost` 交给既有 `disconnected` 处理器统一回收。
- 实测：静默连接 **30.6s** 被关闭；30 个静默连接 32s 后 **0/30 存活**，句柄 496 → **445**（初始 466）。
- 服务端为「一请求一连接」（`finishRequest` 无条件断开），故 keep-alive 复用验证不适用。

## 第 105 轮：边缘三条路径动态验证（原先均只标「代码确认」）

基线 = 默认导出的 5 个 PNG 哈希。逐项切换后比较：

| 操作 | 结果 |
|---|---|
| `edgeStroke`（描边/Canny） | 导出 ≠ 基线 |
| `edgeEnhance`（增强/拉普拉斯） | 导出 ≠ 基线，且 ≠ 描边结果 |
| `edgeStrongThreshold`=120 | 改变导出 |
| `edgeWeakThreshold`=40 | 改变导出 |
| `experimental.edgePrefilterSigma` = 0.3 / 5.0 | 均改变导出 |
| `experimental.edgePrefilterSigma` = 0 | **被拒绝**（`Unable to load project`） |

说明：高斯预滤波**默认已启用**（`enabled=true, sigma=1.1`），但没有 UI 控件，只能经工程 `args.json` 的 `experimental` 段设置——因此用「保存工程 → 改 sigma → 重新载入」的方式验证。

## 第 107 轮：区域局部参数「静默无效」修复 + 区域参数生效验证

上一轮遗留问题是「启用区域局部边缘后导出无变化」，本轮查明并处理：

- **区域参数本身是生效的**：展开 `regionalControls` 且选中区域后，`local_goldThresh` 设 0 / 200 两次都改变了导出哈希。
- 之前不生效的直接原因：**区域参数分组没展开、且没有选中区域**，控件处于隐藏态。
- 但暴露一个真实缺陷（REGION-PARAM）：未选中区域时只隐藏未禁用，`ui_act` 因 hiddenToggle 例外返回 `ok:true` 却什么都没做。已改为同时 `setEnabled(false)`，现在返回 `Control is disabled`。

## 第 109 轮：颜色三链路动态验证（颜色持久化 / 阻焊色 / 彩色丝印）

- **颜色持久化**：取色器把沉金色 `#F0D98C` → `#8CCFF0`，合成图哈希改变；**杀进程重启后色块仍为 `#8CCFF0`**；点「重置」恢复 `#F0D98C`。
- **阻焊色**：蓝/黑/绿/白四次切换，2D 合成图哈希**四次全不同**；白色档丝印自动转深灰。
  - 澄清一处此前的误判：导出的 5 个 PNG 是**二值层**，阻焊色不进导出（白色档因为换丝印色才影响导出），所以「切阻焊色导出不变」是**预期行为**。
- **彩色丝印**：`silkMode` 切彩色后导出**新增 `_Color.png`**，其余 4 个哈希不变。
- 顺带修正用法：`preview_screenshot` 的合法 `view` 是 `composite` / 层名（`top_copper` 等），**`2d` 不是合法值**（会返回 `Unknown preview`）。

## 第 110 轮：区域选区 6 种工具全部动态验证

用 `preview_pointer`（`press`/`move`/`release`）在 2D 合成预览上真实拖拽，逐工具计数：

| 工具 | `regionTool` index | 区域数变化 |
|---|---|---|
| 矩形 | 1 | 0 → 1 |
| 套索 | 2 | 1 → 2 |
| 画笔 | 3 | 2 → 3 |
| 魔棒（单击） | 4 | 3 → 4 |
| 智能套索 | 5 | 4 → 5 |
| 自动分区（另测） | — | 0 → 4（`autoCreated=true`） |

- 手绘区域 `autoCreated=false`，id `[1,2,3,4,5]` **唯一**（REGION-ID 修复的有效性顺带确认）。
- 5 个手绘区域同时存在时 `layers_export` 成功；`撤销` 后回到 4 个。

## 第 110 轮（续）：LED 手动布灯动态验证

- 在 2D 合成预览上用 `preview_pointer` 左键点两点 → `app_state.leds.count` **0 → 1 → 2**（与 `m_ledStrips.size()` 一致）。
- 灯泡开关 `check_lightEnable` **是隐藏控件**，由「灯光 / 显示 / 布灯」分组的展开状态控制：折叠时 `enabled=false`。
- `ui_act QGroupBox_4 expand` 后 `enabled` **false → true**，合成图哈希变化 ⇒ 灯条确实参与渲染。

## 第 111 轮：铜层像素分类语义验证

导出层文件名带 **`_Inverted`**：白 = **没有**该层，黑 = 有。

| `goldThreshold` | 语义 | 铜层白色占比 |
|---|---|---|
| -1 | 整片按金属 | **0.0%**（全黑 ⇒ 整片铜） |
| 45（默认） | 金色判定 | 96.5% |
| 360 | 禁用金属 | 98.1%（几乎全白 ⇒ 无铜） |

- 三个端点的单调关系与 `isMetal()` 的注释语义一致（`goldThresh<0` 返回 true、`>= NoMetalThreshold` 返回 false）。
- 我最初的预期「-1 应全白」是**错的**——忽略了 `_Inverted`；按语义复核后一致，属预期行为。

## 第 111 轮（续）：嘉立创联动——仅验证「未安装」降级路径

- `eprj3_export(showResultDialog=true)` 成功并弹出 `eprj3ResultDialog`。
- 本机**未安装 JLCEDA**，对话框正确显示：「未探测到嘉立创 EDA 专业版客户端（CLI 需要桌面客户端 v4.1.70 及以上并设为半离线/离线模式）。可点击下方按钮直接前往官网下载安装」。
- 一键下单按钮 `btnJlcOrderPcb` 隐藏/不可用（`ui_act click` → `Control is hidden`），**无崩溃**。
- **未验证**：安装客户端后的真实 CLI 调用与下单跳转 —— 客观受限，本机无该软件。
