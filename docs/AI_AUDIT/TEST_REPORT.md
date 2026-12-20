# TEST_REPORT — 构建、单元测试与动态回归结果

## 1. 构建

| 项 | 命令/环境 | 结果 |
|---|---|---|
| Qt 6.5.3 + MSVC 14.52 | qmake + nmake（`D:\Scratch\dsh\20261219-125500-PCB_lightgraph-audit\build_release.bat` 初版） | **失败**：`qvarlengtharray.h(379/890): error C3861/C2065: “stdext”: 找不到标识符`，Qt 6.5.3 与 VS18 STL 不兼容（环境问题，非仓库代码） |
| Qt 6.9.3 msvc2022_64 + MSVC 14.52 | 同上脚本改 Qt 路径；`qmake ..\PCB_lightgraph.pro CONFIG+=release && nmake` | **成功**，`D:\Github\PCB_lightgraph\build-v180\release\PCB_lightgraph.exe` 3,341,824 字节；最终修复后增量构建 exit=0 |
| 基线构建 | worktree `D:\Github\PCB_lightgraph-baseline` @ `5dc6567`，同 Qt/MSVC | **成功**，`build-baseline\release\PCB_lightgraph.exe` 3,341,824 字节 |
| 测试工程构建 | `build_tests.bat`：分别 qmake/nmake `progressive_rendering_tests.pro`、`led_layout_tests.pro`、`edge_smoothing_tests.pro` | **成功**，exit=0，无编译/链接错误 |

> 构建产物与测试输出均在 `build-v180`、`build-tests`（均被 `.gitignore` 的 `*build-*` 忽略）或 `D:\Scratch\dsh\20261219-125500-PCB_lightgraph-audit\`，未进入提交。

## 2. 单元测试（QtTest，Release，Qt 6.9.3）

运行方式：在对应 `build-tests\<suite>\release` 下 `set PATH=C:\software\Qt\6.9.3\msvc2022_64\bin;%PATH%`，`QT_QPA_PLATFORM=offscreen <exe> -o out.txt -txt`。

| 测试套件 | 文件 | 结果 | 覆盖 |
|---|---|---|---|
| progressive_rendering_tests | `tests/tst_progressive_rendering.cpp`（既有，未改） | **12 passed, 0 failed, 0 skipped**（137ms） | 预览像素预算/尺寸、细化阶段顺序、节流合并、代次失效、LED 几何缩放 |
| led_layout_tests | `tests/tst_led_layout.cpp`（新增） | **5 passed, 0 failed, 0 skipped**（12ms） | 自定义多边形板框约束；300×200 遮罩与 600×400 遮罩输出一致且不越出透光窗；1000×1000 竖条 + 直径 10% 钥匙孔时灯条到孔心距离≥孔半径 |
| edge_smoothing_tests | `tests/tst_edge_smoothing.cpp`（新增） | **4 passed, 0 failed, 0 skipped**（4ms） | 96×96 中 64×64 实心块 radius=4：角点 (16,16) 被圆角、边界变化>20 像素；2px 细走线全部保留 |
| board_hole_tests | `tests/tst_board_hole.cpp`（第 2 轮新增） | **4 passed, 0 failed, 0 skipped**（8ms） | 自定义左半多边形 + 孔心在 x=50% 边界：`holeEnabled=false` 且 DXF 不含 CIRCLE；合法居中孔：启用且 DXF 含 CIRCLE |

说明：QtTest 的 Totals 含 `initTestCase/cleanupTestCase`，因此分别为 10/3/2 个业务用例 + 2。

## 3. MCP 动态端到端回归

脚本：`D:\Scratch\dsh\20261219-125500-PCB_lightgraph-audit\mcp_dynamic_test.py`。启动构建版 `PCB_lightgraph.exe` 时设 `PCBLG_SKIP_WELCOME=1 PCBLG_SKIP_TUTORIAL=1`（避免首次欢迎/教程模态阻断自动化）。结果文件 `dynamic-result.txt`，**FAILED=0**：

| 检查 | 结果 |
|---|---|
| initialize 返回 serverInfo.version=1.8.0 | PASS |
| tools/list 数量=12 且含 eprj3_export | PASS |
| project_open 合成 256×256 PNG | PASS（sourceSize 256×256） |
| app_state 可读，renderMs=8，render.active=cpu（小图阈值内）、device=AMD Radeon RX 9070 XT、error 空 | PASS |
| project_save 到 build-v180\mcp-dyn\dyn\saved.pcblg | PASS（976 字节 ZIP） |
| 保存 ZIP 含 source.png + args.json | PASS |
| layers_export 输出 5 文件（Top_Copper/Top_Mask/Top_Silk/Bottom_Mask/LED_Placement_Reference） | PASS |
| 重新 project_open 保存的 .pcblg | PASS |
| 重开后 app_state.fullResolutionCurrent=true | PASS |
| eprj3_export widthMm=1e308 返回 ok=false 且进程存活 | PASS |
| 65 个条目的 ZIP 作为 .pcblg 导入被拒绝（ok=false） | PASS |
| ZIP 炸弹尝试后 ping 仍成功 | PASS |
| 客户端发完整请求后立即断开，0.5s 后 ping 仍成功 | PASS |
| JSON-RPC 通知返回 `HTTP/1.1 202 Accepted` | PASS |

另：1024×1024 合成图导入后 `app_state.render = {active:"gpu", backend:"auto", device:"AMD Radeon RX 9070 XT", error:""}`，renderMs=65 —— 证明本次修改后的 GLSL 在真实 GPU 上编译并执行成功（修复过程中曾因把 C++ lambda 写进 GLSL 导致 shader-compile 错误，已改为 GLSL `hueDistance` 函数并复测通过）。

## 4. 基准运行中的失败与诊断

- 首次基准尝试 4096×4096：`project_open` 180s 超时。检查进程 Responding=True、CPU≈1.0s、窗口标题存在、18766 端口无响应；源码确认 `loadImageFromPath` 对 ≥1600 万像素弹 `QMessageBox::information`，MCP handler 同步阻塞。记为 DYN-1，改用 3968×3968 完成四档基准。
- 基线版 4 档 `project_open .pcblg` 全部失败：`app_state.projectArchiveError` 原文（解码后）为 `Expand-Archive : 找不到“ExtractToDirectory”方法的重载… MethodCountCouldNotFindBest`。修复版使用 .NET ZipFile 后 4 档全部成功。该失败是基线真实行为，不是测试脚本问题。

## 5. 未验证项

- HASL/OSP 模式逐像素运行对比、彩色丝印导出、双面导出、DXF/PNG 异形板框导入、`.eprj3` 在 JLCEDA 中打开、嘉立创下单联动。
- 3D 预览人工目视、上下文重建复现（AUD-05 修复仅编译+代码验证）、教程、语言切换、DPI/多屏/缩放。
- 8192×8192、CPU-only、LED 模拟耗时、长时间稳定性/内存泄漏、多线程压力。
- 新 LED/曲线平滑测试只覆盖各自构造场景，不构成全算法等价性证明。

## 6. 第 2 轮复测（2026-12-19）

- 主程序与 4 套测试工程最终增量构建 exit=0。修复 AUD-12 时曾因 lambda 只捕获 `[s]` 导致 `error C3493`，改 `[this, s]` 后通过（过程记录，不是遗留缺陷）。
- 单测：progressive 12、led 5、edge 4、board 4，全部 0 failed。
- MCP 动态：`mcp_dynamic_test.py` 再次 FAILED=0（15 项 PASS）。
- F13 动态：喷锡(1)→彩色丝印→保存→重开：`('color',0,1)`；切回普通：`('normal',1,1)`。
- DYN-1：`bench_4096.png` 经 MCP 导入 `ok=True`、`sourceSize=3999×3999`、墙钟 559ms、`active=gpu`、`error=""`，随后 ping 成功。
- GPU/R8：2048²(gpu) → 256²(cpu，触发 `releaseCaches`) → 2048²(gpu) 成功，`error=""`；GPU 失败回落路径未人为触发。
- 输出一致性：重跑 patched 四档首轮，5 个图层 PNG 与 baseline SHA-256 全部一致（导出目录多出的 `project.pcblg` 不计；其 args.json 新增 `normalSurfaceFinishIndex` 属预期）。
- 单次冒烟 renderMs：512=12、1024=22、2048=77、3968=431 ms；单次数据不替代 `PERFORMANCE_BASELINE.md` 的 3 次中位数。
- F08/F09/F12/F15/R7/AUD-11/AUD-12 为编译+代码审查验证，无独立单测/动态场景。

## 7. 第 3 轮：独立验证（详见 VERIFICATION_REPORT.md）

3 个只读审查代理（core / app+IO / GPU）逐 hunk 审查，发现 4 个真实回归 + 3 个 P3，全部修复后复验：

| 用例 | 结果 |
|---|---|
| 4 套 QtTest | progressive 12 / led 5 / edge 4 / board 4，全部 0 failed |
| MCP 动态回归 15 项 | FAILED=0 |
| 12 类畸形 .pcblg | 全部 `ok=false` 且 ≤400ms，12/12 恢复；修复前双面用例会 60s 超时 |
| 60 次协议错误请求 | 进程句柄 467 → 467（delta=0），服务存活，connections=1 |
| 40 并发连接 / 9 MiB 请求体 / 半开请求 | 全部存活 |
| 20 轮导入+改参内存 | delta 0.4 MiB，无持续增长 |
| 合成素材 20 场景等价性 | 17 个逐像素一致；3 个差异为刻意修复（enig359 / hasl / smooth6） |
| 真实插画 11 场景等价性 | 8 个完全一致；3 个差异为刻意修复（hasl / osp / edge_lap / smooth8 中） |
| 同构建确定性 | 11 场景两次运行哈希全一致 |

**未验证**：GPU 失败回落路径（显存不足不可控）、HASL/OSP 正确性的实板验证、3D 目视、DPI/多屏、8192、长稳。

## 8. 第 5 轮：新增 2 套测试，共 9 套 51 项

| 套件 | 结果 | 说明 |
|---|---|---|
| 原有 7 套 | 全部通过（progressive 12 / led 5 / edge 5 / board 4 / thin_wire 6 / hsv 5 / ledmask 5） | 重启后重新编译运行 |
| adaptive_halftone_tests（新） | **4 passed** | 多区域自适应网点金标哈希（等于重构前实现输出）、区域隔离 |
| dxf_parse_tests（新） | **5 passed** | LWPOLYLINE、4000 条乱序 LINE 9ms 拼环、>64MB 文件拒绝 |

- MCP 动态 15 项 PASS、12 类畸形工程全部恢复（第 5 轮重新运行）。
- AUD-06 性能：64 区域 138→93 ms、256 区域 524→177 ms；输出哈希不变。
- F06 动态：非等比 `100×100` 被拒绝；`100×107.13`、只传宽度、默认均成功。
- AUD-13：queued combo 操作返回 `applied:"pending"`；`app_state.automation.lastRejected` 字段存在（初始 `{}`）。

## 9. 第 6 轮补充

- `adaptive_halftone_tests` 增至 **5 passed**（新增 `meshWithoutOwnersStillApplies`）；全部 9 套合计 **52 项**通过。
- AUD-10 动态：`ui_act id=edgeStrongThreshold action=bogus` → `ok:false, error:"Control is hidden"`，`groupEdgeOperation expanded=False`；`action=set value=100` → `ok:true`、`expanded=True`、值生效。
- F06-1 动态：见 VERIFICATION_REPORT §0.00。

## 10. 第 7 轮

- F15 回滚动态验证通过（PCB 字节恢复一致）；AUD-13 slider/menu `applied:"pending"` 验证通过。
- MCP 动态回归 15 项 PASS，FAILED=0。
- 单测 9 套 52 项此前通过；本轮代码改动（eprj3exporter 回滚、automationui 异步字段）不触及单测路径。

## 11. 第 8 轮

- 动态验证新增：彩色丝印导出（RGBA 彩色丝印 PNG + 保存/重开）、双面普通丝印导出（6 个 1-bit `_Inverted.png` + 保存/重开）。
- 自动化重入压测：30 轮并发 `tutorial_control resize_window` + `app_state`，30/30 成功、0 busy、0 异常。
- MCP 动态回归 15 项 PASS。单测 9 套 52 项不受本轮 mainwindow 改动影响。

## 12. 第 9 轮

- `adaptive_halftone_tests` 增至 **6 passed**（新增 `baseSilkAndGrayMinBuckets`）；全部 9 套合计 **53 项**通过。
- 稳定性：30 轮混合循环 fails=0（修复只读源图缺陷后）；工作集 274.2→280.8 MiB、句柄 471→476。
- 最小复现：JPG→PNG→JPG→JPG→512→JPG→PNG 全部成功。

## 13. 第 10 轮

- 3D 预览截图：900×720、1071 色（64×64 采样）、最大亮度 254；composite 截图 900×720、721 色。
- 区域选区 + 局部调参：拖拽创建 1 个区域 → `local_goldThresh=120` → 3 个导出层变化 → 保存 offsets `goldThresh:75` → 重开区域仍在。
- MCP 动态回归 15 项 PASS。单测 9 套 53 项不受影响。

## 14. 第 11 轮

- 60 轮稳定性循环 fails=0；工作集 275.2→268.8→285.2→268.6 MiB，句柄 469→470→476→476。
- expand/collapse 返回 `applied:"pending"` 验证通过；MCP 动态 15 项 PASS。单测 9 套 53 项不受影响。

## 15. 第 12 轮

- 8192×8192 PNG 导入：ok、692ms、自动缩放 3999×3999、renderMs 404、GPU 生效；导出 ok、787ms、5 文件；峰值工作集 1104.3 MiB。未测 67MP 原生全分辨率。

## 16. 第 13 轮

- R8 CPU 缓存释放：9 套 **53 项**单测全部通过；MCP 动态 15 项 PASS。
- 工作集：1083 图 270.7 MiB → 8192 输入 1074.0 MiB → 512 图 236.1 MiB；renderMs 22/317/43。

## 17. 第 14 轮

- R4 回落：正常进程 GPU（renderMs 22）vs 注入失败进程 CPU（renderMs 43），导出 5 个 PNG SHA-256 全部相同；错误信息 `forced-gpu-failure-for-test` 被记录。故障注入仅由 `PCBLG_TEST_FORCE_GPU_FAIL` 环境变量启用。

## 18. 第 15 轮

- 9 套 **53 项**全部通过（含 adaptive_halftone 6 项金标）；MCP 动态 15 项 PASS。
- AUD-06 包围盒优化：64 区域 renderMs 93→64ms，256 区域 177→66ms；两组导出各 5 PNG SHA-256 与优化前相同。

## 19. 第 16 轮

- AUD-10 禁用路径：折叠 `QGroupBox_1` → `speckMinArea` `visible=False, enabled=False` → `ui_act set` ok、分组展开、值 0→1、恢复可见启用。
- F06 极端比例：99×20000 `0.5×100` 通过 / `100×100` 拒绝；20000×99 `100×0.5` 通过 / `100×100`、`0.1×0.1` 拒绝。
- UI 缩放：150%/100%/75% 点击均 ok，窗口截图哈希随缩放变化，恢复 100% 与初始一致。
- MCP 动态 15 项 PASS。

## 20. 第 17 轮

- 单测合计 **55 项**全部通过（dxf_parse 增至 7 项：新增 2M 组上限拒绝、负坐标拼接）。
- AUD-13 ack：`lastApplied` serial 1/2/3 对应滑块/expand/collapse；`lastRejected` 保持 `{}`。
- MCP 动态 15 项 PASS、FAILED=0。

## 21. 第 18 轮

- R-23 重入闸门：`PCBLG_TEST_NESTED_CALL=1` 时 `nestedProbe.rejected=true`、error 为 busy 文案；工程状态（1083×1160、renderMs 20）完好。不设探针时 `nestedProbe={}`。
- MCP 动态 15 项 PASS；12 类畸形工程 12/12 恢复。

## 22. 第 19 轮

- 新增第 10 套 `eprj3_geometry_tests`（5 passed）：自定义 DXF 轮廓 → layerId 11 多边形（首点 `"L"`，mil 坐标校验）、钥匙链孔 ROUND + ELLIPSE PAD、非等比拒绝且等比通过。
- 合计 **10 套 60 项**全部通过（dxf_parse 7、eprj3_geometry 5）。
- DPI 缩放矩阵：`QT_SCALE_FACTOR` 1.25/1.5/2.0 下窗口截图尺寸变化，导出 5 图层 SHA-256 与默认一致（0 差异）。

## 23. 第 21 轮

- 单测 **10 套 60 项**全部通过；MCP 动态 15 项 PASS、FAILED=0。
- `.eprj3` 坐标查表：三档基准快 54–61%；新旧 `.epcb2` 归一化文本一致；真实插画导出 39ms。

## 24. 第 22 轮

- 单测 **10 套 60 项**全部通过；MCP 动态 15 项 PASS、FAILED=0。
- 轮廓追踪缓冲复用：在查表基础上再快 7–9%（累计 -52% 至 -59%）；三版 × 5 配置归一化输出一致；真实插画导出 60/30/42ms。

## 25. 第 23 轮

- 新增第 11 套 `thicken_mask_tests`（5 passed）：偶数宽度 2/4/6/8 精确等于目标、奇数 3/5/7/9 不变、width≤1 返回原图。
- 用旧实现（`255adcd:edgesharpener.cpp`）编译同一测试：`evenWidthThickensExactly` **FAIL**（width=2 实际 3）、`oddWidthUnchanged` PASS —— 证明是真实缺陷且修复仅影响偶数宽度。
- 合计 **11 套 65 项**全部通过；MCP 动态 15 项 PASS；12 类畸形工程 12/12 恢复。

## 26. 第 24 轮

- 11 套 **65 项**全部通过；MCP 动态 15 项 PASS、FAILED=0。
- `.eprj3` 边构建转场化：3000×2000 86→78ms、2000×1500 40→39ms、1000×800 13→12ms；7 种配置输出与对照版逐字节相同。

## 27. 第 25 轮

- LED-F3 sqrt 消除：等价性通过（三配置合成图 SHA-256 相同），但计时 2000×1500 慢 0.8%、1000×800 快 11.3%，方向不一致 → **不采纳，已撤销**。

## 28. 第 26 轮

- CORE-11：11 套 **65 项**单测全过；MCP 动态 15 项 PASS；12 类畸形工程 12/12 恢复。
- `esprobe` 实测：峰值内存 3000×2000 521→407 MB（-21.1%）、2000×1500 272→206 MB（-21.8%）；耗时比 1.01 / 0.96；输出哈希四样本全一致。
- 端到端：11 个真实插画场景导出哈希改动前后 11/11 完全相同。

## 29. 第 27 轮

- LED-F6：11 套 **65 项**单测全过；MCP 动态 15 项 PASS。
- 保存一致性实测：自动布灯 6 条 → 滑块改 300 → 工程内 6 条 `radius` 全为 300。
- 等价性：`light_auto`/`light_manual` 四层导出哈希修复前后 0 差异。
- 测试基建：修正 LED 场景时序（先设滑块再点自动布灯、导出前等灯条就绪）后，同场景 3 次运行哈希一致。

## 30. 第 28 轮

- 11 套 **65 项**全部通过；MCP 动态 15 项 PASS。
- LED-F3：局部灯条峰值内存 -32%/-35%，耗时 11→1 ms、21→2 ms；最坏（铺满全帧）持平。
- 输出：四配置合成图 SHA-256 全一致；三场景导出零差异。

## 31. 第 29 轮

- `eprj3_geometry_tests` 5 → **7 项**：新增 F15 崩溃恢复两项，全过；合计 **11 套 67 项**。
- `interruptedExportRollsBackPcb`：构造「PCB 已替换为 NEW-PCB-CONTENT、清单仍旧、日志残留」现场 → `recoverInterruptedExport` 返回 true，PCB 读回与旧字节**完全相同**，日志与 `.prev` 已清除，二次调用返回 false。
- `completedExportLeavesNoJournal`：正常导出后无 `.journal` / `.prev`。
- 真实导出（首次 + 覆盖）：ok，工程目录零残留。MCP 动态 15 项 PASS。

## 32. 第 30 轮

- 新增独立校验器 `tests/tools/validate_eprj3.py` 与变异自检 `selftest_validate_eprj3.py`（自检 5/5）。
- 6 种导出变体结构校验全 PASS：plain / finish_hasl / finish_osp / white_mask / rounded_hole / color_silk。
  - plain 与三种工艺、白阻焊：36 行、4 个 IMAGE、0 BLOB；
  - rounded_hole：37 行、含 PAD 记录；
  - color_silk：41 行、3 IMAGE + 1 OBJ + 1 BLOB（`header.id` 经独立 SHA-256 复核与 `content` 一致，base64 解出合法 PNG 头）。

## 33. 第 31 轮：累计改动 vs 基线的后端归因

- 13 场景（11 真实插画 + LED 自动/手动）在**自动后端**下 patched 与 baseline 均有差异：Top_Copper 257 px（0.020%）、Top_Silk 211 px（0.017%）、Top_Mask 48 px（0.004%）。
- **强制仅 CPU**：baseline 与 patched 的 5 个导出文件哈希**完全相同**。
- **patched 的 CPU vs GPU**：**13/13 场景逐字节相同**。
- 结论：差异全部来自第 4 轮 GPU 色相精度修正（baseline GPU 自相矛盾，patched 已对齐 CPU）；CPU 路径与基线零差异。

## 34. 第 32 轮

- 新增第 12 套 `board_import_dxf_tests`（5 passed）：DXF 载入成功并切换到 DXF 形状、比例保持（3:2 与 3:1 两档）、无效 DXF 被拒且不改变形状选择。
- 合计 **12 套 72 项**全部通过。

## 35. 第 33 轮：R5 实测定级 + 100 轮稳定性

**R5 阻塞量化（3999×3999，MCP 墙钟）**：

| 操作 | 阻塞 | 说明 |
|---|---|---|
| 单次参数变更 `ui_act` | **2–14 ms** | 走渐进预览（低分辨率），不是全分辨率 |
| 连续快速 3 次变更 | 2 / 14 / 13 ms | 同上，拖动时不冻结 |
| 松手后全分辨率固化 | **344 ms**（`renderMs`） | 发生在事件循环空闲时的一次性细化 |

**结论**：审计原描述「整帧同步阻塞 + 代次不能取消已开始的帧」需要修正——渲染路径内**不调用 `processEvents`**，一旦开始渲染就不会派发事件，代次不可能中途变化，因此「取消已开始的帧」在当前单线程模型下不可达；入口处的代次检查已能丢弃过期请求。GUI 冻结上限约 0.34 s（3999²）/ 0.08 s（2048²），属可感知延迟但非致命。彻底消除需线程化重构成 `ImageProcessor` 缓存 + 参数快照 + OpenGL 上下文三处线程安全问题，风险高于收益，记为「已知、不修」（R-25）。

**100 轮混合稳定性**（4 图轮换导入/调参/每轮导出/每 10 轮保存重开/第 51 轮导入 4096²）：

| 检查点 | 工作集 | 句柄 |
|---|---|---|
| cycle 1 | 285.4 MiB | 464 |
| cycle 25 | 290.5 MiB | 465 |
| cycle 50 | 289.4 MiB | 467 |
| cycle 75 | 236.3 MiB | 477 |
| cycle 100 | 280.6 MiB | 479 |

**fails=0**，服务存活；内存无持续增长（在 236–291 MiB 区间波动），句柄增长 15 后趋稳。

## 36. 第 34 轮

- 新增 `layer_export_tests`（8 项，第 13 套）：单色层命名 + EDA 锚点三像素图案、彩色丝印 `_Color.png` 且无单色对应文件、双面六层、LED 参考层开关与像素位置、板框 DXF/PNG 产出、空目录拒绝。
- **变异自检 2/2**：屏蔽彩丝分支 / 去掉 EDA 锚点补丁，各自被对应断言捕获；还原后 `git diff` 为空。
- 合计 **13 套 80 项**全过。
## 37. 第 35 轮（文档重整，无代码改动）

- 在 `bc47b9d` 状态下重跑全部证据：13 套 80 项单测全过、MCP 动态 15 项 PASS、12/12 畸形工程恢复。
- 修正 `FINAL_ACCEPTANCE.md`（标题/摘要/小节顺序/验收表/未解事项/剩余事项）、`VERIFICATION_REPORT.md`（编号损坏 + 轮次乱序 + §8 过期）、`TEST_PLAN.md`（用例数过期 + 计划项状态）。

## 38. 第 36 轮

- 新增 `tests/tools/smoke_matrix.py`：功能冒烟矩阵 **16 项**，一次跑完双面 6 层 / 彩色丝印 RGBA / 区域创建+局部调参+导出 / 3D 截图 / 8192² 上限缩放 / 保存重开尺寸一致 / `.eprj3` 导出+独立结构校验+无事务残留。**16/16 PASS**。
- `app_state` 新增两个只读字段（`autoSegmentRunning`、`regionEdges[].autoCreated`）后复测：13 套 80 项单测全过、动态 15 项 PASS、`default_enig`/`light_auto` 导出哈希零差异。
- 冒烟脚本首版有 3 处 API 误用（`artMode` 缺 `backPath`、误用不存在的 `region_set`、截图工具名错）与 1 处等待条件错（未等异步分区），已修正——这些是脚本缺陷，非产品缺陷。

## 39. 第 37 轮

- `eprj3_geometry_tests` 7 → **9 项**：新增 F15 恢复状态机另两个分支的测试（已完成只收尾、PCB 未替换无需回滚）。合计 **13 套 82 项**全过。
- **变异自检 1/1**：禁用「已完成只收尾」分支后，`journalOnlyAfterBothCommittedIsCleanedUp` 失败并报「已把 PCB 回滚到上一版本」（即误回滚已完成工程）；还原后 `git diff` 为空。
- 独立复审代理运行约 40 分钟未返回，已中断，**本轮无外部复审结论**。
## 40. 第 38 轮

- `eprj3_geometry_tests` 9 → **11 项**：新增 `corruptedBackupIsNotRolledBack`、`journalWriteFailureAbortsExport`。
- **变异自检 2/2**：去掉 `.prev` 摘要校验 / 禁用日志失败中止，各自被对应用例捕获。
- 合计 **13 套 84 项**全过；冒烟 **16/16**；MCP 动态 15 项 PASS。
## 41. 第 39 轮

- `eprj3_geometry_tests` 11 → **12 项**：新增 `reexportHealsInterruptedStateFirst`，覆盖 `exportProject` 内部的自动恢复接线（此前只测恢复函数本身，未测接线）。
- **变异自检 1/1**：删除接线后该用例失败（回滚会把中断时写坏的中间内容当成上一版本）。
- 首版测试经变异实验证明是空壳（删掉接线仍全过），已废弃并按「中断现场 + 新导出在清单阶段失败」重写。
- 合计 **13 套 85 项**全过；冒烟 16/16；动态 15 项 PASS。
## 42. 第 40 轮

- `eprj3_geometry_tests` 12 → **15 项**：新增彩色丝印（OBJ+BLOB、无矢量丝印）、双面（底层镜像、6 层齐全）、LED（层 13 POLY 有无对照）三组分支测试。
- **变异自检 4/4**：两处 `mirror` 恒 false、忽略 `colorSilk`、LED 层号改错，均被对应用例捕获。
- 修正 3 处测试自身错误：不能断言固定层数（空白层不输出）、`layerId:13` 需限定记录类型、`simpleInput` 顶层丝印需给内容。
- 合计 **13 套 88 项**全过；冒烟 16/16；动态 15 项 PASS。
## 43. 第 41 轮

- MCP 工具数 12 → **14**（新增 `tutorial_control`、`lighting3d_set`）。实测：教程启动（stepCount 15）/跳步/缩放、3D 灯光重置与参数生效。
- `smoke_matrix.py` 16 → **22 项**（教程 4 + 3D 灯光 2），**22/22 PASS**。
- 修正 `mcp_dynamic_test.py` 的硬编码工具数断言（`==12` → 必需集合 + 下限），改后动态 **15 项 PASS**。
- 文档：`FINAL_ACCEPTANCE`/`TEST_PLAN` 当前状态计数 80 → **88**；`TEST_PLAN` 新增 §2.0 无单测覆盖源文件清单与原因。
- 合计单测 **13 套 88 项**全过；12/12 畸形工程恢复。
## 44. 第 43 轮

- 新增 `scripts/build-and-package.bat`：打包产物 `dist\` 在 `env -i` 干净 PATH 下启动成功，MCP `/health` → `{"ok":true}`。
- 新增 `scripts/build-tests.bat --run`：13 套 `failed 0`，合计 **90 项全过**。
- README「从源码构建」章节 + Qt 徽章更正（6.5.3 → 6.9.x）。
- `.gitignore`：`*build-*` → `/build-*/`（避免误伤 `scripts/build-*.bat`），补 `/dist/`。
## 45. 第 44 轮

- CORE-10 修复：`isMetal`/`colorSimilarityPercent` 按唯一色记忆化。`processImage` 四档 -68%/-86%/-85%/-93%（同向）；应用层仅 CPU 4099² **448→229ms（-49%）**。
- 等价性：4/4 导出场景哈希不变；多区域（不同 `pixelGold`）五层 SHA-256 与旧版一致；13 套 90 项全过；冒烟 22/22；动态 15 项 PASS。
## 46. 第 45 轮

- CORE-05 定案不修（死代码：`processEdgeSharpening`/`processEdgeOperation` 全仓库无调用者），在 `dp_simplify.h` 加防误用注释并指向仓库内已有的正确有序轮廓实现。
- CORE-10 回归复核：13 场景 × 强制 CPU/GPU，**13/13 逐字节相同**。
## 47. 第 46 轮

- CORE-14 修复：穷举复现 35 例异常 → 修复后 0 例；新增确定性反例测试（变异时失败）。
- 合计 13 套 **91 项**全过；`speck60`/`default_enig` 导出哈希不变。
## 48. 第 48 轮

- CORE-10 缓存回归面：**100 轮长稳 fails=0**（工作集 283.4→276.6 MiB 无增长；句柄 474→479）；小图 128²/256²/512² 分别 -4%/-52%/-66%（**无小图回归**）；1–63px 及空图安全；3999² 渲染+导出 2.3s、产出完整。
## 49. 第 50 轮

- `.eprj3` 校验器补外部基准（官方格式文档）：新增 **CRLF 检测**与**元素类记录 id 16-hex 校验**。
- 导出实测全部符合官方硬约束：36 行以 `|`+LF 结尾、**CRLF 0 处**、`||` 分隔唯一、类型均在官方索引内。
- 校验器自检 5 → **7/7**（新增 CRLF、空 id）；`r30-val` **六个变体全 PASS**。
- 两次自我更正：一刀切 id 规则误伤结构性记录；把 BLOB（64 位 SHA-256）纳入 16-hex 规则造成误报，均已按实测收窄。
## 50. 第 52 轮

- 新增跨模块不变式测试 `lutIndexConventionsAgreeAcrossModules`（`adaptive_halftone_tests` 8 → **9 项**）：把 `EdgeSmoother` tuple / `SpeckFilter::lutIndexForState` / `buildSmootherLut` 三处下标约定放在一起对照。
- 全仓库排查「状态→色表下标」消费方共 4 处（含 GPU 着色器 `v & 31`），除 SpeckFilter 需反序外其余一致；顺带核实 `palette[8]`（topCount≤3）与 EdgeSmoother 动态尺寸均无越界。
- 变异：改回恒等映射后**两个**用例同时失败。
- 合计 **13 套 92 项**全过；冒烟 22/22；动态 15 项 PASS；13 场景 CPU/GPU **13/13** 逐字节相同。
## 51. 第 54 轮

- 校验器新增**跨文件身份闭合**检查：清单 `profile.pcbs[docUuid]` / `profile.boards[META.board]` 必须与 `.epcb2` 自身一致；`.epcb2` 可能含多段 DOCHEAD（彩色丝印追加 `docType=BLOB` 段），须按 `docType` 取主文档。
- 自检 7 → **8/8**（新增「清单身份与 PCB 不符」用例；变异体确认被抓）。
- 冒烟 **22 → 23 项**：新增 `7d 官方 Schema 校验`（调用 `official_validate_source.js`，无 node 时明确记为跳过而非通过）。
- 复核结果：6 个导出变体的清单↔PCB 身份**全部闭合**。
## 52. 第 57 轮

- 新增 `tests/tools/eprj3_matrix.py`：9 种导出配置逐档导出 + 两套校验器（自写含身份闭合、官方 Schema），每档前**显式复位基线**。实测 `MATRIX: 9/9 passed`。
- **更正第 56 轮记录数**：`color_silk` 由 41 改 **40**（多出的 `PAD` 来自前一档 `rounded_hole` 的孔设置泄漏）；其余不变。
- 脚本自查并修正两处自身错误：素材路径写死、`project_open` 返回值未检查。
## 53. 第 59 轮

- 动态回归移入仓库 `tests/tools/mcp_dynamic_test.py`（`--port`/`--out` 可传参），此前只在临时目录、不可复现。
- 修正其中一条**恒真断言**（`... or True`）：原写法永远通过、等于空壳，却计入「15 项 PASS」。改为校验 `sourceSize` 宽高为正 + `render.active ∈ {cpu,gpu}` + `fullResolutionCurrent` 为布尔。
- 对照发现：上一轮动态输出中 `layers_export` 产物为 **8 个文件**（彩丝+双面状态残留），干净进程为 **5 个** —— 那次跑在被污染的后台进程上。
- 仓库版实测 **15 PASS / 0 FAIL**。
## 54. 第 60 轮

- `mcp_dynamic_test.py` 的 **`--port` 此前只对 HTTP 部分生效**：两处原始 socket 检查（客户端断开竞态、通知 202 语义）仍硬编码 `18765`。已改为走 `_ARGS.port`。
- **对照验证**：同一服务监听 18777 时，仍是硬编码的旧版直接 `URLError 10061 连接被拒`；新版 `--port 18777` **15 PASS / 0 FAIL**。
- README 补非默认端口用法并注明该缺陷已修。
## 55. 第 60 轮（续）

- 长稳脚本入仓 `tests/tools/stability_run.py`（`--port`/`--rounds`/`--out`），素材自动在 `build-*/` 下查找、缺失即报错。
- 小规模冒烟：`--rounds 12` → `fails=0`（中途 4096² 那轮工作集 1088.8 MiB，符合预期）。
### 第 60 轮：100 轮长稳（仓库版脚本复现）

用入仓后的 `tests/tools/stability_run.py --rounds 100` 重跑：

```
cycle 1:   workingSetMiB=278.5 handles=469
cycle 26:  workingSetMiB=284.0 handles=469
cycle 51:  workingSetMiB=1087.2 handles=475   ← 中途插入 4096² 大图
cycle 76:  workingSetMiB=273.5 handles=475
cycle 100: workingSetMiB=274.0 handles=475
FINAL rounds=100 fails=0 workingSetMiB=274.0 handles=475 alive=True
```

结论：**fails=0**；工作集 278.5 → 274.0 MiB（**无增长趋势**，第 51 轮峰值来自大图，之后回落）；句柄 469 → 475（趋稳）。与历史记录（283→277 MiB、句柄 474→479）一致。
## 56. 第 61 轮

- 新增 `tests/tools/run_all.py` 一键入口：单测 → 冒烟 → 动态 → 导出矩阵 → 长稳，`TOTAL: 5/5 套通过`。
- **每套独立应用实例**（冒烟结束会留下激活的教程，导致后续 `led5` 报「控件被隐藏」）。
- **修正陈旧二进制误判**：`build-tests/` 存在两套并行构建树，首版按「目录名==exe 名」挑到了旧 exe，报 90 项（真实 92）。改为按 mtime 去重后为 **13 套 92 项**。
- 修掉 `smoke_matrix.py` 与 `eprj3_matrix.py` 里写死的构建根目录。
## 57. 第 67 轮

- `doc_audit.py` 增 `--actual`：复用调用方实测值，不再重跑单测（实测 0s）。
- `run_all.py` 内嵌文档体检为第 6 项；实测 `TOTAL: 6/6 套通过`（unit 13 套 92 项 / doc 0 问题 / smoke 24 / dynamic 15 / matrix 9/9 / stability 5 轮 fails=0）。
- 变异：`--actual 13:88` → exit=1、报 2 处；`13:92` → exit=0。
## 58. 第 68 轮

- 新增 `eprj3_geometry_tests::crashDuringRollbackRestoresFromBackup`（15 → **16 项**）：模拟「上次恢复在删除新 PCB 与放回 `.prev` 之间被打断」的现场，断言 PCB 从可信备份恢复。
- 该用例**修复前失败**（`recovered` false，PCB 仍缺失），修复后通过。
- 全量 13 套 **93 项**全过；`run_all` **6/6**。
## 59. 第 69 轮

- `eprj3_geometry_tests` 16 → **18 项**：新增 `failedRollbackKeepsBackupAndJournal` 与 `exportRefusesToStartWhenRecoveryFailed`。
- 两用例均先复现失败（`.prev` / 日志被删），修复后 18/18 通过。
- 全量 13 套 **95 项**全过；`run_all` **6/6**。
## 60. 第 70 轮

- 新增 `corruptJournalKeepsBackupAndJournal`（`eprj3_geometry` 18 → **19 项**）：日志被截断为非 JSON 时恢复器保留 `.prev` 与日志并返回 false；修复前 `.prev` 被删。
- 全量 13 套 **96 项**全过；`run_all` 6/6（doc 项数同步后 0 问题）。
## 61. 第 71 轮

- 新增 `manifestFailureKeepsBackupWhenRestoreFails`（`eprj3_geometry` 19 → **20 项**）：清单提交失败 + 旧 PCB 恢复失败时，必须保留 `.prev` 与日志；故障解除后 `recoverInterruptedExport` 可把 PCB 回滚到旧版本。
- 修复前 `.prev` 被删（FAIL），修复后 20/20；另做变异自检（回退清理条件 → FAIL → 恢复 → PASS）。
- 全量 13 套 **97 项**全过；`run_all` 6/6。
## 62. 第 72 轮

- 第 68–71 轮恢复链改动后复验：13 场景导出哈希 **13/13** 与快照一致；100 轮长稳 **fails=0**（工作集 281.1→274.0 MiB、句柄 470→477）。
