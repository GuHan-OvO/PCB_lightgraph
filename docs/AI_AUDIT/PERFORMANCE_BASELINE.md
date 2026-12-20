# PERFORMANCE_BASELINE — 性能基准（优化前后实测）

> **状态提示（第 79 轮补）**：本报告是审计时点的记录，文中状态/数字只代表**当时**（后续已有多轮修复与优化）。
> 现行状态与最终处置以 `BUG_AUDIT.md` 台账、`FINAL_ACCEPTANCE.md` 与 `README.md` 索引为准。


## 1. 测试环境

- 机器：Windows 11，本机 DESKTOP-U4VTG4R；CPU 逻辑线程 20（`renderThreads` 返回 20）；GPU AMD Radeon RX 9070 XT（`app_state.render.device`）。
- 编译器：MSVC 14.52.37025；Qt 6.9.3 msvc2022_64；qmake `CONFIG+=release`。
- 对比对象：
  - **baseline**：git worktree `D:\Github\PCB_lightgraph-baseline`，提交 `5dc6567`（未修改的 v1.8.0），同一编译器/Qt 构建。
  - **patched**：`D:\Github\PCB_lightgraph`，分支 `audit/v1.8.0-quality`，本次修复后构建。
- 素材：程序生成的 512×512、1024×1024、2048×2048、3968×3968 RGB PNG（白/金/饱和蓝/深绿竖向色带），放在 `D:\Github\PCB_lightgraph\build-v180\bench-assets`。所有档位在 Auto 后端下实测 `render.active=gpu`、`error=""`。
- **4096×4096 未纳入**：16,777,216 像素超过程序 1600 万导入上限，`project_open` 会弹出模态“已自动缩放”提示，MCP 调用阻塞（DYN-1）。改用 3968×3968（15,745,024 像素）作为接近 4K 的代理档。8192×8192 未测试（超过程序上限且内存风险）。
- 测量方法：每个“构建×尺寸”独立启动新进程；先导入 512×512 预热一次（不计入），再 `project_open` 目标图；每档重复 3 次取中位数。`renderMs`/`render.backend` 读自 `app_state`；墙钟时间用 Python `perf_counter` 包住一次 MCP `tools/call`；内存用 PowerShell `Get-Process` 的 WorkingSet64/PeakWorkingSet64/PrivateMemorySize64。
- 测试脚本与原始 JSON：`D:\Scratch\dsh\20261219-125500-PCB_lightgraph-audit\bench.py`、`bench-results\`。

## 2. 实测结果（中位数，3 次）

时间单位 ms；内存单位 MiB。

| 尺寸 | 构建 | 导入+首渲墙钟 openMs | renderMs | 调参墙钟 paramActMs | 调参后 renderMs | 导出墙钟 exportMs | 保存墙钟 saveMs | 加载墙钟 loadMs | 峰值工作集 | 采样时私有内存 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 512² | baseline | 27.1 | 13 | 36.7 | 13 | 23.2 | 710.0 | **失败** | 227.3 | 471.6 |
| 512² | patched | 27.3 | 13 | 35.9 | 14 | 22.2 | 686.6 | 382.0 | 225.6 | 470.6 |
| 1024² | baseline | 51.8 | 33 | 59.2 | 30 | 68.9 | 734.7 | **失败** | 325.9 | 513.3 |
| 1024² | patched | 49.8 | 32 | 62.5 | 29 | 70.2 | 764.4 | 422.7 | 324.8 | 511.4 |
| 2048² | baseline | 116.5 | 94 | 53.1 | 22 | 242.5 | 749.3 | **失败** | 552.7 | 747.6 |
| 2048² | patched | 98.9 | 78 | 55.4 | 23 | 205.3 | 521.7 | 435.8 | 553.1 | 749.0 |
| 3968² | baseline | 398.3 | 334 | 46.4 | 24 | 977.8 | 1062.7 | **失败** | 1403.3 | 1415.9 |
| 3968² | patched | 422.5 | 359 | 86.9 | 27 | 993.9 | 1069.4 | 1165.3 | 1480.5 | 1474.0 |

各次 `renderMs` 原始值（baseline → patched）：
- 512：13/12/13 → 14/14/12
- 1024：30/33/33 → 33/32/29
- 2048：94/77/106 → 78/66/87
- 3968：466/317/334 → 359/328/367

## 3. 解读（必须带方差看）

1. **没有可宣称的显著加速**。512/1024 基本持平；2048 的 renderMs 中位数 94→78ms（-17%）、openMs 116.5→98.9ms、exportMs 242.5→205.3ms，但 patched 三次全部低于 baseline 只能说明本轮样本方向一致，样本量 3、同机后台波动未知，不能当作统计显著。3968 的 renderMs 中位数 334→359ms（+7.5%），而两组极差分别 149ms 与 39ms，差异被噪声覆盖，不能判定为性能回退，也不能宣称提升。`paramActMs`/`saveMs` 同样波动明显（如 3968 paramActMs 46→87ms，可能受 PowerShell/系统调度影响）。
2. **内存**：512/1024/2048 峰值工作集基本一致；3968 patched 1403→1481 MiB（+5.5%），单次分配与进程基线噪声无法区分，未见数量级变化。峰值工作集都随像素数近似线性增长（约 1.4 GiB @15.7MP）。
3. **加载**：baseline 在 4 档全部 `loadOk=false`。`projectArchiveError` 实测为 `Expand-Archive : 找不到“ExtractToDirectory”方法的重载 … MethodCountCouldNotFindBest`（Windows PowerShell 5.1 环境问题）。patched 改用 .NET `ZipFile.OpenRead` + `ExtractToDirectory` 后 4 档全部成功，耗时 382–1165ms。因此加载耗时只有 patched 数据，baseline 记为“失败/不可比”。
4. **输出一致性**：4 档默认 ENIG 配置下，baseline 与 patched 导出的 5 个文件（Top_Copper/Top_Mask/Top_Silk/Bottom_Mask/LED_Placement_Reference）逐文件 SHA-256 前 16 位完全相同。说明本次修复没有改变该默认路径的制造输出。
5. **调参后 renderMs 为何小于首次渲染**：`ui_act` 将 goldThreshold 45→70，控件动画时长为 0，`app_state.renderMs` 记录的是该次请求最后一次渲染耗时；小图/中图可能命中部分缓存或走不同阶段，本次未细分。该列只能作为同构建前后对比，不等价于完整参数响应延迟。

## 4. 未测项目（明确标记）

- 8192×8192：未测试（超过程序导入上限与合理内存）。
- CPU-only 与强制 GPU 两档的对比：本次只测 Auto（实测均走 GPU）。
- LED 模拟/叠加耗时、工程保存期间的磁盘峰值、线程利用率、GPU 显存峰值：未单独测量。
- 连续拖动/快速参数变化的交互延迟：未做自动化压测；源码审计确认整帧在 GUI 线程同步执行（R5）。
- 长稳/内存泄漏：未做长时间循环测试。

## 5. 第 2 轮补充

- 第 2 轮未做新的 3 次中位数基准（修改集中在正确性/稳定性与显存回收，未宣称吞吐提升）。对 patched 重新跑了四档首轮冒烟：renderMs 512=12、1024=22、2048=77、3968=431 ms，5 个图层 PNG 与 baseline 哈希仍一致。
- R8 的 `releaseCaches()` 在“大图 GPU → <20 万像素小图”路径实测可再次 GPU 渲染成功；显存占用峰值未单独测量。
