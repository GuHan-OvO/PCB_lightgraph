# TEST_PLAN — 测试策略与后续执行清单

## 1. 已落地

- **单元测试 13 套 99 项**（`tests/*.pro`；`scripts/build-tests.bat [--run]` 一次全建并在离屏跑）：
  `progressive_rendering` 12、`led_layout` 5、`edge_smoothing` 6、`board_hole` 4、`thin_wire` 6、`hsv_parity` 5、`led_composite_mask` 6、`adaptive_halftone` 10、`dxf_parse` 7、`eprj3_geometry` 20、`thicken_mask` 5、`board_import_dxf` 5、`layer_export` 8。
- **双轨 `.eprj3` 校验**：
  - 自写 `tests/tools/validate_eprj3.py`（内部自洽：封装、JSON、ticket、图层、板框、BLOB 引用与 SHA-256、行尾 `|`+LF、元素类 id 16-hex、**清单↔PCB 身份闭合**）+ `selftest_validate_eprj3.py`（变异自检 **8/8**）；
  - **官方 Schema** `tests/tools/official_validate_source.js`（取自官方 `easyeda/easyeda-format-skill`，零 npm 依赖）。
- **动态端到端** `tests/tools/mcp_dynamic_test.py`（**已入仓**，`--port`/`--out`）：15 项（握手/工具/导入/导出/保存重开/恶意输入/断连/状态短语）。
- **畸形工程**：12 类（缺字段/非法字段/损坏 ZIP/ZIP 炸弹/超像素/双面缺背面等）全部安全拒绝并恢复。
- **导出矩阵** `tests/tools/eprj3_matrix.py`：**9 种配置**（plain/白阻焊/圆角孔/喷锡/OSP/彩丝/LED/双面/双面+彩丝）逐档导出并过两套校验器，**每档前复位基线**。
- **长稳** `tests/tools/stability_run.py`（**已入仓**，`--port`/`--rounds`）：反复开图→调参→导出，采样工作集与句柄。
- **一键全跑** `tests/tools/run_all.py`：单测 → 冒烟 → 动态 → 导出矩阵 → 长稳，**每套独立应用实例**。
- **等价性/一致性脚本**（scratch）：`iso_one.py`（13 场景导出哈希）、`parity_one.py`（强制 CPU vs GPU 逐文件比对）。
- **探针程序**（scratch）：`eprj3bench`（三代对照）、`ledprobe`（新旧 LED 合成+峰值内存）、`esprobe`（EdgeSmoother 峰值内存）、`thkold`（旧 thickenMask）。
- **基准**：`bench.py` + `gen_assets.py`，4 档 × 2 构建 × 3 次，原始 JSON 存 `D:\Scratch\dsh\20261219-125500-PCB_lightgraph-audit\bench-results\`。

## 2. 测试素材计划（未全部建立）

### 2.0 已改动但**无单测覆盖**的源文件（如实列出）

用 `comm` 比对「本次改动过的 .cpp」与「13 套测试的 SOURCES」得到以下差额，逐条说明原因：

| 文件 | 为何无单测 | 替代证据 |
|---|---|---|
| `mainwindow.cpp` / `mainwindowregions.cpp` / `mainwindowautomation.cpp` | Qt Widgets 主窗口，构造即依赖整套 UI 与事件循环；单测成本远高于收益 | `smoke_matrix.py` 16 项、`mcp_dynamic_test.py` 15 项、`malformed.py` 12 类畸形工程、13 场景导出哈希 |
| `mcpserver.cpp` | HTTP/JSON-RPC 服务端，需真实 socket 与消息循环 | 同上动态套件（含 60 次协议错误后句柄 delta=0、40 并发/9MiB/半开存活） |
| `automationui.cpp` | 自动化控件索引与排队逻辑，依赖真实控件树 | `app_state.automation` 断言 + `PCBLG_TEST_NESTED_CALL=1` 重入探针 |
| `pcb3dpreviewwidget.cpp` | OpenGL 上下文，离屏测试需额外 GL 环境 | 冒烟第 4 项（3D 截图产出）+ `PCBLG_TEST_FORCE_GPU_FAIL=1` 回落验证 |
| `tutorialguide.cpp` | 教程引导状态机，纯 UI 流程 | 未单独验证（仅随启动/关闭流程间接覆盖） |
| `jlcedacli.cpp` | 全部公开 API 均需外部嘉立创 EDA 进程；本机**未安装该软件**，无法构造有效输入 | 无（明确标记未验证） |

`eprj3exporter.cpp` 曾被正则截断误判为未覆盖，实际由 `eprj3_geometry_tests`（15 项）覆盖。

| 类别 | 现状 | 计划 |
|---|---|---|
| 合成色带/几何图 | 已生成 512/1024/2048/3968 | 保留在 `build-v180\bench-assets`（构建产物，不提交） |
| 透明 PNG、渐变、低对比、噪声、细线、高细节、黑白、不同长宽比 | 未建立 | 程序合成优先；真实插画需用户提供有权使用的素材 |
| 区域/网点/彩色丝印/双面/板框 | 无 golden | 每类建立输入 + 期望层哈希或像素容差 |

## 3. 后续测试清单（标注第 34 轮状态）

> 标注说明：**[已完成]** 有单测或动态证据；**[部分]** 有动态证据无单测；**[未做]** 本机无法或未安排。

1. **算法单元**：**[已完成]** `isMetal` 的 ENIG/HASL/OSP 色相环绕（`hsv_parity` 5 项）；CPU vs GPU 逐像素差异（`parity_one.py` 13/13 场景逐字节相同）；`EdgeSmoother` 多形状（`edge_smoothing` + `thin_wire` 共 11 项）；`applyHalftone` 区域隔离/底材桶（`adaptive_halftone` 6 项）；`SpeckFilter` 仅动态覆盖 **[部分]**。
2. **工程兼容矩阵**：**[已完成]** 12 类畸形工程（缺字段/非法字段/损坏 ZIP/ZIP 炸弹/超像素/双面缺背面等）全部安全拒绝并恢复。
3. **集成**：**[已完成]** 导入→调参→区域→LED→网点→保存→加载→导出，13 场景导出哈希 + 动态 15 项。
4. **稳定性**：**[已完成]** 100 轮混合循环 fails=0（工作集无持续增长、句柄趋稳）。
5. **平台**：**[部分]** DPI 1.25/1.5/2.0 与 UI 缩放 75/100/150 已验证导出哈希不变；分辨率矩阵部分覆盖 **[部分]**；**多显示器跨屏 [未做]**（无硬件）；3D 上下文重建 **[未做]**。
6. **制造**：**[已完成]** HASL/OSP 导出命名与像素（13 场景含 hasl/osp）、双面六层、DXF/透明 PNG 板框、异形板框+孔位（`board_hole` 4 项）、彩色丝印（`layer_export`）；**`.eprj3` 在 JLCEDA 打开 [未做]**（无该软件）；**实板打样 [未做]**。
7. **性能**：**[已完成]** CPU-only / GPU / Auto 三档（`parity_one.py`、`bench.py`）；8192²（自动缩放为 3999²，峰值 1104 MiB）；LED 叠加（`ledprobe`）；自适应网点多区域（区域 ×4 耗时 ×1.03）。**渲染线程化前后对比 [未做]**（R5 已定案不做）。

## 4. 测试运行约定

- 运行 GUI 自动化前设 `PCBLG_SKIP_WELCOME=1`、`PCBLG_SKIP_TUTORIAL=1`；MCP 端口可用 `PCBLG_MCP_PORT` 指定。
- QtTest 用旧式 `-o out.txt -txt`（MSYS 下 `-o -,txt` 路径解析异常）；GUI 测试设 `QT_QPA_PLATFORM=offscreen`。
- 构建产物/临时脚本只放 `build-*`（已忽略）或 `D:\Scratch\dsh\<时间戳>-任务名\`，不进提交。
