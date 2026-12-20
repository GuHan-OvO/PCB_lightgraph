# CHANGELOG — 本次审计改动记录（audit/v1.8.0-quality）

> 起点：`5dc6567`（v1.8.0）。以下均为本次修改，已提交到本地分支 `audit/v1.8.0-quality`，未推送到远端。默认 ENIG 导出经 512–3968 四档 SHA-256 对比与基线一致。

## 稳定性 / 安全

- `mcpserver.h/.cpp`：新增 `m_activeSockets`、`m_closeWhenIdle`、`finishRequest()`；处理中/排队请求遇到断开或 `stop()` 时延迟销毁 socket；`stop()` 后排队请求丢弃；连接数上限 32；`sendResponse` 补全 202/411/431 reason phrase。
- `mainwindow.cpp` 工程保存/加载：删除 `psSingleQuoted` 拼接，路径经 `QProcessEnvironment`（PCBLG_STAGE/PCBLG_ZIP/PCBLG_EXTRACT）传入 PowerShell；保存用常量命令 + `Join-Path`；加载改为 .NET `ZipArchive.OpenRead` 预检（条目≤64、总解压≤512 MiB、单条>8 MiB 时压缩比≤200、拒绝 `/` `\` `:` `..` 路径）后 `ExtractToDirectory`；args.json 读取前限 16 MiB；超时 60s→120s。
- `mainwindow.cpp` 工程加载：`artMode=double_sided` 必须有可解码背面图，否则拒绝导入并提示；背面图解码纳入 1600 万像素上限（含区域工程超限拒绝）。
- `mainwindowregions.cpp`：`validateProjectArgs` 拒绝 `edgePrefilterSigma<=0`。
- `gaussian_blur.cpp`：sigma 非有限或 <0.05 回退 1.0，避免 NaN 核。
- `eprj3exporter.cpp`：宽高必须有限且 0.1–1000 mm。
- `jlcedacli.cpp`：watcher 线程 `wait(5000)` 改 `wait()`，避免超时删除运行中 QThread。
- `mainwindow.cpp::resetAllSettings`：同步复位抗锯齿、MCP 默认状态、渲染后端、m_savedNormalFinishIndex。

## 正确性 / 算法

- `edgesmoother.cpp::smoothMask`：`thin` 判定改为 `thick = 存在 pbg>1.5`，仅 `!thick && members>=40` 的细组件补回；修复所有实心块永不被圆角的 P1。
- `edgesharpener.cpp::buildLaplacianMask`：阈值钳制 0..4096 并排序后再比较。
- `imageprocessor.cpp::isMetal`：HASL 银色仅 `saturation<40 && value>goldThresh`；ENIG/OSP 改环形色相距离并排除 hue<0。
- `gpurenderbackend.cpp`：GLSL 同步 HASL/色相环绕（新增 GLSL `hueDistance`）；`maxId>65535` 放弃 GPU 回落 CPU；局部 BareMin/BareMax 上传前排序；成功返回前清空 `d->error`。
- `ledlayoutengine.cpp`：自定义多边形板框点内判定+边缘 margin；遮罩重采样到源图尺寸并统一 RGB32；灯条沿轴逐段安全检查+整段复核+零长丢弃；并列权重比较加 id。
- `mainwindow.cpp`：`setPreviewSide` 切面时 `invalidate()`；`renderAtSize` 入口丢弃过期 generation；`renderInactiveSideIfNeeded` 要求另一面 `fullResolutionGeneration==currentGeneration()` 且 rawCopper 尺寸==origin 尺寸；移除 `open3DLightingSettingsDialog` 对教程卡片缩放的静默重置。
- `mainwindowautomation.cpp::project_open`：先校验 backPath；加载失败恢复原 silk/art 模式。
- `pcb3dpreviewwidget.cpp::cleanupGL`：置 front/back `dirty=true`，上下文重建后重新上传贴图。
- `docs/MCP接口说明.md`：工具 11→12、补 `eprj3_export` 与 preview_zoom anchorX/anchorY、补视图枚举、§9 改为仓库真实测试。

## 测试

- 新增 `tests/tst_led_layout.cpp` + `tests/led_layout_tests.pro`。
- 新增 `tests/tst_edge_smoothing.cpp` + `tests/edge_smoothing_tests.pro`。
- 既有 `tests/tst_progressive_rendering.cpp` 未改，12 passed。

## 文档

- 新增 `docs/AI_AUDIT/` 全套报告（本目录）。
- 本机工作流进度：`C:\Users\GuHaaan\.dsh\docs\PCB_lightgraph-进度与历史.md` T1；仓库根 `项目当前状态.md`。

## 未包含/未改动

- 未改 `.pro` 主工程结构、版本号（仍 1.8.0）、工程文件格式语义。
- 已提交到本地分支（commit 见 `git log`），未推送 fork/upstream；等待审阅。
- 未修复项见 `BUG_AUDIT.md` 状态为“未修复”的条目。

## 第 2 轮（2026-12-19，提交见 git log）

- `boardshape.cpp`：`resolvePixelGeometry` 对自定义多边形增加 `holeCircleInsideCustomOutline` 校验，越界孔统一禁用；新增 `tests/tst_board_hole.cpp` + `board_hole_tests.pro`。
- `mainwindow.h/.cpp`、`mainwindowautomation.cpp`：`m_automationSuppressDialogs` + `automationCall` RAII 抑制自动化期间非致命模态框；`loadImageFromPath` 超像素缩放提示等改状态栏/跳过。修复 DYN-1。
- `mainwindow.cpp`、`mainwindowregions.cpp`：保存/加载 `normalSurfaceFinishIndex` 并加入校验；修复彩色丝印工程重载丢普通表面工艺（F13）。
- `gpurenderbackend.h/.cpp`：每次缓冲上传/绑定/program bind 后立即检查 GL 错误；新增 `releaseCaches()`；`mainwindow.cpp` 在切“仅 CPU”后端和载入 <20 万像素小图时调用。修复 R4、部分 R8。
- `boardimportdialog.cpp`：DXF 宽高等比放入 [5,500]（F08）；`readImageWithPixelLimit` 解码前按 maxImportPixels 缩放（F09）；`computeOutputPixelSize` 去 64px 下限（F12）。
- `tutorialguide.cpp`、`mainwindow.cpp`：`refreshTexts()` 重算卡片字号；界面缩放 lambda 改 `[this,s]` 并调用刷新（AUD-12）。
- `eprj3exporter.cpp`：先写并提交 PCB（校验 write 字节数），最后提交清单（F15 主要方向）。
- `mainwindowregions.cpp`、`mainwindow.cpp`：区域/普通滑块 press/release 统一收口，消除全局区域滑块双重通知（R7）。
- `mainwindowautomation.cpp`：3D 灯光设置对话框可见时拒绝 `lighting3d_set`（AUD-11）。
- 文档：更新 `BUG_AUDIT.md`、`FINAL_ACCEPTANCE.md`、`TEST_REPORT.md`、`UI_UX_AUDIT.md`、`PCB_MANUFACTURING_AUDIT.md`、`RISK_REGISTER.md` 及本文件。

## 第 3 轮（2026-12-19，提交 `38672fb`）：独立验证发现的回归修复

3 个只读审查代理逐 hunk 审查 diff 后发现真实回归，全部修复：

- `mcpserver.cpp`：6 处协议早期错误路径（body 过大、header 过大 ×2、单行过长、Content-Length 非法/缺失）原本 `m_processing=true` 后直接 `disconnectFromHost()`，socket 永不 `deleteLater` → 连接泄漏并绕过 32 上限。全部改为 `finishRequest(socket)`。
- `mainwindow.cpp`：双面工程缺背面图/背面图超限/解码失败的 4 处 `QMessageBox::warning` 未受自动化抑制，MCP 调用会弹模态阻塞服务（实测修复前 60s 超时）。全部加 `m_automationSuppressDialogs` 守卫。`args.json` 大小上限改用 `QFileInfo::size()`（未 open 的 `QFile::size()` 不可靠，原上限可能是死代码）。
- `mainwindowautomation.cpp`：`project_open` 双面路径预检两图 `QImageReader::canRead()`，失败时同时回滚 `m_artMode` 与 `m_silkMode`（原只回滚丝印，会留“双面模式 + 背面为空”）。补 `#include <QImageReader>`。
- `pcb3dpreviewwidget.cpp`：两处 3D 打孔判断改用 `resolvePixelGeometry` 的结论，避免“2D/导出无孔、3D 仍打孔并桥接”的不一致；补 `<QImageReader>` 相关前置声明检查。
- `tutorialguide.cpp`：`refreshTexts()` 的 `applyScaleFonts()` 移到 `m_active` 判断之前（用户通常在教程未开启时切换缩放），并对 `m_card` 判空。
- `boardimportdialog.cpp`：DXF 尺寸 spin 上限 500 → 2000mm，使 `fitDxfDimensionsPreservingAspect` 的“短边抬到 5mm 后长边等比放大”不被 `setRange` 再次钳制。
- 新增 `docs/AI_AUDIT/VERIFICATION_REPORT.md`：完整验证方法与结论。

## 第 4 轮（2026-12-19，提交 `7993574` / `22604e7` / `04b8ba8`）

- `edgesmoother.cpp`：细线判据由布尔 `pbg>1.5` 改为「组件最大倒角距离 ≤ 平滑半径」。原判据会让 3px 走线被半径 4 的平滑**完全抹掉**（实测 264→0 像素）、5px 丢 45%。
- `gpurenderbackend.cpp`：GLSL 色相由 `int(round(hue))` 改为 `int(round(hue*100.0))/100`，对齐 `QColor::hue()`。实测一致率 53.97% → **100.0000%**，ENIG 金属判定翻转 47436 → **0**。
- `imageprocessor.cpp`：`hueDistance` 增加「任一侧无色相返回 360」守卫，修复 OSP 自定义色为灰/黑时 `abs(-1-15)<25` 误判为金属。
- `imageprocessor.h/.cpp`：抽出 `buildCompositeLut(QRgb out[32], ...)`（`buildBaseLayers` 改调它，行为不变），新增 `buildSmootherLut(QRgb out[16], ...)` 做 32→16 位投影。
- `edgesmoother.h/.cpp`：`apply` / `applyMasked` 新增可选 `const QRgb* lut16`；合成重着色对「平滑造出的新材质组合」改用权威表取色（原实现静默保留旧色，导致预览与导出不一致）。
- `mainwindow.cpp`：调用点生成 `smootherLut` 并传入（两处：整体平滑与区域裁剪平滑）。
- `ledlayoutengine.cpp`：`renderCompositeWithLEDs` 增加遮罩格式转换与尺寸归一化，不再直接按 `QRgb` 步长读调用方原始遮罩。
- 新增测试：`tests/tst_thin_wire.cpp`+`thin_wire_tests.pro`、`tests/tst_hsv_parity.cpp`+`hsv_parity_tests.pro`、`tests/tst_led_composite_mask.cpp`+`led_composite_mask_tests.pro`；`tst_edge_smoothing.cpp` 新增 `newTupleUsesLutColor`。
- **文档更正**：`ALGORITHM_AUDIT.md` §3.1 记录 AUD-04 前提被实测推翻（缩放后边缘密度上升 2.1~2.7×），原「阈值乘缩放因子」方案会让预览更差（F1 0.527→0.000），标记为「前提错误，不修」；`BUG_AUDIT.md`/`RISK_REGISTER.md` 同步，新增 R-16/R-17。

## 第 5 轮（2026-12-19，提交 `9a43f18` / `ad03ea6`）

- `imageprocessor.cpp::applyHalftoneImpl`（**AUD-06 性能**）：原对每个自适应网点区域都完整扫两遍全图（O(区域数×W×H)）。改为一次全图扫描，按（区域, 底材, 是否低于灰度下限）把像素下标分桶；桶内保持行主序，累加顺序与旧实现相同，输出逐像素一致。主循环改为只遍历本区域本底材的桶。
- `boardshape.cpp::parseDxfOutline`（**F14**）：松散线段拼接由「每次扩展线性扫全部未用线段」改为端点网格哈希索引（3×3 邻格，均摊 O(1)）；新增文件 64 MB、实体组 200 万上限；补 `#include <QFileInfo>`。
- `eprj3exporter.cpp::exportProject`（**F06**）：校验 `widthMm:heightMm` 与源图宽高比（容差 1%），非等比直接返回错误，避免圆角/孔与拉伸图层错位的制造文件。
- `automationui.h/.cpp`、`mainwindowautomation.cpp`（**AUD-13**）：`queue()` 返回值新增 `applied:"pending"`；异步执行时被权限/可见性/销毁拦截的操作记录到 `m_lastRejected`，经 `app_state.automation.lastRejected` 暴露。
- 新增测试：`tests/tst_adaptive_halftone.cpp`+`adaptive_halftone_tests.pro`（金标哈希取自重构前 `imageprocessor.cpp` 实测值 `ec31602c…`；区域隔离断言）、`tests/tst_dxf_parse.cpp`+`dxf_parse_tests.pro`（LWPOLYLINE、4000 条乱序 LINE 9ms 拼环、超大文件拒绝）。测试套件 7 → **9 套 51 项**。
- 验证：9 套 51 项全部通过；MCP 动态 15 项 PASS；12 类畸形工程全部安全拒绝并恢复；真实插画 11 场景 patched 输出与第 4 轮快照**全部一致**；AUD-06 64/256 区域输出哈希与优化前一致。

## 第 6 轮（2026-12-19，提交 `245c65f`）

- `automationui.h/.cpp`：新增 `widgetForId(const QString&)`（按自动化 ID 取 QWidget，支持 `foo_1` 这类自动生成 ID）。
- `mainwindowautomation.cpp`：`ui_act` 不再在权限校验前按 objectName 展开分组。改为先直接 `act()`；仅当失败原因为 `Control is hidden` 且动作名合法（click/set/select/expand/collapse/open/close）时，用 `widgetForId` 找到控件并展开其所在分组后重试一次。动态实测：非法动作不展开；折叠控件合法操作自动展开并成功。
- `boardshape.cpp`（F14 加固）：端点索引 key 改用无符号低 32 位构造，消除负坐标有符号左移 UB；等距候选按最小线段下标 tie-break，与旧线性扫描语义一致。
- 回归：9 套 51 项全部通过；MCP 动态 15 项 PASS。

## 第 6 轮补充（2026-12-19，提交 `87dcd16`；独立审查 verifier-round5 发现）

- **F06-1 修复**：导出对话框宽高改为 2 位小数、范围 0.1–500mm，默认高按 2 位小数取整；导出器宽高比容差改为 `max(1% × height, 0.02mm)`，吸收舍入误差。动态实测 480×160 源图 `10×3.33`、`5×1.67`、`100×33.33` 均通过；`100×100` 仍被拒；2100×100 源图 `100×4.76` 通过、`100×4.9` 被拒、默认导出成功。
- **AUD06-1 修复**：`applyHalftoneImpl` 在 `!hasOwners`（直接 API 只传 meshes 不传 owners）时把像素推入所有 job 的桶，复刻旧语义；新增 `meshWithoutOwnersStillApplies` 测试。
- **F14 加固**：`cellOf` 对 `floor(v/cell)` 先钳制到 ±2^30 再转 int，消除极大坐标溢出 UB；等距候选按最小线段下标 tie-break（`245c65f` 已含）；`keyOf` 改无符号构造。
- **复杂度表述更正**：AUD-06 消除的是每区域全图扫描的 O(K×N) 部分；每个 job 的栅格扩散/摆放仍按其自身 grid 为 O(K×grid)，未改变。实测收益（64 区域 -33%、256 区域 -66%）仍成立。
- 回归：9 套 **52 项**全部通过（adaptive_halftone 5 项）；MCP 动态 15 项 PASS。

## 第 7 轮（2026-12-19，提交 `37a893d`）

- `eprj3exporter.cpp`（**F15 补全**）：提交 PCB 前读取旧 PCB 字节；清单打开/写入/提交任一失败时恢复旧 PCB（原无工程则删除新 PCB），错误信息注明恢复结果。动态实测通过（PCB 字节与旧内容完全一致）。
- `automationui.h/.cpp`（**AUD-13 扩展**）：新增 `recordRejected` helper；`queue`、`animateSlider`、菜单 `open` 的返回值统一带 `applied:"pending"`；菜单 `open` 的排队 lambda 被丢弃时也记录到 `lastRejected`。动态实测 slider 返回 `applied:"pending"`。
- **R-15 澄清**：基准原始数据 baseline 四档 `loadOk` 全为 False，其 loadMs 为失败耗时；patched 全 True 且耗时随尺寸合理增长 → 不是回退，关闭该项。
- 回归：MCP 动态 15 项 PASS；代码改动不影响单测路径（9 套 52 项此前已通过）。

## 第 8 轮（2026-12-19，提交 `53e0312`）

- `mainwindow.h`、`mainwindowautomation.cpp`：新增 `m_automationInCall` 重入闸门；`automationCall` 入口检测到嵌套调用（handler 内 `processEvents` 派发另一条 MCP 请求）直接返回 `Automation busy: nested call rejected while another call is in progress`，避免嵌套请求改写当前 handler 正在操作的工程状态。
- 动态验证（本轮新增覆盖）：彩色丝印导出（`Top_Silk_ENIG_Color.png` 为 RGBA 真彩色，采样 1743 色；其余层 `_Inverted.png`；保存/重开保持 color）；双面普通丝印导出 6 个 `_Inverted.png`（1-bit 调色板，1083×1160）；双面保存/重开保持 `artMode=double_sided`、`sourceSize` 一致。
- 回归：MCP 动态 15 项 PASS；30 轮并发 `tutorial_control resize_window` + `app_state` 压测 30/30 成功、无重入触发（闸门未被动态命中，仅编译+代码审查验证）。

## 第 9 轮（2026-12-19，提交 `d39f332`）

- `mainwindow.cpp`（**RO-1 修复**）：新增 `removeFileForcing()`，删除临时图片前清除只读属性；`loadImageFromPath` 目标删除、`loadBackImageFromPath` 目标删除、`cleanupTempImages` 清理三处统一改用它。修复只读源图片（JPG 等）重复导入失败的缺陷。
- `tests/tst_adaptive_halftone.cpp`：新增 `baseSilkAndGrayMinBuckets` 测试，覆盖 `dotBaseSilk=1`（白丝印底材→阻焊网点）与 `tone<grayMin`（underLo 跳过）两类桶；金标哈希 `9fd0bee2…` 由重构前旧实现与当前实现分别实测一致。adaptive_halftone 套件 6 项，合计 **9 套 53 项**。
- 稳定性：30 轮混合循环（4 种图片轮换导入、调参、导出、每 5 轮保存/重开、中途一次 4096² 导入）**fails=0**；工作集 274.2→280.8 MiB（含 4096² 峰值 296），句柄 471→476，服务存活。

## 第 10 轮（2026-12-19，提交 `1156453`）

- `automationui.cpp`：`close` 分支排队执行被拒时经 `recordRejected` 记录，返回值新增 `applied:"pending"`。无 toggle 的 `expand/collapse` 分支仍未记录。
- 动态验证覆盖扩展（未改代码）：3D 预览 `preview_screenshot view=3d` 输出 900×720、64×64 采样 1071 色、非全黑；区域选区拖拽创建 1 个区域，`local_goldThresh=120` 生效（保存 offsets `goldThresh:75`），导出 3 个图层变化，保存/重开区域仍在。

## 第 11 轮（2026-12-19，提交 `b4b1a6b`）

- `automationui.cpp`：无 `automationToggle` 的 `expand/collapse` 分支由 `QMetaObject::invokeMethod(..., QueuedConnection)` 改为 `QTimer::singleShot` 排队 + 执行前权限复查 + `DirectConnection` 调用 `automationSetExpanded`；被丢弃时 `recordRejected`，返回值加 `applied:"pending"`。AUD-13 各异步分支全部覆盖（仅 `lastRejected` 成功后不清空）。
- 稳定性：60 轮混合循环 **fails=0**；工作集 275.2→268.8→285.2（cycle 31 导入 4096² 后）→268.6 MiB，句柄 469→470→476→476，服务存活。内存与句柄收敛，无持续增长迹象。
- 动态实测：`groupBoardShape`/`groupEdgeSmooth`/`groupEdgeOperation` expand 均返回 `applied:"pending"`；MCP 动态 15 项 PASS。

## 第 12 轮（2026-12-19，文档更新）

- 验证覆盖扩展（未改代码）：8192×8192 PNG 经 MCP 导入成功，按 1600 万像素上限自动等比缩放为 3999×3999；墙钟 692ms、renderMs 404、active=gpu、error 空；工作集 176.5→1053.6 MiB、峰值 1104.3 MiB、句柄 460→471；`layers_export` ok、787ms、5 个文件；服务存活。未做 8192 原生 67MP 全分辨率处理。

## 第 13 轮（2026-12-19，提交 `223f726`）

- `imageprocessor.h/.cpp`：新增 `ImageProcessor::releaseBaseCache()`，释放 `m_cachedCopper/Mask/Silk/Bottom/CompositeBase` 五张缓存并重置全部缓存键（纯内存缓存，不影响输出，下次渲染自动重算）。
- `mainwindow.cpp::loadImageFromPath`：入口调用 `releaseBaseCache()`，换图/重开工程时先释放上一张图的基础层缓存，降低新旧图像同时驻留的峰值；同图会话内仍保留缓存，避免拖慢重复渲染。
- 实测：1083 图 270.7 MiB → 8192 输入 1074.0 MiB（renderMs 317）→ 切回 512 图后 **236.1 MiB**、renderMs 43。9 套 53 项单测全过；MCP 动态 15 项 PASS、FAILED=0。

## 第 14 轮（2026-12-19，提交 `6ecabfd`）

- `gpurenderbackend.cpp::render`：新增测试用故障注入——仅当环境变量 `PCBLG_TEST_FORCE_GPU_FAIL` 被显式设置时置 `d->error="forced-gpu-failure-for-test"` 并返回 false，用于动态验证 R4 的 GPU 失败回落路径；正常使用不设置该变量，行为不变。
- R4 动态验证（同一真实插画、两个独立进程，MCP 导出）：正常进程 `active=gpu, error="", renderMs=22`；注入失败进程 `active=cpu, error=forced-gpu-failure-for-test, renderMs=43`；两组导出 5 个 PNG 的 SHA-256 **全部相同**（0 差异图层）→ 失败被记录并正确回落 CPU，输出不变。R4 关闭。

## 第 15 轮（2026-12-19，提交 `007eb41`）

- `imageprocessor.cpp::applyHalftoneImpl`（**AUD-06 残余性能优化**）：每个 job 的每个底材桶先求实际像素覆盖的 grid 包围盒，只在盒内分配/遍历 `validCount/sumF/sumFX/sumFY/err/placedX/placedY/placedR` 8 个数组；空桶直接跳过。蛇形方向仍按绝对 gy 奇偶，误差扩散/放置邻域限制在盒内。实测 64 区域 renderMs 中位数 93→**64ms**，256 区域 177→**66ms**，区域数 ×4 耗时 ×1.03；64/256 区域各 5 个导出 PNG 与优化前 SHA-256 完全相同；9 套 53 项单测全过、动态 15 PASS。

## 第 16 轮（2026-12-19，提交 `6499871`；独立审查 verifier-round6plus 发现）

- **AUD-10 补全**：`expandCollapsibleGroupFor()` 改为返回 `bool`（是否确实展开了分组）；`ui_act` 的重试触发条件由仅 `Control is hidden` 扩为 `Control is hidden || Control is disabled`，且**只在返回 true 时重试**。修复折叠分组内被禁用控件（如 `QGroupBox_1` 内 `speckMinArea`）旧流程可展开成功、新流程直接失败的回归。动态实测：折叠后 `speckMinArea` `visible=False, enabled=False` → `set` 自动展开、值 0→1、恢复可见启用。
- **F06 极端比例修正**：容差改为 `expectedH × 1% + 0.005 + 0.005/srcAspect`（吸收宽度两位小数舍入经比例放大的量）；导出器尺寸下界由 `<= 0.1` 改为 `< 0.1` 与对话框一致；对话框默认值在短边四舍五入低于 0.1mm 时改由 0.1mm 短边反推长边并 `qBound(0.1, 500)`。动态实测：99×20000 源图 `0.5×100` 通过、`100×100` 拒绝；20000×99 源图 `100×0.5` 通过、`100×100` 与 `0.1×0.1` 拒绝。
- 回归：MCP 动态 15 项 PASS、FAILED=0。

## 第 17 轮（2026-12-19，提交 `8f8d689`）

- `tests/tst_dxf_parse.cpp`：新增 `excessiveEntityPairsAreRejected`（2,000,004 组、约 16 MB，低于 64 MB 文件上限，验证组数上限被拒且错误含“过多”）与 `negativeCoordinatesStillStitch`（以 (-50,-50) 为左下的方形切 4 段打乱拼接，验证负坐标映射覆盖 0..1）。dxf 套件 5 → **7 项**。
- `automationui.h/.cpp`、`mainwindowautomation.cpp`（**AUD-13 收尾**）：新增 `m_opSerial` 单调递增序号与 `lastApplied`；`queue`/`animateSlider`/菜单 open/close/expand-collapse 成功生效时 `recordApplied`，被拒时 `recordRejected`，两者共用同一序列，经 `app_state.automation.lastApplied/lastRejected` 暴露。解决“读到更早拒绝”的歧义（R-21）。
- 回归：9 套 **55 项**全部通过；MCP 动态 15 项 PASS、FAILED=0。R-20、R-21 关闭。

## 第 18 轮（2026-12-19，提交 `c0fc3e7`）

- `mainwindow.h`、`mainwindowautomation.cpp`（**R-23 确定性验证**）：新增测试探针——仅当显式设置 `PCBLG_TEST_NESTED_CALL` 时，在最外层 `automationCall` 置位后主动递归调用一次；闸门命中后在 `m_nestedProbe` 记录 `{rejected, error}`，经 `app_state.automation.nestedProbe` 暴露。正常使用不设置该变量，行为完全不变。
- 实测：设置探针时 `nestedProbe={"rejected":true,"error":"Automation busy: nested call rejected while another call is in progress"}`，工程状态完好（sourceSize 1083×1160、renderMs 20，未被嵌套请求改写）；不设置时 `nestedProbe={}`。此前 30 轮并发压测无法稳定命中，现为确定性验证。
- 回归：MCP 动态 15 项 PASS、FAILED=0；12 类畸形工程 12/12 恢复。

## 第 19 轮（2026-12-19，提交 `12bdc0c`）

- **新增 `tests/tst_eprj3_geometry.cpp` + `eprj3_geometry_tests.pro`**（第 10 套测试），覆盖 `.eprj3` 导出中此前无单测的几何分支：
  1. `customOutlineWritesPolygonPath`：自定义（DXF）归一化轮廓 → `layerId:11` 多边形，首点代码为 `"L"`，坐标按 100×50mm 映射为 (0, 1968.5) 与 (3937, 1968.5) mil；
  2. `holeExportsRoundHoleAndPad`：钥匙链孔导出 `"holeType":"ROUND"` + `"layerId":12` + `"padType":"ELLIPSE"`；
  3. `mismatchedAspectIsRejected`：2:1 源图用 100×100mm 被拒（错误含“宽高比”），改 100×50mm 通过。
- 测试套件 9 → **10 套，60 项**全部通过。
- 另完成 DPI/界面缩放矩阵实测（`QT_SCALE_FACTOR` 1.25/1.5/2.0）：窗口截图随缩放变化（1500×1000 / 1875×1250 / 2000×1227 / 2000×1080），**导出 5 图层 SHA-256 与默认完全一致**。

## 第 20 轮（2026-12-19，无代码提交；一次否定性验证）

- 尝试把 `.eprj3` 导出里的 `fmtNum()`（每顶点 3 次临时 `QByteArray` 分配）改为 `snprintf` + 预分配缓冲，自建 `eprj3bench` 基准（合成掩膜，`exportProject` 墙钟）实测**三档全部更慢**：3000×2000 247→322ms（+30%）、2000×1500 109→118ms（+8%）、1000×800 27→30ms（+11%）。
- **结论：该改动是回退，已 `git checkout` 撤销，`eprj3exporter.cpp` 保持原实现，无代码提交。**
- 方法教训（写入 PERFORMANCE_OPTIMIZATION §7）：该基准同档 min 与中位可差 30%+；首次 3 样本与 5 样本分别得出相反结论，判断优化必须以多档 min 比值同向为准。

## 第 21 轮（2026-12-19，提交 `c109c38`）

- `eprj3exporter.cpp::vectorizeBinaryMask`（**性能优化，实测快 54–61%**）：输出阶段坐标只依赖整数网格下标（`x ∈ [0,bw]`、`y ∈ [0,bh]`），原实现每顶点调用 2 次 `fmtNum`（约 100 万次），而不同取值仅 5002 个。改为先建 `coordX/coordY` 字符串表再查表；`json.reserve` 每环预留 16 → 40 字节（实测每环约 39 字节）。
- 实测（`eprj3bench`，每档 6 次 min）：3000×2000 219→**86ms**（快 61%）、2000×1500 101→**40ms**（快 60%）、1000×800 28→**13ms**（快 54%）。
- 输出一致性：`.epcb2` 剔除随机 UUID/时间戳后新旧**归一化文本完全相同**（2,373,844 字符一致）；真实插画经 MCP 导出 39ms / 10,848 子路径。
- 回归：10 套 60 项单测全过；MCP 动态 15 项 PASS。

## 第 22 轮（2026-12-19，提交 `4608277`）

- `eprj3exporter.cpp::vectorizeBinaryMask`（**性能优化，在查表基础上再快 7–9%**）：环追踪缓冲提到循环外复用，避免 148,887 个环各一次 malloc/free；追踪完拷贝入结果，`simplifyContours` 分支的面积过滤与简化都在复用缓冲上完成。
- 三版实测（每档 6 次 min）：3000×2000 185→83→**76ms**（累计 -59%）、2000×1500 90→43→**39ms**（-57%）、1000×800 27→14→**13ms**（-52%）；本轮增量 -8.4% / -9.3% / -7.1%。
- 输出一致性：三版 × 5 种配置，`.epcb2` 剔除随机 UUID/时间戳后归一化文本完全相同。
- 真实插画经 MCP 导出 3 次 60/30/42ms（10,848 子路径）。
- 回归：10 套 60 项单测全过；MCP 动态 15 项 PASS。

## 第 23 轮（2026-12-19，提交 `b357b7f`）

- `edgesharpener.cpp::thickenMask`（**AUD-15 修复**）：原实现对称圆盘核 `radius = width/2` 覆盖 `2*ceil(radius)+1` 像素，偶数线宽会加粗成 `width+1`。改为非对称核（`lo=-width/2`、`hi=width-1-half`、中心偏移 `shift=(hi+lo)/2`，按偏移后坐标算 p-范数），保证实际覆盖宽度恰为 `width`；奇数宽度时 `shift==0`，偏移集与旧实现逐项相同。实测核覆盖 width=4/6/8：5/7/9 → **4/6/8**；width=3/5/7/9 保持 9/21/37/69 不变。
- **新增第 11 套测试 `tests/tst_thicken_mask.cpp` + `thicken_mask_tests.pro`**（5 项）：偶数 2/4/6/8 精确、奇数 3/5/7/9 不变、width≤1 返回原图。用 `git show 255adcd:edgesharpener.cpp` 编同一测试，`evenWidthThickensExactly` 失败（width=2 实际 3）而 `oddWidthUnchanged` 通过，证明是真实缺陷且修复只影响偶数宽度。
- **台账更正**：AUD-02（合成重着色）第 4 轮已修，状态由“未修复”更正为已修复；`FINAL_ACCEPTANCE` 标题/结论从第 3 轮更新为当前状态（P1 全关、P2 大部分修复、R5/F06 非等比/F15 原子性等未完成）。
- 回归：**11 套 65 项**单测全过；MCP 动态 15 项 PASS、12 类畸形工程 12/12 恢复。

## 第 24 轮（2026-12-19，提交 `ca46715`）

- `eprj3exporter.cpp::vectorizeBinaryMask`（**边构建改像素转场，实测快 2.5–9.3%**）：原实现对每个前景像素做 4 次 `fg()` 邻域判断（约 1426 万次，3000×2000），改为对相邻像素 0/1 转场只在真实边界（约 139 万条）写边；四条边与首末行处理逐条对应原实现。
- 实测（对照 `255adcd`，每档 6 次取最小）：3000×2000 86→**78ms**（-9.3%）、2000×1500 40→**39ms**（-2.5%）、1000×800 13→**12ms**（-7.7%）。**低于审查代理估算的 17%，按实测汇报。**
- 输出一致性：7 种配置（含 61×37、3×2 极小样本）与对照版 `.epcb2` 剔除随机 UUID/时间戳后逐字节相同。
- 回归：11 套 65 项单测全过；MCP 动态 15 项 PASS；真实插画导出 45/36/33ms。

## 第 25 轮（2026-12-19，无代码提交；一次否定性验证）

- 尝试按 LED-F3 消除 `renderCompositeWithLEDs` 内层逐像素 `std::sqrt`（改距离平方比较，等价性已验证：三配置合成图 SHA-256 完全相同）。
- 计时实测两档方向不一致：2000×1500 39.3→39.6ms（**慢 0.8%**）、1000×800 18.6→**16.5ms**（快 11.3%）。
- **按既定判据（多档须同向）不采纳，已撤销，`ledlayoutengine.cpp` 保持原实现。** LED-F3 仍为未修复（其核心是 4 路 float 缓冲结构，本轮未动）。

## 第 26 轮（2026-12-19，提交 `75c6c73`）

- `edgesmoother.cpp::smoothMask`（**CORE-11 修复**）：两次距离变换由各占一份 `float[paddedSize]` 缓冲（各约 48 MB）改为**共用一份**——先算“到前景的距离”填背景像素的 `field`，再在同一缓冲算“到背景的距离”填前景像素；结束态正好是组件扫描 `pbg` 所需的背景距离，两次 DT 均先整块覆写、无跨调用状态。删除 `keep` 全图缓冲（约 12 MB/线程），改为先按 `field` 写 `out`、组件扫描时直接 `out[..]=1`。
- 实测（自建 `esprobe`，含新旧对照二进制，4 层 3000×2000 / 2000×1500，各 4 样本）：峰值内存 **521,400→406,648 KB（-21.1%）**、**271,740→206,328 KB（-21.8%）**；耗时中位数比 1.01 / 0.96（无退化）；输出 SHA-256 四样本全一致。
- 端到端：11 个真实插画场景（default_enig/hasl/osp/edge_canny/edge_lap/smooth8/mesh/speck60/white_mask/silk220/jpeg_input）导出哈希与改动前**完全相同（11/11）**。
- 未采纳候选（审查代理评估）：线程数降到 2（省 44% 但以时间换）、`before`/`after` 位压缩（各 4.9%、需改热循环、风险高）。
- 回归：11 套 65 项单测全过；MCP 动态 15 项 PASS；12 类畸形工程 12/12 恢复。

## 第 27 轮（2026-12-19，提交 `d34bdf5`）

- `mainwindow.cpp`（**LED-F6 修复**）：渲染一直使用全局滑块值（`滑块 × resRadScale × renderScale`），而 `LEDStrip::radius` 只是创建时的快照；创建后改滑块会让工程里保存的半径与实际渲染值脱节。修法：`s_ledRad` 的 `valueChanged` 把 `m_ledStrips` 各条 `radius` 同步为滑块值，载入工程后再同步一次。**渲染路径不变**。
- 实测：自动布灯 6 条 → 滑块改为 300 → `project_save` 后工程内 6 条 `radius` 全为 300、`controls.ledRadius=300`。
- 等价性：`light_auto` / `light_manual` 两场景四层导出哈希修复前后**完全相同（0 差异）**。
- 顺带修复等价性测试基建的两处缺陷（scratch 脚本，不入库）：①`light_auto` 场景原先在点击自动布灯**之后**才设半径滑块，而 `autoSuggestLEDs` 的布局依赖当时滑块值，导致 LED 位置非确定（3 次运行 1 次不同）；②导出前未等灯条落到 `app_state`，会导出空灯条。修正后同场景 3 次运行哈希一致。
- 回归：11 套 65 项单测全过；MCP 动态 15 项 PASS。

## 第 28 轮（2026-12-19，提交 `e5b12d7`）

- `ledlayoutengine.cpp::renderCompositeWithLEDs`（**LED-F3 主要方向**）：4 张全帧 `float` 累加缓冲（`aAcc/rAcc/gAcc/bAcc`，16 字节/像素）改为只覆盖「所有灯条包围矩形（两端 ± ledRadius）的并集」，下标计算由 `int` 改 `size_t`。盒外像素累加值恒为 0、原实现后续对其 `continue`，因此输出完全一致。
- 实测（`ledprobe`，min-of-7 同进程重复取最小值）：
  - 局部灯条 2000×1500：峰值 **109.8→74.8 MB（-32%）**、耗时 **11→1 ms**；
  - 局部灯条 3000×2000：峰值 **203.5→133.4 MB（-35%）**、耗时 **21→2 ms**；
  - 铺满全帧（最坏情况）3000×2000：峰值不变、耗时持平（63→63 ms）。
- 输出一致性：四配置合成图 SHA-256 全一致；`light_auto`/`light_manual`/`default_enig` 三场景导出哈希零差异。
- 回归：11 套 65 项单测全过；MCP 动态 15 项 PASS。
- 未做：逐像素 `sqrt` 消除（第 25 轮实测方向不一致，已撤销，见 PERFORMANCE_OPTIMIZATION §11）。

## 第 29 轮（2026-12-19，提交 `592c898`）

- `eprj3exporter.cpp/.h`（**F15 崩溃原子性补全**）：导出前把旧 PCB 备份为 `PCB1.epcb2.prev`，写 `.eprj3-export.journal`（记录 `newPcbSha256` / `newManifestSha256`）；清单与 PCB 都提交成功后删除日志与备份；所有失败路径同样清理。
- 新增 `Eprj3Exporter::recoverInterruptedExport(projectDir, outDetail)`：按日志摘要判定——清单已等于新摘要则只收尾；PCB 已等于新摘要而清单未更新则把 PCB 从 `.prev` 回滚；否则无需处理。**`exportProject` 开头自动调用**，实现下次导出自愈。
- 新增 2 项测试：`interruptedExportRollsBackPcb`（构造中断现场 → 恢复后 PCB 字节回到旧内容、日志与 `.prev` 清除、再次调用返回 false）、`completedExportLeavesNoJournal`（正常导出零残留）。`eprj3_geometry_tests` 5 → **7 项**。
- 真实导出实测：首次与覆盖导出均 ok，工程目录仅 `p.eprj3` + `pcb/`，无 `.journal`/`.prev` 残留。
- 回归：**11 套 67 项**单测全过；MCP 动态 15 项 PASS。

## 第 30 轮（2026-12-19，提交 `a5449a5`）

- 新增 `tests/tools/validate_eprj3.py`：**不依赖应用代码**的 `.eprj3` 结构校验器，检查清单必需字段、每条记录 `{header}||{payload}|` 形态、header/payload JSON 合法性、ticket 分段连续性（主文档与 BLOB 段各自 1..N）、首条 `DOCHEAD.docType=PCB`、必需记录类型、`IMAGE.layerId` 允许集合、`IMAGE.path` 首元素为坐标四元组、板框点数、BLOB `header.id` 为 `content` 的 SHA-256 且 base64 解出合法 PNG、OBJ 的 `blob:` 引用可对上 BLOB。
- 新增 `tests/tools/selftest_validate_eprj3.py`：对校验器做变异自检（破坏 payload、删 META、layerId 越界、缺尾 `|`、BLOB hash 非法），要求每个变异被**对应**的检查命中，避免"永远 PASS 的空壳"。实测 **5/5**。
- 验收实测：6 种导出变体（plain / HASL / OSP / 白阻焊 / 圆角+钥匙链孔 / 彩色丝印）全部 `RESULT: PASS`。
- 过程中的自我更正：校验器首版把 BLOB hash 查在 payload、把 ticket 假设为全局 1..N，均因对格式的假设错误而误报；已按实际生成规则修正（hash 在 header `id`；BLOB 段独立计数）。

## 第 31 轮（2026-12-19，无代码改动；整体验收复核）

- **累计改动 vs 基线归因**：13 场景自动后端下 patched 与 baseline 均差 Top 三层（0.020% / 0.017% / 0.004%）；**强制仅 CPU 时两者 5 文件哈希完全相同**；**patched 的 CPU 与 GPU 在 13/13 场景逐字节相同**。
- 结论：全部差异源自第 4 轮刻意的 GPU 色相精度修正（baseline GPU 与自身 CPU 不一致，patched 已对齐）；CPU 路径与基线零差异，AUD-06/CORE-11/LED-F3/eprj3 优化均未改变输出。

## 第 32 轮（2026-12-19，提交 `808acee`）

- 新增 `tests/tst_board_import_dxf.cpp` + `board_import_dxf_tests.pro`（**第 12 套测试**）：DXF 板框导入的**对话框级**契约，此前只有 `parseDxfOutline` 的纯解析单测。
  - `validDxfSwitchesToDxfShape`：60×40mm 矩形 LWPOLYLINE → 载入成功、切到「DXF 轮廓」单选按钮、宽高按 3:2 等比填入（容差 5%）；
  - `invalidDxfReportsError`：非 DXF 文本与不存在文件均被拒绝并给出原因，且**不得**切换到 DXF 形状；
  - `dxfDimensionsPreserveAspect`：90×30mm（3:1）导入后宽高保持 3:1，不被独立夹取破坏比例。
- 测试套件 11 → **12 套 72 项**全过。

## 第 33 轮（2026-12-19，无代码改动；R5 定级与 100 轮稳定性）

- **R5 实测定级**：3999×3999 下单次参数变更的 MCP 墙钟仅 **2–14 ms**（走渐进预览），松手后全分辨率固化 **344 ms** 发生在空闲期。渲染路径内不调用 `processEvents`，故「代次不能取消已开始的帧」在当前单线程模型下**不可达**——审计原描述需修正。GUI 冻结上限约 0.34 s（3999²）/ 0.08 s（2048²），记为「已知、不修」，新增 R-25。
- **100 轮混合稳定性**：**fails=0**，工作集 285.4→280.6 MiB（区间波动无持续增长），句柄 464→479 后趋稳，服务存活。此前最长仅 60 轮。

## 第 34 轮（2026-12-19，提交 `c01b0e4`）

- 新增第 13 套 `layer_export_tests`（8 项）：`LayerGenerator::exportLayersToFiles` 的导出契约——单色层命名与 EDA 锚点、彩色丝印走 `_Color.png` 且不进单色分支、双面六层齐全、LED 参考层按开关产出且位置/透明区正确、板框 DXF+参考 PNG 按 `isActive()` 产出、空目录返回 false。
- **变异验证**（证明测试非空壳）：①屏蔽彩色丝印分支 → `colorSilkExportsSilkAsColorPng` 失败；②去掉 `applyEDACalibrationPatch` → `normalLayersExportAsMonoWithAnchors` 失败。均精确命中，源文件已还原（`git diff` 为空）。
- 测试套件 12 → **13 套 80 项**全过。
- R-10（测试覆盖窄）更正为已补齐，并写明剩余缺口：`.eprj3` 被 JLCEDA 实际加载仍无覆盖。
- **F06 定案：不做**。`boardshape.cpp` 中圆角/孔/包边环/安全边距全部由 `shortSide` 推导（另有 3 处角落裁剪循环、2 处轮廓生成、4 处外部调用点）；`roundedRectSdf` 只接受单一半径且椭圆圆角无闭式解；DXF R12 无 ELLIPSE 实体；`.eprj3` 板框 `"R"` 简写只接受一个 `cornerR`、`holeType:"ROUND"` 要求 `width==height`，且椭圆角在 JLCEDA 中的解释**本机无法验证**。全量支持约 +400/−60 行、跨 6 文件。**实测现有拒绝阈值的实际几何误差上限仅 0.25 mm（约 2.7 px）**，制造上可接受，故维持拒绝策略，不引入不可验证的制造几何。

## 第 35 轮（2026-12-19，提交 `bc47b9d` / `e6d5220`，无代码改动；文档一致性重整）

发现并修正验收文档与正文自相矛盾之处（均为文档缺陷，非产品缺陷）：

- `FINAL_ACCEPTANCE.md` 标题与顶部摘要停在**第 22 轮**（写「11 套 65 项」「60 轮稳定性」），而正文已写到 0.29；小节顺序为「23–34 倒序 → 5–22 正序 → 4/3」，编号出现 `0.1`/`0.` 排在 `0.18` 之后。已改为：标题与摘要对齐当前（13 套 80 项 / 100 轮 / CPU-GPU 13/13），30 个轮次小节按轮次正序排列（行数前后一致，无内容丢失），§1 验收表与 §2 交付物按当前状态重写，§3 未解事项逐条标注处置结果并保留 §3.1 原始列表作历史对照，§4 由第 1 轮旧计划改为当前真实剩余（分「需外部环境」「已定案不做」「可选增强」）。
- `VERIFICATION_REPORT.md` 小节编号被早前批量替换损坏成 `0.0` / `0.00` / `0.00000000` …（第 5–22 轮全部错位），且第 30 轮排在第 22 轮之前。已重编号为 `## 第 N 轮：…` 并按轮次正序（28 块 → 28 块，285 行不变）；§8「仍未验证」由第 4 轮状态改写为当前状态，分「已补上证据 / 仍然未验证 / 已定案不做」。
- `TEST_PLAN.md` §1「已落地」由「渐进 10 / LED 3 / 曲线 2」改为 13 套 80 项并补列校验器与各脚本；§3 后续清单 7 项逐条标注 [已完成]/[部分]/[未做]。
- 备份：`D:\Backup\FINAL_ACCEPTANCE.md.bak-finalreport-20261219-210000`、`FINAL_ACCEPTANCE.md.bak-reorder-*`、`VERIFICATION_REPORT.md.bak-renumber-*`。
- 本轮重跑证据：13 套 80 项全过、MCP 动态 15 项 PASS、12/12 畸形工程恢复。

## 第 36 轮（2026-12-19，提交 `1ef1edf` / `59fe799`）

- `mainwindowautomation.cpp`（**+5 行，两处只读 JSON 字段**）：
  - `app_state.autoSegmentRunning`：自动分区是异步 `AutoSegmentJob`，此前不体现在 `animationRunning` 上，外部无法判断「分区算完没有」，只能盲轮询。
  - `app_state.regionEdges[].autoCreated`：区分自动分区生成与用户手绘区域（自动分区每次重建会整批替换前者）。
  - 两字段仅出现在 MCP 的 `app_state` 响应里，**不参与渲染/导出/几何**。
- 实测：分区进行中 `autoSegmentRunning=true`、完成后回到 `false`；一次分区生成 4 个区域，`autoCreated` 全为 `true`。
- 回归：13 套 80 项全过；冒烟 **16/16**；MCP 动态 15 项 PASS；`default_enig` 与 `light_auto` 导出哈希与改动前**完全相同**。
- 新增 `tests/tools/smoke_matrix.py`（入仓，路径可移植）：一次性验证双面 6 层、彩色丝印 RGBA、区域创建+局部调参+导出、3D 截图、8192² 上限缩放、保存重开、`.eprj3` 导出+结构校验+无事务残留，共 16 项。
- 风险台账勘误：R-02 由「高」下调为「低」（实测 2–14ms/344ms）；R-03、R-12 标为已结案；R-10 计数改为 13 套 80 项。

## 第 37 轮（2026-12-19，提交 `5e261d9`）

- `tests/tst_eprj3_geometry.cpp` 补 **2 项**，使 F15 恢复状态机的三个分支全覆盖（此前只测了「PCB 已换、清单未换 → 回滚」）：
  - `journalOnlyAfterBothCommittedIsCleanedUp`：清单与 PCB 都已提交、仅残留日志 → **不得回滚**，只清理；断言 PCB 字节原样保留、日志与 `.prev` 均被删除、返回 `false` 且提示含「已完成」。
  - `journalWithUntouchedPcbNeedsNoRollback`：日志存在但 PCB 仍是旧的 → 无需回滚，PCB 保持原样、日志被清理。
- **变异验证**：把分支①改成 `if (false)` 后，`journalOnlyAfterBothCommittedIsCleanedUp` 立即失败并报「已把 PCB 回滚到上一版本」——精确证明该测试防的是「把已完成工程误回滚」这一真实破坏。还原后 `git diff` 为空、9 项全过。
- `eprj3_geometry_tests` 7 → **9 项**；合计 **13 套 82 项**全过。
- 独立复审：派出只读审查代理复核第 26–37 轮改动（CORE-11 / LED-F3 / LED-F6 / F15 / app_state），运行约 40 分钟未返回，已中断；**该轮复审无结论，不计入证据**。审查清单中的关键点（LED-F3 空灯条/离屏灯条行为、`boxN` 溢出、CORE-11 的 `out` 全量覆写与 `distBuf` 线程局部性、F15 的 `manifestBytes` 单次序列化）已由主代理自行逐条核对，未发现问题。

## 第 38 轮（2026-12-19，提交 `b069b0d`）

F15 复查时发现两处**未被保护的缺口**，均属真实缺陷，已修复：

- **缺陷 A：`.prev` 备份未校验短写。** 原代码 `prev.write(previousPcbBytes);` 不检查返回值。磁盘将满时 write 返回短写，留下被截断的 `.prev`；`recoverInterruptedExport` 分支②只要 `.prev` 存在就 `rename` 回 PCB —— 等于把用户工程换成坏文件。修法：要求写入字节数相符且 `flush()` 成功；日志额外记录 `prevPcbSha256`；恢复前计算 `.prev` 的 SHA-256 与之比对，不符则走「移除新 PCB + 提示重新导出」。
- **缺陷 B：事务日志写失败被静默忽略。** 原注释称「日志写不出来不阻断导出：主流程仍靠下面的显式回滚保证错误路径一致」——那套回滚只覆盖**同进程**失败；进程在 PCB 提交后被杀时没有任何线索，崩溃原子性静默失效。修法：日志 `commit()` 失败即中止导出、清理 `.prev` 与残留日志，返回明确错误；磁盘上旧工程不动。
- 测试：`eprj3_geometry_tests` 9 → **11 项**，新增 `corruptedBackupIsNotRolledBack`（32 字节截断 `.prev`，断言不得被当作 PCB 写回）与 `journalWriteFailureAbortsExport`（日志路径占成目录制造失败，断言导出中止且不留 PCB/清单）。
- **变异自检 2/2**：①去掉 `prevPcbSha` 校验 → `corruptedBackupIsNotRolledBack` 失败；②禁用日志失败中止 → `journalWriteFailureAbortsExport` 失败。还原后 `git diff` 仅剩本轮修复。
- 回归：**13 套 84 项**全过；冒烟 16/16；MCP 动态 15 项 PASS。

## 第 39 轮（2026-12-19，提交 `389cae1`）

- 补测**自愈接线**本身：此前所有 F15 测试都直接调用 `recoverInterruptedExport`，**从未验证 `exportProject` 开头那一行自动调用**——若它被误删，全部单测照样通过，但崩溃恢复实际已失效。
- 新增 `reexportHealsInterruptedStateFirst`。**首版写错了、已废弃重写**：最初的写法是「构造中断现场 → 再导出成功 → 断言无残留」，但该场景无法区分有无自愈（正常导出路径会把 PCB/清单/日志全部覆盖）。变异实验证实：删掉接线后首版测试**仍然全过**，即空壳。
- 正确做法利用一个可区分点：**中断现场 + 新导出在清单阶段失败**。此时 `restorePreviousPcb()` 用「动手前从磁盘读到的 PCB」回滚——有自愈则读到真正的旧版本，无自愈则把中断时写坏的中间内容当成上一版。测试把清单路径换成目录制造确定性失败，断言回滚结果等于旧字节且不含 `INTERRUPTED-PCB-` 前缀。
- **变异自检 1/1**：删除 `recoverInterruptedExport(projectDir, nullptr)` 后，`reexportHealsInterruptedStateFirst` 立即失败并报 `without auto-recovery the interrupted content would be restored as the previous version`；还原后 `git diff` 为空。
- `eprj3_geometry_tests` 11 → **12 项**；合计 **13 套 85 项**全过；冒烟 16/16；MCP 动态 15 项 PASS。
- 过程中的自我更正：改写测试时用字符串切片误删了 `corruptedBackupIsNotRolledBack` 的函数体，导致 LNK2019；已补回。该测试此前已在上一轮验证过有效性，行为未变。

## 第 40 轮（2026-12-19，提交 `3a9506a`）

- `eprj3_geometry_tests` 12 → **15 项**，补上 `.eprj3` 导出中三条此前只有动态测试覆盖的分支：
  - `colorSilkEmitsObjAndBlobInsteadOfVectorSilk`：彩色丝印必须走 `OBJ` + `BLOB`（内嵌 PNG data URI、`docType=BLOB`、文件名 `top_silk_color.png`），且 **不得**再出现 `layerId=3` 的矢量 `IMAGE`；断言 `colorImageCount==1`。
  - `doubleSidedEmitsMirroredBottomLayers`：双面模式下底层（layerId 2/4/6）`mirror` 必须为 `true`、顶层（1）必须为 `false`，且 6 层全部输出（`vectorLayerCount==6`）。
  - `ledStripsWrittenToDocumentLayer13`：有灯条时 `layerId=13` 的 `POLY` 必须存在；无灯条时**不得**存在该 POLY。
- **变异自检 4/4**：①OBJ `mirror` 恒 false → 双面用例失败；②IMAGE `mirror` 恒 false → 双面用例失败；③忽略 `colorSilk` 退回矢量路径 → 彩色丝印用例失败；④LED 层号 13 改 12 → LED 用例失败。还原后 `git diff` 为空。
- 过程中的自我更正（3 处，均为测试写错、非产品缺陷）：①空白图层按设计不输出，故不能断言固定层数；②`layerId:13` 在 `LAYER` 声明表中恒存在，必须限定到 `POLY` 记录才算灯条；③`simpleInput` 的顶层丝印为全黑，需自行给内容才能凑齐 6 层。
- 回归：**13 套 88 项**全过；冒烟 16/16；MCP 动态 15 项 PASS。

## 第 41 轮（2026-12-19，提交 `cf7ff14` / `d32d748` / `95b1953`）
 
- **文档数字对齐**：`FINAL_ACCEPTANCE` 的三处「当前状态」声明与 `TEST_PLAN` §1 仍写「13 套 80 项」，实测为 **88 项**，已修正；逐轮历史计数（CHANGELOG、「第 N 轮」小节）保持原样不改。
- **如实列出无单测覆盖的源文件**（`TEST_PLAN` §2.0，用 `comm` 比对「改动过的 .cpp」与「13 套测试的 SOURCES」）：`mainwindow.cpp`/`mainwindowregions.cpp`/`mainwindowautomation.cpp`/`mcpserver.cpp`/`automationui.cpp`/`pcb3dpreviewwidget.cpp`/`tutorialguide.cpp`/`jlcedacli.cpp`，逐条写明原因与替代证据。`eprj3exporter.cpp` 曾被正则截断误判为未覆盖，实际由 `eprj3_geometry_tests` 覆盖。
- **发现并修复可测试性缺陷**：`tutorial_control` 与 `lighting3d_set` 早在 `automationCall` 中实现，但**从未注册为 MCP 工具**——外部只能读 `app_state.tutorial`、无法驱动教程步骤，3D 灯光也只能读不能设。现已在 `mcpserver.cpp` 注册（纯增量，工具数 12 → 14），实测：教程可启动（stepCount 15）、可跳步、可设卡片缩放；3D 灯光可重置、参数可生效。
- `smoke_matrix.py` 16 → **22 项**，新增教程 4 项 + 3D 灯光 2 项，全部 PASS。
- **修正测试脚本自身的脆弱断言**：`mcp_dynamic_test.py` 原本写 `len(names) == 12`，每次扩接口都会误报「失败」从而掩盖真实回归；改为「必需工具集合齐全 + 数量下限」。改正后动态 15 项 PASS。
- 回归：单测 **13 套 88 项**全过；冒烟 **22/22**；动态 15 项 PASS；12/12 畸形工程恢复。

## 第 42 轮（2026-12-19，提交 `41b570c` / 本轮测试提交）
 
本轮处理台账中此前未处置的 3 项真实缺陷（此前只关了 CORE-11）：

- **LED-F7（文案与语义不符，已修）**：滑块叫「自动布灯敏感度(0关)」，但它实际**就是自动布出的灯条数量**（值直接作为 `targetCount` 传给 `autoSuggestLEDs`，0 表示清空）。改为「自动布灯数量(0不开)」/「Auto LED Count (0=Off)」。实测 1:1 对应：滑块 1/3/7 → 灯条数 1/3/7。另查明「>12 会静默截断」在本机路径不可达：滑块上限 10，工程载入时 `setSlider` 已做 `qBound` 夹取；仅底层 API 直调才会遇到 `qBound(1,·,12)`。
- **CORE-09（越界写，已修）**：`EdgeSmoother::applyImpl` 校验了所有图层的尺寸，却**没校验 `composite`**；composite 比图层小时 `scanLine(y)`/`line[x]` 越界。已加同条件拒绝。变异验证：移除该守卫后，新测试直接**崩溃退出（exit=127）**，证明旧实现是崩溃级缺陷而非理论风险。
- **CORE-08（越界/错位读，已修）**：`buildBaseLayers` 的 CPU 路径用 `reinterpret_cast<const QRgb*>` 按 4 字节/像素直读源图，且用 `bytesPerLine()/sizeof(QRgb)` 算行跨度，但格式/stride 校验**只在 `gpuEligible` 里生效**。改为先把非 RGB32/ARGB32 或行跨度被填充的输入规范化为 RGB32，再走后续逻辑。变异验证：关闭两条规范化分支后，新测试报 `copper layer must be identical for RGB32 and RGB888 inputs`（RGB888 输入会产出不同铜层，证明旧实现确实读错位）。
- 新增测试：`edge_smoothing_tests` +1（`mismatchedCompositeSizeIsRejected`）、`adaptive_halftone_tests` +1（`nonRgb32SourceProducesSameLayers`，走公开 `processImage` 而非私有 `buildBaseLayers`）。合计 **13 套 90 项**。
- 等价性：`default_enig` 与 `light_auto` 两场景导出哈希与改动前**完全相同**（CORE-08 对正常 RGB32 路径无影响）。冒烟 22/22；动态 15 项 PASS。

## 第 43 轮（2026-12-19，提交 `7a65b52`）

- **BUILD-1 部分修复**：新增
  - `scripts/build-and-package.bat`：自动探测 Qt kit 与 `vcvars64.bat`（可用 `QTDIR`/`VCVARS` 覆盖）→ `qmake` → `nmake` → `windeployqt`，产出可直接分发的 `dist\`。
  - `scripts/build-tests.bat [--run]`：扫描 `tests\*.pro` 逐个构建全部 13 套单测，`--run` 额外离屏执行并打印每套 `Totals`。
  - README 新增「从源码构建」章节：依赖表（含 **Qt 6.5.x 与 MSVC 14.4x+ 不兼容**的显式警告）、一键打包、手动构建、测试、5 个命令行开关。
  - 徽章从 Qt 6.5.3 更正为 6.9.x。
- **`.gitignore` 修正**：原规则 `*build-*` 会误伤新增的 `scripts/build-*.bat`（`git add` 直接被拒），已收紧为 `/build-*/`（仅根目录），并补 `/dist/`。实测 `scripts/` 不再被忽略、`build-v180/` 仍被忽略。
- **实测验证**：①`build-and-package.bat` 退出码 0，`dist\` 38 项；在**剥离 Qt 的干净 PATH**（`env -i`）下运行 `dist\PCB_lightgraph.exe`，MCP `/health` 返回 `{"ok":true,"service":"mcp"}` —— 证明确实不依赖本机 Qt；②`build-tests.bat --run` 构建 13 套 `failed 0`，运行输出 90 项全过。
- 过程中两次自我更正：①首版 `.bat` 用 UTF-8 中文注释 + LF 换行，cmd 解析错乱（`exit=2`，报"不是内部或外部命令"）；改为 **ASCII 注释 + CRLF** 后正常；②`.gitignore` 的 `*build-*` 把新脚本一起忽略了。
- **CI 未做**：GitHub Actions 工作流无法在本机验证其正确性，按「不得提交未验证内容」原则不提交。

## 第 44 轮（2026-12-19，提交 `d9af2ea`）

- **CORE-10（CPU 热循环 HSV 开销，已修复）**：`buildBaseLayers` 的逐像素循环每像素调用 `isMetal(QColor(pixel), …)`；启用裸露基材时还会再调 `colorSimilarityPercent`。两者都只依赖「像素 RGB + 判定参数」，而真实图像颜色高度重复。
  - 实测统计：`real_art.png` 1083×1160 唯一色 **85,735（6.8%）**；合成图 `bench_4096` 4096² 仅 **4 种色**。
  - 实现：在每个行 band 内建直接映射缓存（`MetalSimCache`，8192 槽），键 = 像素 ⊕ 参数标签（金属 tag 编码 `pixelGold`，相似度用独立 tag），**命中要求像素与 tag 同时相等**，冲突即覆盖 —— 因此永远不会返回错误值，只可能降低命中率。缓存建在 band 局部，随线程生命周期结束，无锁、无陈旧数据风险。
  - **实测**（同源编出的新旧两版二进制、各 5 次取 min）：
    | 图 | 旧 | 新 | 变化 |
    |---|---|---|---|
    | real_art 1083×1160 | 24.7ms | **7.9ms** | **-68%** |
    | bench 1024² | 23.0ms | **3.2ms** | **-86%** |
    | bench 2048² | 69.7ms | **10.8ms** | **-85%** |
    | bench 4096² | 262.8ms | **17.4ms** | **-93%** |
    四档**同向**，符合既定判据。应用层「仅 CPU」4099² 全分辨率固化 **448→229ms（-49%）**；默认 GPU 路径 265→247ms（在噪声范围内，因 GPU 不经过该循环）。
  - **等价性**：4/4 导出场景（default_enig/hasl/light_auto/smooth8）哈希不变；**多区域**（两区域分别 `pixelGold=60/240`）五层 SHA-256 与旧版**完全一致**，证明按参数隔离正确；13 套 **90 项**单测全过；冒烟 22/22；动态 15 项 PASS。
- 过程中三次自我更正：①首版把缓存写成局部 struct 含 `static constexpr`，C++ 不允许（C2246）；②缓存条目未区分类型，同槽的金属/相似度结果会互相污染；③编辑时误把 `blendColor` 函数体重复插入一份，已删除。

## 第 45 轮（2026-12-19，提交见下）

- **CORE-05 定案：不修（死代码）**。核实发现：`douglasPeuckerSimplify` 确实被喂入 DFS 邀请序的像素集（几何无意义），但**该路径完全不可达**——`processEdgeSharpening` / `processEdgeOperation` 在整仓库**无任何调用者**，GUI 只用 `buildEdgeMaskForImage` 取掩码后自行着色。因此修 DP 等于实现一个没人用的功能。
  - 按「不重复造轮子」先查仓库：已存在正确的有序轮廓方案（`eprj3exporter.cpp` 环追踪 + `simplifyClosedLoop`），将来若接通 DP 应直接复用。
  - 处置：在 `dp_simplify.h` 写明输入必须有序、`extractConnectedComponents` 输出不可直接喂入，并指向既有正确实现。**不删除函数**（删除属重构，且算法本身正确、只是被错误调用）。
- **CPU/GPU 一致性复核（CORE-10 回归）**：13 场景 ×（强制 CPU / 强制 GPU），**13/13 逐字节相同**，确认记忆化未破坏双后端等价性。

## 第 46 轮（2026-12-19，提交见下）

- **CORE-14（合成回填颜色与图层不一致，已修复）**：这一条台账上一直写「待复现」。本轮先复现再修：
  - **复现**：写穷举/随机探测（5×5 掩码 × 4 层，20 万用例，阈值 3），统计「处理后合成图颜色 ≠ 新状态的权威色」的用例，**命中 35 例**。
  - **根因**（比原描述更具体）：`SpeckFilter::apply` 的合成回填只在「有同状态邻元」或「从原图采样到该状态调色板」时重画；两者都没有时，旧实现要么借用**不同材质**邻元的颜色，要么干脆把像素留成旧色 —— 合成图从此与图层不一致。
  - **修法**（复用既有机制，不新造轮子）：仓库里 `EdgeSmoother` 早已有权威合成色表 `lut16`（由 `ImageProcessor::buildSmootherLut` 生成，位序 `copper<<3|mask<<2|silk<<1|bottom`，与 `speckfilter.cpp::readTopStates` 的 `1<<li` **完全一致**）。给 `SpeckFilter::apply` 增加可选 `lut16` 参数，在上述两种情况之后改用 `lut16[新状态]` 取色；不提供色表时保持旧行为（纯 API 调用兼容）。`mainwindow.cpp` 两处调用点直接传入**已存在的** `smootherLut`（该变量在同一作用域、原本就是为曲线平滑构造的），不重复构造。
  - **验证**：穷举 35 例 → **0 例**；新增确定性用例 `speckRecolorUsesAuthoritativeLut`（把穷举中命中的真实 5×5 反例 `01 00 0D 00 03 / 00 03 00 03 0E / 03 00 01 01 00 / 01 03 03 00 01 / 07 00 00 03 00` 固化为测试），变异（禁用 LUT 回填）时失败并报 `composite disagrees with layer states at 1 pixel(s)`，修复后通过。
  - 回归：13 套 **91 项**单测全过；`speck60` 与 `default_enig` 导出哈希**不变**（说明修复只影响此前会残留旧色的像素，正常素材不受扰动）。
- 过程中的两次自我更正：①首版测试用「1px 孤立小点」构造，结果走的是「同状态邻元」分支（复制邻元原色 `0x0B1621`），根本没覆盖 CORE-14 路径；②改用「整幅面积阈值」时发现触碰边界的连通域会被跳过（`speckfilter.cpp:308-333`），最后改为直接固化穷举找到的真实反例。

## 第 48 轮（2026-12-19）

本轮为**验证轮**，生产代码零改动。针对 CORE-10 引入的新开销面（每个行 band 栈上 104 KiB 缓存 + 清零）做回归验证：
- **100 轮混合循环**：`fails=0`，工作集 283.4 → 276.6 MiB 无增长，句柄 474 → 479 趋稳。
- **小图**（模拟拖滑块逐帧，各 200 次取 min）：128² **-4%**、256² **-52%**、512² **-66%**，确认缓存初始化开销远小于收益，**无小图回归**。
- **退化输入**：1/2/3/8/63 px 与空图全部安全。
- **极端尺寸**：3999² 渲染 + 图层导出 + `.eprj3` 导出全程 2.3s，产出 5 张图层 PNG 与完整工程。
- 自查纠错 1 次：8192 场景按 `files` 字段统计得 0，实为**我把返回字段名猜错**，产物齐全；属脚本缺陷非产品缺陷。

## 第 49 轮（2026-12-19）

本轮为**验证 + 交付物维护**轮，生产代码零改动。

- **CORE-10 缓存槽数取舍有据可查**：编出 512/2048/8192 槽三个变体实测，`real_art.png` 上分别 10.0 / 8.2 / **7.0 ms** —— 缩小槽数会慢 43% / 17%，当前 8192 槽（栈上 104 KiB）不是过度配置；相对默认 1 MiB 线程栈安全。
- **发现并修复交付物过期**：`dist\PCB_lightgraph.exe` 时间戳 02:15 早于 HEAD 03:54，缺少 CORE-14 等修复。已重建并在 `env -i` 干净 PATH 下验证：`/health` ok、14 个工具、打开图片后 `render.active = gpu`、`error` 为空 —— 打包不缺件。
- **自查排除一个假疑点**：程序刚启动未开图时 `render.active` 显示 `cpu`，查证为**初始值**（GPU 只在真正渲染时初始化），开图后立即变 `gpu`，并非 GPU 回落失败。

## 第 51 轮（2026-12-19，提交见下）

- **发现并修复自己在第 46 轮引入的真实 bug（重要）**：CORE-14 的修复用错了位序。
  - `speckfilter.cpp::readTopStates` 的 state 是 `bit = 1<<li`，li 依次 copper/mask/silk/bottom ⇒ **copper=bit0、bottom=bit3**；
  - `ImageProcessor::buildSmootherLut` 的 16 项色表下标是 `copper<<3|mask<<2|silk<<1|bottom` ⇒ **copper=bit3、bottom=bit0**；
  - 两者**互为反序**，而第 46 轮直接写了 `lut16[st]`。独立探针实测 **5/5 材质组合取错色**：仅阻焊本应 `0x99bb77`（基材绿）却取到 `0xffffff`（纯白）；裸铜本应金色 `0xf0d98c` 却取白。
  - **为什么当时没测出来**：第 46 轮的测试按实现的错误假设写断言（测试里也用 `lut16[st]`），实现与测试一起错、照样通过——**自洽陷阱**。第 46 轮我甚至在 CHANGELOG 里写了「位序与 readTopStates 完全一致」，该判断是错的。
  - **修法**：新增纯函数 `SpeckFilter::lutIndexForState()` 做 4 位反序，并在头文件写清两套位序；查表改为 `lut16[lutIndexForState(st)]`。把该函数**暴露为公开纯函数**，因为管线级用例很难稳定触发回填分支（我试了三种构造：随机掩码、fixedOverlap 全图矛盾组合、整层丝印清除，前两种未落到该分支，第三种颜色恰好相同），直接测映射才是能稳定抓住这类错误的方式。
  - **测试重写**：按**材质语义**断言（`copper<<3|mask<<2|silk<<1|bottom`，即 `buildSmootherLut` 的公开约定），不依赖任一侧内部位序；逐组对照 8 种材质组合，并额外断言「仅丝印」不得解析成「仅阻焊」的颜色。
  - **变异验证**：把映射改回恒等（即原 bug）后，测试立即失败并精确报 `仅铜: state=0x1 -> lut index 1, expected 8`。
  - 回归：13 套 **91 项**全过；`speck60`/`default_enig`/`light_auto` 导出哈希**不变**（该分支在正常素材里很少触发，但错误真实存在）。

## 第 52 轮（2026-12-19，提交 `c1b0ffc`）

生产代码零改动，本轮把第 51 轮的位序教训固化为**跨模块不变式测试**，并借此排查了仓库里所有同类位点。

- 全仓库排查「状态/元组 → 色表下标」的消费方，共 4 处：`EdgeSmoother`（tuple 左移拼接，**正确**）、`ImageProcessor` CPU（即 LUT 定义本身）、GPU 着色器（`v & 31`，正确忽略 `bottomOpen`）、`SpeckFilter`（需经 `lutIndexForState` 反序，第 51 轮已修）。**没有发现第三处位序错误。**
- 顺带核实两处越界疑虑：`speckfilter` 的 `palette[8]`（`topCount ≤ 3`，状态最大 7）与 `EdgeSmoother` 的 `1u << layerCount` 动态尺寸，**均安全**。
- 新增 `lutIndexConventionsAgreeAcrossModules`（+1 项，8 → 9）：对照三处约定 + 断言四种单层色两两不同 + 端到端抽查丝印/阻焊不互换。
- 变异：改回恒等映射后**两个**用例同时失败（`state=0x1 -> 1, expected 8`）。
- 回归：13 套 **92 项**全过；冒烟 22/22；动态 15 项 PASS；13 场景 **CPU/GPU 13/13 逐字节相同**。

## 第 53 轮（2026-12-19，提交 `1f67a48`）

**用官方校验器复核导出，发现并修复一个影响每一次导出的真实缺陷。**

- **找到官方基准工具**：`easyeda/easyeda-format-skill` 提供**零 npm 依赖**的 `validate-source.js`，内含官方类型定义与 JSON Schema（各图元必填字段、层号枚举 `ELayerCode`、引用完整性、几何合法性）。已原样取入仓库 `tests/tools/official_validate_source.js`（MIT，来源与升级方式见 `tests/tools/README.md`）。
- **缺陷（EPRJ-1）**：`.epcb2` 的 `META` 记录缺官方必填字段 `folder`，且 `zIndex` 写成 `null`（官方是数值）。官方校验器报 `SCHEMA_REQUIRED: 缺少必填字段 "folder"`。
  - **影响面**：修复前 `r30-val` 的 **6/6 导出变体全部 1 error** —— 也就是说**每一份导出都带着这个缺陷**。
  - **为什么之前没发现**：我自己写的 `validate_eprj3.py` 只验证内部自洽（ticket 连续、BLOB 引用、SHA-256、行尾 LF、类型白名单），**字段是否齐全、拼写是否符合官方 Schema 完全没查**。这再次印证「内部自洽不等于符合规范」。
- **修复**：`meta[zIndex]=1`、`meta[folder]=""`。
- **验证**：重导 6 个变体（plain / white_mask / rounded_hole / finish_hasl / finish_osp / color_silk），官方校验全部 **0 error / 0 warning**；13 套 **92 项**单测全过（`eprj3_geometry_tests` 15 项未受影响）。
- **同时纠正我自己的测试脚本错误**：首次重导时我用了不存在的控件名（`cornerRadiusPct`/`holeEnabled`/`colorSilk`），`ui_act` 报 `Unknown control id`，导致 `rounded_hole` 与 `color_silk` 实际是默认配置的重复导出（字节数与另两个完全相同可证）。查实际控件 id 表后改用 `cornerRadius`/`holeEnable`/`silkMode`，重导得到 37 / 41 条记录的真实变体才通过校验。

## 第 54 轮（2026-12-19，提交见下）

生产代码零改动。把上一轮引入的官方校验器与两条跨文件不变式**接入自动化回归**。

- **`validate_eprj3.py` 新增跨文件身份闭合检查**：清单 `profile.pcbs` 的键/`uuid`/`board` 必须与 `.epcb2` 的 `DOCHEAD.uuid`（`docType=PCB` 那一段）和 `META.board` 一致，且 `META.board` 必须在 `profile.boards` 里。**踩到一个坑**：`.epcb2` 可能含多段 DOCHEAD（彩色丝印会追加 `docType=BLOB` 段），按「最后一段」取会拿到 `uuid="BLOB"` 造成假失败——已改为按 `docType` 取主文档。
- 自检 7 → **8/8**：新增「清单身份与 PCB 不符」用例，变异体（改清单 pcb uuid）确认被捕获。
- **冒烟 22 → 23 项**：新增 `7d 官方 Schema 校验`，每次冒烟都会用官方 `official_validate_source.js` 校验导出的 `.epcb2`；**无 node 时记为「跳过」而不是「通过」**，避免环境缺失被误当成功。
- 复核：6 个导出变体（plain / white_mask / rounded_hole / finish_hasl / finish_osp / color_silk）的清单↔PCB 身份**全部闭合**。
- 过程中纠正自己两次脚本错误：①取最后一段 DOCHEAD 导致假失败；②自检脚本漏 `import json`。

## 第 55 轮（2026-12-19，提交 `76d8ffe` / `3151d0e`）

**主题：把「交付包落后于源码」从靠记忆改成可检查。**

- **发现问题**：`dist\PCB_lightgraph.exe` 是 04:07 构建的，而 `eprj3exporter.cpp` 在 05:46 还有改动（EPRJ-1 修复）——**交付包又落后了**。这已是第 49 轮修过、今天再次发生的问题。
- **做法**：
  - `scripts/build-and-package.bat` 打包成功后把当前 HEAD 写入 `dist\BUILD_COMMIT.txt`；
  - 新增 `scripts/check-dist-freshness.bat`：比对戳与「最后一次改动 `*.cpp`/`*.h` 的提交」，退出码 0=新鲜、1=过期、2=无法判定（无 git）。**只比对代码提交**，纯文档/测试提交不算过期。
- **验证（三种情形全覆盖）**：
  | 戳 | 判定 | 说明 |
  |---|---|---|
  | 当前 HEAD | `FRESH` | 正常 |
  | 上一代码提交 | `FRESH (only doc/test commits since)` | 纯文档变更不误报 |
  | 更早提交 | `STALE`（exit 1） | 真实过期被抓到 |
- **同时验证打包产物本身**：重建后在 `env -i` 干净 PATH 下运行 `dist\PCB_lightgraph.exe` —— 14 个工具、`render.active=gpu`、`.eprj3` 导出成功；导出的 `.epcb2` 过**官方校验器 0 error/0 warning**、自写校验器 PASS。证明 EPRJ-1 修复确实进了交付物。
- 回归：13 套 **92 项**单测全过。

## 第 56 轮（2026-12-19）

**生产代码零改动。本轮补齐了官方校验的覆盖缺口。**

- **发现缺口**：此前做官方校验的 6 个变体**都不含层 13**（都没开灯光）——也就是说 LED 灯条写入的 `POLY` 图元**从未被官方 Schema 校验过**。
- **补测 3 种此前未覆盖的配置**：
  - `led5`（5 根灯条 → 层 13 POLY，41 条记录）
  - `double`（双面艺术画，38 条记录）
  - `double_color`（双面 + 彩色丝印，43 条记录）
- **结果**：三种配置官方校验均 **0 error / 0 warning**；自写校验器（含清单↔PCB 身份闭合）同样 PASS。合计 9 种配置全部通过。
- 回归：冒烟 **23/23**、动态 15 项 PASS。

## 第 57 轮（2026-12-19，提交 `4ffa302`）

**生产代码零改动。把「9 种配置的官方校验」从一次性手工变成可重复执行的脚本。**

- 新增 `tests/tools/eprj3_matrix.py`：逐档导出 9 种配置并跑两套校验器。**每档前显式复位基线**——实测过不复位的后果：彩丝设置泄漏到后面的双面档，两档记录数完全相同，看着「都通过」实则有一档没测到目标分支。
- **发现并更正上一轮的数据污染**：第 56 轮那批手工导出同样未隔离，`color_silk` 记为 41 条，实际应为 **40**（多出的 `PAD` 来自 `rounded_hole` 档的贯通孔设置）。结论（全部 0 error）不变，变的是记录数这一列。
- 隔离后实测记录数：plain 36 / white_mask 36 / rounded_hole 37 / finish_hasl 36 / finish_osp 36 / color_silk 40 / led5 41 / double 38 / double_color 43 —— 九档互不相同，说明每档确实走到了各自分支。
- `README.md` 补「导出矩阵」一节并写明复位基线的理由；`.gitignore` 忽略默认导出目录 `eprj3-matrix/`。
- 脚本自查修正两处自身错误：素材路径写死为仓库根（实际在 `build-v180/real-assets`）、`project_open` 返回值未检查导致错误推迟暴露。

## 第 58 轮（2026-12-19）

**生产代码零改动。修正冒烟脚本自身的状态污染。**

- **问题**：`smoke_matrix.py` 第 2 步设为彩色丝印后**不复位**，而彩丝模式会强制表面处理为沉金并禁用若干控件（`mainwindow.cpp:2208`）⇒ 第 3–9 步实际都跑在「彩丝+沉金」下，与步骤名不符。**23/23 是真的，但覆盖的不是名字说的配置。**
- **修**：第 2 步后复位 `silkMode=0`；新增 `2c` 断言——不仅看设置成功，还**回读 `silkMode` 必须为 0**。
- **结果**：冒烟 23 → **24 项，24/24 通过**；复位后无既有用例由通转败 ⇒ 此前污染未掩盖真实缺陷。

## 第 59 轮（2026-12-19，提交 `1416991`）

**生产代码零改动。本轮发现并修正了「动态回归」证据链的两个问题。**

- **问题 1：一条恒真断言**。`mcp_dynamic_test.py` 里 `check(st.get(...) is True or ... or True, ...)` —— 末尾的 `or True` 让它**永远通过**，等于一个空壳用例，却计入了「动态 15 项 PASS」。已改为检查实质内容：打开图片后 `sourceSize` 宽高为正、`render.active ∈ {cpu,gpu}`、`fullResolutionCurrent` 为布尔值；失败信息也带出这三个值。
- **问题 2：脚本只在临时目录，不在仓库**。连续多轮引用的「动态 15 项 PASS」他人无法复现。已移入 `tests/tools/mcp_dynamic_test.py`（`--port`/`--out` 可传参，默认端口 18765、工作目录 `<仓库>/mcp-dyn`），README 补用法，`.gitignore` 忽略 `mcp-dyn/`。
- **顺带发现一个对照事实**：对比「上一轮那次的动态输出」与「本次干净进程」——上一轮 `layers_export` 产出 **8 个文件**（含彩色丝印与双面层），本次 **5 个**。说明那次是在**被污染的后台进程**上跑的（前序步骤残留了彩丝+双面状态）。与第 57/58 轮同类问题：**跑测试前没确认进程是干净的**。
- 结果：仓库版动态 **15 PASS / 0 FAIL**；新断言实测输出 `sourceSize={'height': 256, 'width': 256} backend=cpu fullRes=True`。

## 第 60 轮（2026-12-19，提交 `ec6d7b8` / `541eafe`）

**生产代码零改动。修掉动态测试里一个「参数形同虚设」的缺陷。**

- `mcp_dynamic_test.py` 的 `--port` 此前**只对 HTTP 请求部分生效**；两处**原始 socket** 检查（客户端断开竞态、通知 202 语义）仍硬编码 `18765`。默认端口跑时看不出来，一旦换端口这两项就会去连一个没有服务的端口。
- **对照验证**（不是只看「改完还能过」）：服务监听 18777 时，
  - 旧版（硬编码）：直接 `URLError <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>`
  - 新版 `--port 18777`：**15 PASS / 0 FAIL**
- README 补非默认端口用法，并注明该缺陷已修正。

## 第 60 轮（续）（2026-12-19，提交 `32aeeba`）

- **长稳脚本入仓**：`tests/tools/stability_run.py`（`--port`/`--rounds`/`--out`），此前只在临时目录、「100 轮 fails=0」无法复现。素材目录改为在 `build-*/` 下**查找**，找不到直接抛错而不是静默跳过（跳过会让 fails=0 失去意义）；非 Windows 平台的进程指标返回 `None` 而不是伪造数字。
- **冒烟验证**：`--rounds 12` 实测 `fails=0`；中途打开 4096² 大图那轮工作集升到 1088.8 MiB，符合预期。
- README 补「长稳循环」一节；`.gitignore` 忽略默认工作目录 `stability-work/`。
- **100 轮长稳已用仓库版脚本复现**：`fails=0`，工作集 278.5 → **274.0 MiB**（无增长；第 51 轮 1087.2 MiB 峰值来自中途插入的 4096² 大图，随后回落），句柄 469 → 475 趋稳。与历史记录一致。

## 第 61 轮（2026-12-19，提交 `5f229c0`）

**生产代码零改动。新增「一键跑完全部验证」入口，过程中揪出两个会让验证结果失真的问题。**

- **新增 `tests/tools/run_all.py`**：依次跑 单测 → 冒烟 → 动态 → 导出矩阵 → 长稳，汇总 `TOTAL: n/m 套通过`。设计上三条硬要求：
  - **每套用独立的应用实例**。实测：跑完冒烟再跑导出矩阵，`led5` 会因「控件被隐藏」失败——冒烟第 8 步启动的教程没结束、`lightEnable` 组随之隐藏。共享实例会让后一套在错误前提下跑。
  - **端口被占用直接报错退出**，不会连到别人的进程上跑出一堆无意义的 PASS。
  - **只杀自己启动的进程**（不用 `taskkill /IM`），不误杀用户正在用的实例。
- **发现 `build-tests/` 有两套并行构建树**：短名目录（`autohalf/` 等，来自早期临时脚本）与全名目录（`adaptive_halftone_tests/` 等，来自 `scripts/build-tests.bat`），**新旧不一致**。`run_all` 首版假设「目录名 == exe 名」，挑到了陈旧的 exe，报出 **13 套 90 项**（真实为 92 项）。已改为收集所有 exe 并按 mtime 去重，实测 **13 套 92 项**。
  - 这也解释了此前偶发的 90/92 差异：不是测试变了，是**跑到了旧二进制**。
- 顺带修掉两处写死的绝对路径：`smoke_matrix.py` 的 `--root` 默认值（改为扫描 `build-*/` 自动定位）、`eprj3_matrix.py` 的素材候选路径（同上）。
- **最终实测**：`TOTAL: 5/5 套通过` —— unit 13 套 92 项 / smoke 24/24 / dynamic 15 PASS / matrix 9/9 / stability 5 轮 fails=0。

## 第 62 轮（2026-12-19，提交见下）

**生产代码零改动。本轮修的是「报告与事实不符」，分两类。**

### 一、我自己写的检查脚本判错了（假阳性）

`check-dist-freshness.bat` 原逻辑只比较「戳 == 最后一次源码提交」**是否相等**。当打包发生在某次提交之前、而其后的提交只改文档/测试时：

- 戳 = `f5ab0f8`，最后源码提交 = `1f67a48`（是 `f5ab0f8` 的**祖先**）⇒ 源码改动**已在包里**，本该 FRESH；
- 脚本却因两者不相等报 **STALE**。

已改为用 `git merge-base --is-ancestor` 判祖先关系。三种情形实测（**直接读脚本退出码**，不经管道）：

| 戳 | 期望 | 实测 |
|---|---|---|
| `f5ab0f8`（晚于最后源码提交） | FRESH | exit=0 |
| 当前 HEAD | FRESH | exit=0 |
| `5388ea8`（更早） | STALE | exit=1 |

> 附带的自身教训：第一次测退出码时我写的是 `cmd.exe //c ... | tail -1; echo $?`，拿到的是 `tail` 的退出码，把 STALE 误显示为 `exit=0`。改为重定向到 `/dev/null` 后单独取 `$?` 才是真值。

### 二、验收文档里有三处与事实不符

| 位置 | 原文 | 实际 | 处理 |
|---|---|---|---|
| 标题 / 基线 / 验收表 / 复现命令 | 13 套 **88 项** | **92 项** | 全部改为 92 |
| 文档与变更记录更新 | 进度日志 **T1–T35** | **T1–T62** | 改为 T62 |
| 修改后全项目的复核 | 「独立质量团队…**已完成**；子代理结论由主代理逐条核对」 | 第 37 轮派出的审查代理运行约 40 分钟未返回、已中断，**无任何结论** | 改为「**部分完成**」，并明确写出「外部独立复审未取得结论、不计入证据，本表不声称存在独立第三方复核」 |

表格标题的提交号也由 `bc47b9d` 更正为当前 HEAD。

**为什么这条最重要**：前两类（项数、日志编号）只是数字过时；第三类是**把不存在的证据写成已完成**。验收报告的价值全在于「写了的就是真的」，这一处若不改，整份报告的结论就不可信。

## 第 63 轮（2026-12-19，提交 `341586e` / 见下）

**生产代码零改动。继续校准文档与事实的一致性，本轮查出三类具体过时。**

- **`TEST_PLAN.md` §1「已落地」整节重写**：原本写「13 套 **88 项**」，还写着 `build_tests.bat`（临时脚本名，仓库里是 `scripts/build-tests.bat`）、`stab100.py`（已迁入仓库并改名 `stability_run.py`）。按现状重写：13 套 **92 项**并逐套列数（`edge_smoothing` 5→**6**、`adaptive_halftone` 6→**9**）、双轨 `.eprj3` 校验、动态/畸形/导出矩阵/长稳四套入仓脚本、`run_all.py` 一键入口。逐套相加 = 92，已核对。
- **`RISK_REGISTER.md` R-10**：这条风险条目的「当前状态」写「现为 **13 套 80 项**」，与实际 92 不符，已更新并注明实测轮次。
- **`ARCHITECTURE_REVIEW.md`**：其建议「增加 `scripts/build.ps1`、`windeployqt` 打包与 CI」引用了不存在的脚本。已加批注说明**已部分落地**（`.bat` 形式的打包/新鲜度检查/测试脚本），并明确 **CI 未做**及其原因。
- **新增一项文档体检方法**：把文档里出现的 `tests/tools/*` 与 `scripts/*` 路径全部抽出来逐个 `test -e`，找出引用了不存在文件的条目。本轮据此发现 `scripts/build.ps1`；另一处 `scripts/build-` 是 `build-*.bat` 被正则截断的假阳性。
- 说明：`CHANGELOG.md`/`TEST_REPORT.md` 里的旧项数是各轮历史记录，按「历史只增不改」原则**保留不动**，不参与本轮校准。
- **新增 `tests/tools/doc_audit.py`（文档一致性体检）**，把上面这些人工核对变成可重复执行：
  - 查文档里引用但**不存在**的 `scripts/*`、`tests/tools/*` 路径（按 glob 处理通配符）；
  - 查「当前状态」文件里声明的单元测试项数与**实测**是否一致（项数从实际测试二进制读，不写死）。
  - **判定「当前状态」vs「历史」的规则**：`CHANGELOG.md`/`TEST_REPORT.md` 整份视为历史；其余文件里，标题带「第 N 轮」（含「第 23–24 轮」区间写法）的小节、以及行内自带轮次标记的行，也视为历史——它们记录的是当时结果，按「只增不改」保留原文。
  - **变异自检**：向 `TEST_PLAN.md` 注入「88 项 + 不存在的 `scripts/ghost-script.bat`」，审计报出 2 处且退出码 1；还原后 0 问题、退出码 0。
  - 当前状态：**`DOC_AUDIT: 未发现问题`**，实测单元测试 13 套 92 项。
- README 补该工具用法（过程中因反引号被 shell 解释，README 一度出现重复标题与空壳段落，已逐次修正至干净）。

## 第 64 轮（2026-12-19）

**生产代码零改动。本轮重新取证，不沿用旧快照结论。**

- **当前 HEAD vs `patched` 快照**：13/13 场景哈希**完全相同** ⇒ 拍快照后至今导出输出无漂移。
- **当前 HEAD vs 现场重跑的 v1.8.0 基线**（基线仓库 @ `5dc6567`，重新启动其二进制测 7 场景）：
  - `default_enig`/`hasl`/`edge_canny`/`mesh`/`speck60` 每场景 3 个文件差异；
  - `light_auto` 4 个（多出 `LED_Placement_Reference`，属 LED 修复预期）；`smooth8` 4 个（曲线平滑改进，属该功能预期）；
  - **像素级核对**：`default_enig` 差异 = 257+211+48 = **516 px**，与既有记录「第 4 轮刻意 GPU 色相修正 516 px」**完全吻合**，且差异全部落在 Top 三层、底层无差异。
- **顺带核实**：生产代码无遗留 `TODO/FIXME`（仅第三方 `FluentUI3Style` 两条，与本审计无关）。
- 结论：相对 v1.8.0 的行为差异仍限于已归因的几处，**未发现新的未归因漂移**。

## 第 65 轮（2026-12-19，提交见下）

**生产代码零改动。把「陈旧测试二进制」这个坑改成会自己喊出来的警告。**

- **背景**：`build-tests/` 下同时存在两套目录——短名（`autohalf`/`board`/`dxf`…，早期临时脚本留下）与全名（`adaptive_halftone_tests`…，`scripts/build-tests.bat` 产出）。两套新旧不同。第 61 轮我曾因此报出「13 套 90 项」而实际是 92 项，**输出看起来完全正常**，只有和真值对照才暴露。
- **改法**：`run_all.py` 扫描单测时记录同一测试名的多个候选目录；若发现重复，**打印 WARN 并列出每个目录的 mtime 与「<== 采用」标记**，同时提示「建议删除陈旧目录或重新跑 scripts\\build-tests.bat」。
- **实测**：13 个同名测试存在多目录；短名目录 mtime 更早（如 `autohalf` 05:34 vs 全名 07:43），按 mtime 取最新是对的。最终仍报 **13 套 92 项**。
- **顺带**：用第 62 轮修好的 `check-dist-freshness.bat` 复核交付包 —— `FRESH (all source changes up to 1f67a48 are included)`，退出码 0。即修复后的判定在真实场景下确实判对（此前会把这种情况误报 STALE）。

## 第 66 轮（2026-12-19，提交 `5c7038a`）

**生产代码零改动。更正自己上一轮的一处不实陈述。**

- 上一轮给用户的回复里写了第三处自我更正：「第一次写 WARN 时我用了 `datetime` 的 import 写在循环里……**已移出**」。**实际没做**——核实 `run_all.py` 第 113 行 `import datetime` 仍在循环体内。
- 本轮真正移出：`import datetime` 提到模块顶部（第 16 行），循环内只留 `datetime.datetime.fromtimestamp(...)`。
- 验证：语法检查通过；`run_all.py --skip smoke,dynamic,matrix,stability` 仍输出 WARN（13 个同名测试多目录）、单测 **13 套 92 项**、`TOTAL: 1/1 套通过`。
- 该错误陈述只出现在对话回复中，**未写入任何文档**（已 grep 确认 docs 与进度日志均无 `datetime` 字样），因此按「历史只增不改」无需修改旧条目，只需本条说明。
- 教训：这正是我一直在审计别人（和自己测试）的那类问题——**声称已完成但没验证**。报告的每一句「已做」都必须有可核对的依据。

## 第 67 轮（2026-12-19，提交 `dd1bf7e`）

**生产代码零改动。把「文档一致性体检」并入一键入口，并从一处重复劳动改成复用实测值。**

- **上轮遗留的验证**：上一轮改了 `run_all.py`（移动 `import datetime`），但只跑了 unit 部分。本轮补跑**完整 5 套**：unit 13 套 92 项 / smoke 24 / dynamic 15 PASS / matrix 9/9 / stability 5 轮 fails=0，全过 ⇒ 该改动未破坏流程。
- **`doc_audit.py` 增加 `--actual 13:92`**：接受调用方已测得的「套:项」，不再自己重跑一遍单测。带参数实测耗时为 **0s**（此前要跑完 13 套）。
- **`run_all.py` 内嵌文档体检**：跑完单测后把刚测出的数字传给 `doc_audit.py`，作为第 6 项检查。实测 `TOTAL: 6/6 套通过`：
  ```
  PASS unit: 13 套 92 项，失败 0
  PASS doc: exit=0 DOC_AUDIT: 未发现问题
  PASS smoke: exit=0 SMOKE: 24/24 passed
  PASS dynamic: exit=0 FAILED=0
  PASS matrix: exit=0 MATRIX: 9/9 configurations passed
  PASS stability: exit=0 FINAL rounds=5 fails=0
  ```
- **变异核对**：给 `doc_audit.py --actual 13:88`（故意给错）→ 报 `TEST_PLAN.md:5: 写着 13 套 92 项，实测 13 套 88 项` 等 2 处并 **exit=1**；给 `13:92` → exit=0。不带参数时仍能自己跑单测取实测值（exit=0）。
- 过程中我自己的两处修正：① `--actual` 路径一度打印两遍「实测单元测试」；② 清理无用变量时**改坏了缩进**（`IndentationError`），已整块重写并复测。另，管道后再 `echo $?` 拿到的是 `tail` 的退出码（老问题，本轮已改为重定向取真值）。

## 第 68 轮（2026-12-19，提交 `54f6bc8`）

**发现并修复 F15 事务恢复自身的漏洞（EPRJ-2）：回滚不是原子的。**

- **漏洞**：`recoverInterruptedExport` 的「需回滚」分支是 `QFile::remove(pcbPath); QFile::rename(prevPath, pcbPath);` —— **两步之间断电**会留下「PCB 缺失 + `.prev` 仍在」。下次恢复时，清单摘要不符、PCB 摘要也不符（文件已不存在），于是落入末尾 else 分支「PCB 未被替换 ⇒ 无需回滚」，**接着把 `.prev` 和日志一并删除**——唯一一份旧 PCB 就这样没了，工程只剩旧清单、没有 PCB。
- **修复**：
  1. 回滚改为 `QSaveFile` **原子替换**（写同目录临时文件再改名），不再存在「先删后放」的中间态；
  2. 新增分支：**PCB 缺失但 `.prev` 存在、且与日志里 `prevPcbSha256` 相符**时，从备份恢复 PCB，而不是把它当无用文件删掉。
- **验证**：先写测试 `crashDuringRollbackRestoresFromBackup` 复现——修复前 `recovered` 返回 `false`、`detail` 写「PCB 保持上一版本，未发现不一致」（而 PCB 实际不存在）；修复后 **16/16 通过**。
- **全量回归**：13 套 **93 项**全过；`run_all --port 18766 --rounds 5` → **6/6 套通过**（unit 93 / doc 0 问题 / smoke 24 / dynamic 15 / matrix 9/9 / stability 5 轮 fails=0）。导出矩阵 9/9 说明**正常导出路径不受影响**（没有日志时 recover 入口直接 return）。
- **文档同步**：项数 92 → 93 已按 `doc_audit` 报出的 2 处更新（`FINAL_ACCEPTANCE`、`TEST_PLAN`），并把验收文档里的「5 套证据」更正为「6 项证据」。

## 第 69 轮（2026-12-19，提交 `a819f73` / `15e1591`）

**继续追 F15（EPRJ-3）：修复失败时会把唯一可信的备份删掉；导出还会在未恢复的现场上继续动手。**

- **漏洞 1**：`recoverInterruptedExport` 在分支判完后**无条件** `QFile::remove(prevPath); QFile::remove(journalPath);`。若回滚写入失败（磁盘满、目标只读等，`repaired == false`），**唯一可信的旧 PCB 备份 `.prev` 与重试线索（日志）都被删掉**，工程停在「新 PCB + 旧清单」，再也无法自动恢复。
  - 修：加 `keepArtifacts` 标志——回滚/备份恢复/清理新 PCB 任一失败时**保留 `.prev` 与日志**，`detail` 里写明「可重试」。
- **漏洞 2**：`exportProject` 调 `recoverInterruptedExport(projectDir, nullptr)` 后**既不检查返回值、也不查日志是否还在**，直接继续导出。它会读磁盘上那份不一致的新 PCB 当「上一版本」去备份，**覆盖掉可信的 `.prev`**；随后写 PCB 又失败时再把日志删掉。
  - 修：恢复调用后检查 `QFile::exists(journalPath)`；仍在则**拒绝开始导出**并提示「先解决磁盘空间/目录只读再重新导出；本次未改动任何文件」。
- **先复现再修**（两处都做了）：
  - `failedRollbackKeepsBackupAndJournal`：把 PCB 设只读让回滚必败 → 修复前 `.prev` 被删（FAIL）→ 修复后保留，且恢复权限后第二次恢复成功（17/17）；
  - `exportRefusesToStartWhenRecoveryFailed`：同上现场再调 `exportProject` → 修复前日志被删（FAIL）→ 修复后导出被拒、`.prev` 字节不变（18/18）。
- **回归**：13 套 **95 项**全过；`run_all` 6/6 套通过（unit 95 / doc 0 问题 / smoke 24 / dynamic 15 / matrix 9/9 / stability 5 轮 fails=0）。
- **文档同步**：`doc_audit` 两次拦下（93 → 94 → 95 的项数），`FINAL_ACCEPTANCE`/`TEST_PLAN` 已改到位，`eprj3_geometry` 15 → **18 项**。

## 第 70 轮（2026-12-19，提交 `0628994`）

- **EPRJ-4（修复）**：`recoverInterruptedExport` 对**损坏的日志**不安全。`fromJson(...).object()` 解析失败得到空对象 ⇒ 摘要全空 ⇒ 分支全否 ⇒ 落入末尾「无需回滚」⇒ **把 `.prev` 和日志一并删掉**，唯一可信的旧 PCB 备份被静默清掉，还报「未发现不一致」。
  - 修：解析失败（`isNull()` / 非对象）或 `newPcbSha256`/`newManifestSha256` 为空 → 判为「状态未知」，**保留 `.prev` 与日志**、返回 false，提示明确。配合第 69 轮的日志闸门，`exportProject` 会拒绝在未恢复的现场上开始新导出。
  - **先复现再修**：新增 `corruptJournalKeepsBackupAndJournal`（截断 JSON）——修复前 `.prev` 被删 FAIL，修复后 **19/19 通过**。
- **交付包重建**：第 68–70 轮改了生产代码后 `dist` 变 STALE（`f5ab0f8`）。已 `scripts/build-and-package.bat` 重打包并复核 `check-dist-freshness.bat` → `FRESH (all source changes up to 15e1591)`；EPRJ-4 提交后再打一次至新 HEAD。
- **全量回归**：13 套 **96 项**全过；`run_all` 除 doc 项数外全过（项数已更新 95→96，`eprj3_geometry` 18→19，`doc_audit` 现 0 问题）。

## 第 71 轮（2026-12-19，提交 `13c2f12`）

**EPRJ-5：导出自身在「清单提交失败」时的清理路径，与 EPRJ-3 同一类漏洞。**

- **漏洞**：`exportProject` 的 `failManifest` 调 `restorePreviousPcb()` 后**不论成功失败都** `QFile::remove(prevPath)`/`remove(journalPath)`。恢复本身也可能失败（磁盘满、权限变化——恰是清单写失败的同一原因）；此时磁盘停在「新 PCB + 旧清单」，而 `.prev` 与日志被删 ⇒ 永久不一致、不再自愈。
- **修复**：只有 `restored` 为真才清理产物；恢复失败时**保留 `.prev` 与日志**（下次 `exportProject` 开头会再跑 `recoverInterruptedExport` 重试回滚），错误文案改为「已保留备份与日志；请先解决磁盘/权限后重新导出」。
- **测试钩子**：新增 `PCBLG_TEST_FAIL_RESTORE_PCB`（仅显式设置时生效，模拟恢复写不进去）。
- **复现→修复→变异**：`manifestFailureKeepsBackupWhenRestoreFails`（清单路径改目录强制失败 + 钩子使恢复必败）修复前 `.prev` 被删 FAIL；修复后 **20/20**；把清理改回无条件 → 该用例 FAIL，改回 → PASS。
- **回归**：13 套 **97 项**全过；`run_all --port 18766 --rounds 5` doc 项数 96→97 更新后 0 问题，其余各套全过。
- 顺带确认：`pf.open/write/commit` 失败、journal 写失败这几条路径在 PCB 未被替换时清理 `.prev`/日志是安全的（旧状态一致）。

## 第 72 轮（2026-12-19，提交见下）

**生产代码不再改动。对第 68–71 轮 EPRJ-2~5 的恢复链改动做输出等价性与长稳复验。**

- **13 场景导出哈希**：当前 HEAD 重跑 `iso_one.py` → **13/13 与既有 `iso-final/patched` 快照逐文件一致** ⇒ 正常导出输出未变。
- **100 轮长稳**（`stability_run.py --rounds 100`）：`fails=0`；工作集 281.1 → **274.0 MiB**（无增长）、句柄 470 → 477；与第 60 轮一致。
- `README.md`：命令行/测试钩子表补 `PCBLG_TEST_FAIL_RESTORE_PCB=1`（故障注入：强制导出失败时的旧 PCB 恢复失败），「后两项」改「后三项」。
- `doc_audit` 仍 `未发现问题`（13 套 97 项）。

## 第 73 轮（2026-12-19）

**生产代码零改动。验收文档头部三处过时标记校准。**

- `FINAL_ACCEPTANCE.md`：标题「按第 61 轮复核更新，最新提交 `5579550`」→「按第 72 轮复核更新，最新提交 `2beda0a`」；基线行「（第 68 轮实测）」→「（第 72 轮实测）」；「`.eprj3` 结构校验 6 变体全 PASS（变异自检 5/5）」→「双轨校验：自写校验器变异自检 **8/8** + **官方 Schema 9 配置 0 error/0 warning**」；代码分支行 `最新 5579550` → `2beda0a`。
- 核实方式：实跑 `selftest_validate_eprj3.py`（先按约定定位项目目录 `eprj3-matrix/color_silk/color_silk`）→ 输出 `SELFTEST: 8/8`。
- `doc_audit.py --actual 13:97` → 未发现问题。

## 第 74 轮（2026-12-19）

**生产代码零改动。HEAD（`17daf76`）上完整复跑 `run_all`，确认上轮文档改动后没有漂移。**

- `run_all --port 18766 --rounds 5` → `TOTAL: 6/6 套通过`：unit 13 套 97 项 / doc 0 问题 / smoke 24:24 / dynamic FAILED=0 / matrix 9/9 / stability 5 轮 fails=0。
- **核实一处「疑似遗漏」**：`recoverInterruptedExport` 只在 `exportProject` 开头调用，应用自身没有「打开 .eprj3 工程」的读路径（该文件由 JLCEDA 打开），因此「下次导出时自愈」是设计而非缺口。

## 第 75 轮（2026-12-19，提交 `84d89d6`）

**生产代码零改动。修正风险登记表里与已关闭台账相矛盾的三条。**

- **R-04** 原写「未修复；临时规避」，而台账 AUD-06 早已是「已修复（第 5 轮分桶 + 第 15 轮包围盒）」→ 更正为已修复（64 区域 64ms / 256 区域 66ms，导出哈希不变）。
- **R-08** 原写「未修」，而台账 R4 是「已修复（第 2 轮；第 14 轮动态验证）」→ 更正为已修复 + 注入实测回落 CPU。
- **R-07** 原写「仓库无 CI/打包脚本」→ 更正：脚本已补（`build-and-package.bat`/`check-dist-freshness.bat`/`build-tests.bat`），**CI 仍未做**（本机无法验证，按「不提交未验证内容」）。
- `RISK_REGISTER.md` 全域 `grep 未修` 已为空。

## 第 76 轮（2026-12-19，提交 `6ad7104`）

**生产代码零改动。给四份「审计时点」报告加状态横幅，避免旧结论被当成现状。**

- `ALGORITHM_AUDIT.md`、`UI_UX_AUDIT.md`、`PCB_MANUFACTURING_AUDIT.md`、`ARCHITECTURE_REVIEW.md`：标题后加一行**状态提示（第 76 轮补）**——报告为审计时点结论，文中「未修复 / 未修」只代表当时；最终处置以 `BUG_AUDIT.md` 台账为准（现仅 R5 为已知不修）。
- 诱因：这四份里仍写着「未修：自适应网点…」「未修：偶数线宽…」等，而对应条目早已在台账里关闭，读者单看会误判。

## 第 77 轮（2026-12-19）

**生产代码零改动。在最终 HEAD 复验 CPU/GPU 一致性。**

- 13 场景 × 2 后端（`parity_one.py`，每场景独立进程）→ **13/13 场景 5 文件哈希逐字节相同**；`app_state.render.active` 实测 CPU 组 `cpu`、GPU 组 `gpu`（强制生效）。

## 第 78 轮（2026-12-19，提交 `429ef28`）

**生产代码零改动。给 `docs/AI_AUDIT/` 补了一份索引 `README.md`（15 → 16 份）。**

- 索引按「怎么写」分三类：**当前状态**（以这些为准）/ **只增不改的记录** / **时点审计快照**（文中「未修」只代表当时），并列出每份文件的用途。
- 列了当前关键数字（复核于第 77 轮）、**仍未验证**的三项（HASL/OSP 实板、JLCEDA 打开、多屏）与工具入口。
- `FINAL_ACCEPTANCE` 里「`docs/AI_AUDIT/` 15 份」→ 16 份（含 `README.md` 索引）；顺带把「本机进度日志 T1–T62」这类会过时的编号改成不带编号的说法。
- `doc_audit` → 未发现问题。

## 第 79 轮（2026-12-19，提交 `1df1606`）

**生产代码零改动。给剩下三份时点快照补上统一的「状态提示」横幅，使快照类文档保持一致。**

- 第 76 轮给 `ALGORITHM_AUDIT`、`UI_UX_AUDIT`、`PCB_MANUFACTURING_AUDIT`、`ARCHITECTURE_REVIEW` 加了横幅；`README.md` 索引又把 `FUNCTION_INVENTORY`、`PROJECT_OVERVIEW`、`PERFORMANCE_BASELINE` 列为时点快照，但这三份还没横幅。
- 现在补齐：`FUNCTION_INVENTORY`（仍写「MCP（12 工具）」，现为 14）、`PROJECT_OVERVIEW`、`PERFORMANCE_BASELINE`。
- `doc_audit` → 未发现问题。

## 第 80 轮（2026-12-19）

**生产代码零改动。无新发现；在 HEAD（`2dcca06`）上做一次轻量复核。**

- `run_all --skip smoke,dynamic,matrix,stability` → `PASS unit: 13 套 97 项，失败 0`、`PASS doc: exit=0 DOC_AUDIT: 未发现问题`、`TOTAL: 2/2 套通过`。
- 审计范围统计：自 v1.8.0（`5dc6567`）起 **168 个提交**，**83 个文件**，+9276 / −410 行。
- 被忽略的产物目录体积（build-v180 408 MiB / dist 87 MiB / eprj3-matrix 21 MiB 等）属构建与测试产出，未动。

## 第 81 轮（2026-12-19）

**生产代码零改动。对 MCP 服务做了一次随机畸形输入 fuzz。**

- 300 次随机 `tools/call`（14 工具 × 随机错误类型 arguments）+ 5 个原始畸形报文 → **305/305 得到合法 JSON-RPC 响应（bad=0）**；`/health` 200、`app_state` 正常、进程存活。
- 脚本在 scratch（`mcp_fuzz.py`，seed 1234），一次性验证，未入仓。

## 第 82 轮（2026-12-19）

**生产代码零改动。`.pcblg` 加载器随机文件 fuzz。**

- 82 个畸形工程（60 随机字节 / 14 截断合法工程 / 8 位翻转）→ **82/82 干净拒绝，无 rpc_error，无崩溃**；目录/不存在/空串路径也一样。
- 之后 `/health` 200、`app_state` 正常。

## 第 83 轮（2026-12-19，提交 `559fe04`）

**顺手修了一处自动化报错文案：`project_open` 把「不是普通文件」说成「不存在」。**

- 起因：`.pcblg` 加载器 fuzz 时传了目录路径，返回 `Input file does not exist` —— 目录明明存在，排查会走偏。
- 改：`mainwindowautomation.cpp` 的 `project_open` 分三种——空串 → `Input path is empty`；不存在 → `Input file does not exist`；存在但不是普通文件 → `Input path is not a regular file`。原「不存在」文案保留，不破坏既有调用方。
- 实测：目录 → `Input path is not a regular file`；缺失 → `Input file does not exist`；空串 → `Input path is empty`。
- 回归：`run_all` **6/6 套通过**（unit 97 / doc / smoke 24 / dynamic 15 / matrix 9/9 / stability）。

## 第 83 轮（2026-12-19）

**生产代码零改动。`ui_act` 随机操作 fuzz。**

- 250 次随机 `ui_act`（87 个可操作控件随机 action/value 200 次 + 非法 id/action 50 次）→ **transport 错误 0、rpc_error 0**；69 成功、181 带明确原因被拒。
- fuzz 后 `/health` 200、`app_state` 正常，`project_open` + `layers_export` 仍成功。

## 第 84 轮（2026-12-19，提交 `e491948`）

**数值边界 fuzz 发现 `preview_pointer` 的 3D 分支缺少 `click`（schema 里有、2D 也有）。**

- fuzz：对 preview_zoom / preview_screenshot / preview_pointer / lighting3d_set / tutorial_control / preview_state 传极端数值 64 次 → transport 0、rpc_error 0；28 成功、36 带原因被拒。
- 修：`mainwindowautomation.cpp` 3D 分支补 `click` = press + release。
- 实测：3D `move/press/release/click` 全 `ok:true`；`bogus` → `Unknown pointer phase`；越界 → `Pointer is outside 3D viewport`。
- 回归：`run_all` **6/6 套通过**。

## 第 85 轮（2026-12-19，提交 `84d8135`）

**生产代码零改动。枚举值与实现对齐复查：发现 `preview_state` 的 Bottom_* 视图是上下文相关（设计如此），补 README 说明。**

- 逐枚举探测：`preview_state` 8 个 view 中 `Bottom_Copper`/`Bottom_Silk` 在正面返回 `Unknown preview`；切到**双面背面编辑**（`ui_act previewSideBack`）后这两个变为 `ok`，而 `Top_Copper` 变为 `Unknown preview` ⇒ 属上下文相关（正面映射 Top_*，双面背面映射 Bottom_*），非缺陷。
- `README.md` 补一段：`view` 取值随模式与面别，列清两面各自可用名字。
- `doc_audit` → 未发现问题。

## 第 86 轮（2026-12-19，提交 `2db6083`）

**枚举参数对齐检查续：`preview_pointer` 3D 分支的 `button` 不做校验（bogus → 静默当 left）。**

- 修复：3D 分支补「未知 button → `Unknown button`」，与 2D 分支一致。
- 实测：3D `bogus`/空串 → `Unknown button`；`left/middle/right` ok；缺省 `click` ok。
- 回归：`run_all` **6/6 套通过**。

## 第 87 轮（2026-12-19，提交 `fb76607`）

**枚举参数对齐检查收尾：`project_open` 对 `artMode`/`silkMode` 未知枚举值静默忽略。**

- 修复前：`artMode="bogus"` / `silkMode="bogus"` → `ok:true`（调用方以为生效了）。
- 修复：加枚举校验，未知值返回 `Unknown silkMode (expected normal or color)` / `Unknown artMode (expected backlit or double_sided)`。
- 实测：`bogus` → false；`backlit`/`normal`/`color`/`double_sided` → true。
- 同轮核对：`tutorial_control` 5 个 action 全 ok、bogus → 正确报错；`ui_act` 7 个 action 均有实现。
- 回归：`run_all` **6/6 套通过**。

## 第 88 轮（2026-12-19）

**生产代码零改动。路径错误健壮性探测 + 一次自己的探测事故并清理。**

- `layers_export` 目录=已存在文件 → `Cannot create output directory`；空串 → 报错。`project_save` 空串/非 `.pcblg`/父目录不存在 → 均安全报错。
- ⚠ 探测中把 `Z:` 当作「不存在盘符」，实际它是映射网络盘 `\\DESKTOP-5G121L4\Backups` → 导出在那里建了 `Z:\no_such_dir\x`（5 PNG）。**已删除该目录树（5 文件、2 目录）并核实不存在**。

## 第 89 轮（2026-12-19）

**生产代码零改动。在 HEAD（`4732ba4`）做收尾全量确认。**

- `run_all --port 18766 --rounds 5` → **6/6 套通过**（unit 13 套 97 项 / doc / smoke 24 / dynamic 15 / matrix 9/9 / stability fails=0）。
- 本轮起把第 82–88 轮的 MCP 健壮性小修当作已收尾：`project_open` 三类错误文案（`559fe04`）、3D `preview_pointer` 支持 `click`（`e491948`）、3D `button` 校验（`2db6083`）、`project_open` 的 `artMode`/`silkMode` 枚举校验（`fb76607`）。

## 第 90 轮（2026-12-19）

**生产代码零改动。把「中英文切换」从代码确认升为动态已验证。**

- `ui_act langEn` → 控件名变英文（`核心参数控制` → `Core Parameters` 等）；`ui_act langZhCN` 切回后控件名与切换前逐项相同。
- `FUNCTION_INVENTORY` 该行由「代码确认 / 未运行验证」改为「已验证（第 90 轮动态）」。

## 第 91 轮（2026-12-19）

**生产代码零改动。把「新手教程」从代码确认升为动态已验证。**

- 教程卡片控件可见（`tutorialScale`/`tutorialChapters`/`tutorialClose` 等）；`start_basic` 后 `goto 1/2/3` 的 `stepId` 依次 `import_mode`/`preview_tools`/`mask_finish`；`resize_window`/`set_scale` 生效；bogus action 正确报错。

## 第 92 轮（2026-12-19）

**生产代码零改动。把「界面缩放 75%–150%」从代码确认升为动态已验证。**

- 7 档动作互斥勾选正常；125% 与 100% 的图层导出哈希**逐字节相同**；设为 125% 重启后仍为 125%（持久化），已恢复 100%。

## 第 93 轮（2026-12-19）

**生产代码零改动。区域撤销/重做由「代码确认」升为「动态已验证」。**

- 链路：自动分区 → 区域 4 → 撤销 → 区域 0（撤销禁用/重做启用）→ 重做 → 区域 4。按钮启用态与 `undoCount/redoCount` 语义一致。
- `FUNCTION_INVENTORY` 的「撤销重做」与「区域选区」两行相应更新（后者标为部分验证：仅自动分区）。

## 第 94 轮（2026-12-19，提交 `3c9c5ec`）

**TEMP-1：`temp/<PID>` 残留从不回收（本机 305 MiB）。**

- 发现：`build-v180/release/temp/` 有 485 个目录 / 1005 文件 / 305.4 MiB；正常退出会清理，残留全部来自崩溃/强杀/断电。
- 修：启动时回收 owner 已死的 PID 目录（只认纯数字名、跳过自身、`OpenProcess` 判活，能打开的一律保留）。
- 验证：启动 484→9 目录、305.4→4.9 MiB；伪造死 PID 目录 REMOVED、活 PID 目录 KEPT；`run_all` 6/6。

## 第 95 轮（2026-12-19）

**生产代码零改动。把「实时图片联动」从代码确认升为动态已验证。**

- 覆盖 `temp/<PID>/source.png` 为 512×512 图 → 0.6–1.2 s 内自动重载，`app_state.sourceSize` 1083×1160 → 512×512。
- 非图片写入的 `QMessageBox::warning` 分支未测（模态框会阻塞自动化）。

## 第 96 轮（2026-12-19）

**生产代码零改动。`FUNCTION_INVENTORY` 的「DXF/透明 PNG 板框导入」行与台账对账更正。**

- 原写「…等问题，未修」，实际 F03/F08/F12/F14 均已修复；改为**部分验证（单测）**并列出 4+7+5 项单测（本轮实跑确认全过）；GUI 对话框图形交互仍未验证。

## 第 97 轮（2026-12-19）

**生产代码零改动。`FUNCTION_INVENTORY` 再对账两行（均写「未改」但台账已关闭）。**

- 细碎小点清除 → 已验证（单测）：CORE-14 第 46 轮修复（20 万例 35→0），位序统一走 `lutIndexForState()`，有跨模块不变式测试。
- 网孔灰度丝印 → 已验证（单测+性能）：AUD-06 256 区域 524→66ms、CORE-10 四档 -68%~-93%，`adaptive_halftone_tests` 9 项全过（本轮实跑）。

## 第 98 轮（2026-12-19）

**生产代码零改动。`FUNCTION_INVENTORY` 的「光照模拟/叠加」行对账（原写「未改」，实为 LED-F3/F6/F7 已修）。**

## 第 99 轮（2026-12-19，提交 `76b4dbe`）

**生产代码零改动。修正 `FINAL_ACCEPTANCE` 第 4 节「真实剩余事项」里两处过时陈述。**

- 原第 3 条把「3D 预览观感目视」列为**需用户完成**，而同文档开头已写明它**已于第 47 轮完成**（真实 GPU 四档工艺 + LED 背光逐张目视，量化 R−B −11.4→+7.9）。已改为只保留「多显示器跨屏」，并把 3D 已完成的事实写进括号。
- 第 1 条写「6 变体 PASS、变异自检 5/5」，实测为**自写校验器 selftest 8/8 + 官方 Schema 9 配置 0 error/0 warning**，已更正。

## 第 100 轮（2026-12-19，提交见下）

**补一条 AUD-03 的单元回归（P1 级修复此前只有场景哈希证据，没有语义级守卫）。**

- 新增 `AdaptiveHalftoneTests::haslRejectsSaturatedBlueAsMetal`：断言喷锡（HASL）下
  - 高饱和蓝阻焊 `#003296` / 紫阻焊 `#1A001F` / 高饱和青 `#00C8D2` → **非金属**；
  - 低饱和亮银灰 `#C0C4C8` → **金属**；`value` 低于阈值的暗灰 `#303030` → 非金属；
  - 边界：`goldThresh<0` 强制全金属、`NoMetalThreshold` 全禁用；
  - 沉金分支不受误伤：饱和金黄 `#D4A017` 仍判金属。
- **变异自检**：把 HASL 判据退回旧实现 `s<40 || (h>160 && h<260)` → 该用例立刻失败（正是 AUD-03 的症状）；恢复后 10/10 通过。
- 过程中我自己错了一次：最初把 `#404244`（value=68）当「暗灰」，但它高于阈值 60，按设计就是金属——失败信息点出来后改成 `#303030`（value=48）并加了 `value<gold` 前置断言。
- 单测 **97 → 98 项**；`doc_audit` 抓出 3 处「13 套 97 项」，已同步为 98（`FINAL_ACCEPTANCE`/`README`/`TEST_PLAN`）。
- **又踩了两套构建树的坑**：临时目录的 `build_tests.bat` 产出在短名目录（`build-tests/autohalf/`），我却跑了仓库脚本的旧全名二进制，导致「新用例没执行」。改用 `scripts/build-tests.bat` 后正常——后续一律用仓库脚本。

## 第 101 轮（2026-12-19，提交见下）

**修掉我自己那个新鲜度检查器的假警报：测试改动被当成「源码改动」。**

- 起因：加了单元测试（`tests/tst_adaptive_halftone.cpp`）后，`check-dist-freshness.bat` 报 `STALE: dist predates source change 46ff414`。但测试文件**不进安装包**，改测试不可能让二进制过期。
- 修：计算「最后一次源码提交」时排除 `tests/*`：`git log -1 -- "*.cpp" "*.h" ":(exclude)tests/*"`。
- 验证：①只有测试改动 → **FRESH**；②临时给 `eprj3exporter.cpp` 加一行注释并提交 → **STALE**（区分能力仍在，随后已 `git reset --hard` 撤销探针并核对文件 LF 归一化后一致）；③恢复后再查 → FRESH。
- 过程中的弯路：`git reset --hard HEAD~1` 把未提交的脚本修改一起回滚了（提示 "nothing to commit"），已重新应用并再测。

## 第 104 轮（2026-12-19）

**R6：MCP 空闲超时落地；LED-F5 台账纠正 + 门控测试。**

- `mcpserver`：新增 30s 空闲清扫（只清「不在处理中且缓冲区空」的连接），实测静默连接 30.6s 被关闭、30 连接全部回收、句柄 496→445。
- `LED-F5`：源码已有 `normalizeMask`（原台账「未改」过时）→ 改判已修复；新增 `masksActuallyGateTheLight` 断言门控语义，`led_composite_mask_tests` 5 → **6 项**。
- 如实记录局限：均匀遮罩无法区分「做了缩放」与「越界读同值像素」，变异验证显示删掉 `normalizeMask` 该用例仍通过。

## 第 105 轮（2026-12-19）

**生产代码零改动。把「边缘增强 / Canny 描边 / 高斯预滤波」三项从代码确认升为动态已验证。**

- 基线为默认导出 5 个 PNG 哈希，逐项切换后比对：`edgeStroke` ≠ 基线；`edgeEnhance` ≠ 基线且 ≠ 描边；Canny 强阈值 120 / 弱阈值 40 各自改变导出。
- 高斯预滤波默认 `enabled=true, sigma=1.1`（无 UI 控件，走 `experimental`）：`sigma` 改 0.3 / 5.0 均改变导出；改 **0 被工程校验拒绝**。

## 第 106 轮（2026-12-19）

**新发现并修复 REGION-ID：自动分区创建的区域 id 全部相同。**

- 症状：4 个「自动区域」的 `app_state.regionEdges[].id` 全是 **1**。
- 根因：`nextId()` 只查 `m_regions.items` 的已用 id，而循环里的新区域先进局部 `fresh`、未入 `items`，于是每次都算回同一个 id。
- 影响：`Model::owners()` 用 `r.id` 写像素归属 ⇒ 4 个区域在渲染里是同一个，区域级参数（`overrideGlobal` 等）会同时命中全部自动区域。
- 修法：循环内维护 `usedIds` 记账。验证：`[1,1,1,1]` → `[1,2,3,4]`。
- 回归锁定：`smoke_matrix.py` 加断言「3a2 区域 id 唯一」（冒烟 **24 → 25 项**）；变异自检把分配改回旧写法 → 断言失败（24/25）。

## 第 107 轮（2026-12-19）

**REGION-PARAM：区域参数控件在未选中区域时「静默无效」，改为显式禁用。**

- 现象：`ui_act set local_goldThresh` 返回 `ok:true` 但导出不变。
- 根因：`refreshRegionUI` 只 `setVisible(false)`，而 `ui_act` 对折叠分组内控件有 hiddenToggle 例外 ⇒ 调用被放行，设置器里 `selected==nullptr` 直接 return。
- 修法：同时 `setEnabled(selected != nullptr)` → 现在返回 `Control is disabled`。
- 同时确认**区域参数本身是生效的**：选中区域后 `local_goldThresh` 设 0/200 都改变导出（补上了上一轮遗留的疑问）。

## 第 109 轮（2026-12-19）

**生产代码零改动。颜色三条链路（持久化 / 阻焊色 / 彩色丝印）由「代码确认」升为动态已验证。**

- 颜色持久化：改沉金色 → 合成图变化 → **重启后仍保持** → 重置可复原。
- 阻焊色：四色切换合成图哈希四次全不同；澄清「导出不变」是预期（导出层为二值，颜色只进合成图）。
- 彩色丝印：切彩色后导出新增 `_Color.png`，其余四层哈希不变。
- 记录踩坑：`preview_screenshot` 的 `view` 只接受 `composite` 或层名，`2d` 会报 `Unknown preview`。

## 第 110 轮（2026-12-19）

**生产代码零改动。区域选区 6 种工具全部动态验证（此前标「部分验证」，只测了自动分区）。**

- 用 `preview_pointer` 在 2D 预览真拖拽：矩形/套索/画笔/魔棒/智能套索各创建 1 个区域，区域数 0→1→2→3→4→5；自动分区另测 0→4。
- 顺带确认手绘区域 id 唯一（`[1..5]`）、多区域导出正常、撤销有效。

## 第 110 轮（续，2026-12-19）

**LED 手动布灯由「代码确认」升为动态已验证。**

- 预览区左键两点布灯：`leds.count` 0→1→2。
- 发现灯泡开关 `check_lightEnable` 是**隐藏控件**，实际由「灯光/显示/布灯」分组展开状态控制；展开后 `enabled` false→true，合成图哈希变化。

## 第 111 轮（2026-12-19）

**铜层像素分类由「代码确认」升为动态已验证。**

- 语义断言（导出层 `_Inverted`，白=无）：`goldThreshold` -1 → 铜层 0.0% 白（整片铜）；360 → 98.1%；默认 45 → 96.5%。
- 记录一处自我纠错：最初误以为「-1 应全白」，忽略了 `_Inverted` 语义，复核后与设计一致。

## 第 111 轮（续，2026-12-19）

**嘉立创联动：验证了「未安装客户端」的降级路径（真实下单链路客观受限未测）。**

- 未安装时对话框正确提示「未探测到嘉立创 EDA 专业版客户端…」，一键下单按钮隐藏、点击返回 `Control is hidden`，无崩溃。
- 明确标注：安装后的 CLI 调用与下单跳转**未验证**。

## 第 112 轮（2026-12-19）

**给「手绘选区」与「手动布灯」补上自动化回归（此前只有我手工验过一次，无守卫）。**

- `smoke_matrix.py` 新增 6 项断言（冒烟 25 → **31 项**）：
  - `2b1` 两次点击布一条灯条（`app_state.leds.count` +1）
  - `2b2` 展开「灯光/显示/布灯」分组后 `leds.enabled` 为 true
  - `2b3` 有灯条时仍能导出
  - `3d1` 用 `preview_pointer` 拖矩形真实创建区域
  - `3d2` 手绘区域 id 唯一
  - `3d3` 手绘区域下仍能导出
- 过程中踩到两个**只有写成自动化才暴露**的坑（已写进注释）：
  1. **布灯必须先于区域编辑**：`handleRegionEvent` 在事件过滤器里排在布灯分支之前，区域编辑一开，左键就被选区逻辑吃掉，`leds.count` 恒为 0。
  2. **双面模式不布灯**：`isDoubleSidedMode()` 时布灯分支直接 return；冒烟第 1 段进过双面，故 2b 段需显式 `artMode="backlit"` 切回单面。
- 另确认：区域编辑开关 `m_regionEnabled`（`QCheckBox_3`）是**隐藏控件**，由 `groupRegions` 展开状态驱动。

## 第 113 轮（2026-12-19）

**撤销重做 / 语言切换 / 界面缩放 / 颜色对话框补上自动化回归（冒烟 31 → 37 项）。**

- `10a` 分区后撤销按钮可用、重做不可用；`10b` 撤销后区域清空且按钮翻转；`10c` 重做后区域恢复。
- `10d` 语言切换：`QLabel_1` 中文→英文→切回与原文一致。
- `10e` 界面缩放 125% 与 100% 的导出哈希**完全一致**（缩放只影响 UI，不影响渲染）。
- `10f` 颜色对话框可开可关。
- 过程中修掉一个**测试自身的时序缺陷**：撤销会触发异步重算，`ui_act` 返回时区域数还没变，直接读会拿到旧值 ⇒ 改为轮询等状态真正变化。

## 第 114 轮（2026-12-19）

**补上「.pcblg 往返是否保住用户的手工工作」这一数据丢失风险点的回归（冒烟 37 → 39 项）。**

- 既有 `6a-6c` 只验了保存/重开/尺寸；**没有验区域和灯条是否回来**。
- 先手工确认：带 1 灯条 + 1 手绘区域保存后重开，`leds.count` 与 `regionEdges` 均恢复；再打开工程导出与首次**逐文件哈希相同**，且与不带这些状态的纯图导出**不同** ⇒ 状态确实入了盘并参与渲染。
- 固化为：
  - `6d` 工程往返保留灯条与区域（同时校验保存/重开成功、数量一致、区域数 ≥1）
  - `6e` 工程往返后导出**逐文件哈希一致**

## 第 115 轮（2026-12-19）

**run_all 新增第 7 套「dist 冒烟」：在剥离 Qt 的 PATH 下验打包产物。**

- **发现的覆盖缺口**：`find_exe()` 只在 `build-*/` 下找 exe ⇒ **所有应用级测试跑的都是开发构建**，而用户拿到的是 `dist/`。打包漏 DLL、windeployqt 少带插件时，`run_all` 照样全绿。
- 新增 `dist_smoke()`：剥掉 PATH 里任何含 `qt` 的项 → 启动 `dist/PCB_lightgraph.exe` → 等 health → 载图 → 导出 → 校验 ≥4 个 PNG。
- **变异自检**：把 `dist/Qt6Core.dll` 移走 → 该套**立刻 FAIL**（`在剥离 Qt 的 PATH 下无法启动`）；恢复后 PASS。
- 结果：`run_all` **6/6 → 7/7 套通过**。

## 第 116 轮（2026-12-19）

**dist 套件升级：不只验「能启动」，还要验「渲染结果与开发构建逐字节一致」。**

- 先手工确认：dev 与 dist 各导一次，**5/5 文件哈希相同**。
- 固化为 `dist_smoke()` 内的对比步骤：dist 在剥离 Qt 的 PATH 下导出 → 再启一个开发构建导出 → 逐文件比 sha256，不一致即 FAIL 并列出差异文件。
- **变异自检**：把 dist 侧哈希故意翻转一位 → `FAIL dist: 与开发构建导出不一致 1/5`；恢复后 PASS。
- 意义：以前只能证明「打包产物能跑」，现在能证明「打包产物渲染的东西和我验过的是同一个」。

## 第 117 轮（2026-12-19）

**新增总账文档 `AUDIT_SUMMARY.md`（用户要求「改了什么/优化了什么/修了什么」落成文档）。**

- 现状：16 份文档按主题分散（`BUG_AUDIT` 40 KB、`CHANGELOG` 117 KB、`VERIFICATION_REPORT` 60 KB），看全貌要翻十几份。
- 新文档一页给出：账目总览 → 修复（P1/P2/P3/后续发现，按严重度列表）→ 优化（实测前后对比 + 被否决的尝试）→ 新增工程能力 → 未做什么及原因 → 验证证据 → 方法论 → 文档索引。
- **写作时纠正了自己三处口误**（都有原文可核）：
  1. 台账写成「60 条」——按 ID 去重实为 **68 个唯一 ID**（已修 64 / 部分 1 / 定案不修 2 / 未修 1）；同一 ID 在「新发现」与「已修」两节重复出现是原因。
  2. 「单测从 0」——基线 `5dc6567` 已有 1 套（`progressive_rendering`），改为「1 套 → 13 套」。
  3. EdgeSmoother 内存写成「521→407 MB」——原始记录是 521,400 KB → 406,648 KB（−21.1%），改为精确值。
- 已在 `README.md` 索引中挂到「当前状态」类首位。

## 第 118 轮（2026-12-19）

**新增 `AUDIT_REPORT.md`（叙事版报告，给外部读者看）。**

- 用户要求「总结成一份给别人看的报告，像正文那样」。此前 `AUDIT_SUMMARY.md` 是表格式总账；这份用连续段落写成：缘起 → 先止血（P1）→ 让画面说真话（P2）→ 快了多少省了多少 → 护栏（测试与工程能力）→ 途中挖出的新问题 → 没做完的 → 结论。
- 数字全部取自已核实记录（68 个唯一 ID、64 修 / 1 部分 / 2 不修 / 1 未修；单测 13 套 99 项；`run_all` 7/7；性能与内存前后实测）。
- 已在 `README.md` 索引挂到 `AUDIT_SUMMARY.md` 之后。

## 第 119 轮（2026-12-19）

**把上一轮的叙事版报告改写成 PR 正文 `PR_BODY.md`（用户澄清：要的是 PR 正文，不是 RP 散文）。**

- 上一轮我误解成「叙事散文」，写成了 `AUDIT_REPORT.md`；用户纠正后 `git mv` 改名为 `PR_BODY.md` 并重写内容。
- 新内容是标准 Pull Request 变更说明：概述 → 修了什么（P1 / P2 / P3 / 验证中新发现，按 ID 列）→ 优化了什么（实测前后表 + 被回退的假优化）→ 新增的工程能力 → 验证 → 备注。
- `README.md` 索引与 `项目当前状态.md` 的引用同步改名。
