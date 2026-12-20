# FUNCTION_INVENTORY — 功能清单与验证状态

> **状态提示（第 79 轮补）**：本报告是审计时点的记录，文中状态/数字只代表**当时**（后续已有多轮修复与优化）。
> 现行状态与最终处置以 `BUG_AUDIT.md` 台账、`FINAL_ACCEPTANCE.md` 与 `README.md` 索引为准。


状态定义：
- **已验证**：本次实际运行程序/自动化测试走过执行路径并得到预期结果。
- **代码确认**：只读源码确认入口与实现存在，本次未做端到端运行验证。
- **部分验证**：只验证了其中一条路径或部分条件。
- **已知缺陷**：功能存在但有本次审计确认的缺陷（见 BUG_AUDIT）。

| 功能 | 入口/实现 | 本次状态 | 说明 |
|---|---|---|---|
| 图片导入（PNG/JPG/BMP/GIF/WebP） | `loadImageFromPath`、`QImageReader` 文件头探测 | 已验证（PNG） | 256/512/1024/2048/3968 合成 PNG 通过 MCP 导入；超过 1600 万像素会自动缩放并弹模态提示，导致 MCP 调用阻塞（见 BUG） |
| 自动分层（铜/阻焊/丝印/背透光） | `ImageProcessor::buildBaseLayers` CPU/GPU | 已验证（间接） | 导出 4 层 + LED 参考图共 5 文件；基线/修复版导出哈希一致 |
| 铜层像素分类 | `buildBaseLayers`、`isMetal`、`isTrans` 等 | **已验证（第 111 轮动态）** | 语义断言（导出层为 `_Inverted`，白=无该层）：`goldThreshold` 拖到 **-1（整片按金属）** → 铜层白色占比 **0.0%**（全黑=整片铜）；拖到 **360（禁用金属）** → **98.1%**（几乎全白=无铜）；默认 45 → **96.5%**。AUD-03 的 HASL 判定另有单测 `haslRejectsSaturatedBlueAsMetal`。 |
| 阻焊层颜色/反色 | `getSolderMaskColor`、`isWhiteMask`、`buildBaseLayers` | **已验证（第 109 轮动态）** | 蓝/黑/绿/白四色分别切换，**2D 合成图哈希四次全不同**；白色档丝印自动转深灰（`getSilkColor`）。注：导出的 5 个 PNG 是**二值层**，阻焊色不进导出（仅白色因换丝印色而影响），此前误判为"无差异" |
| 丝印层/彩色丝印 | `buildBaseLayers`、`generateLayers` | **已验证（第 109 轮动态）** | `silkMode` 切到彩色后导出**新增 `顶层丝印层(Top_Silk)_ENIG_Color.png`**，其余 4 个哈希不变 ⇒ 彩色丝印走独立输出文件 |
| 背透光层 | `imgBottom`、`Bottom_Mask` 导出 | 已验证（文件产出） | 导出 `底层阻焊层(Bottom_Mask)` |
| 边缘增强（拉普拉斯） | `EdgeSharpener::buildLaplacianMask` | **已验证（第 105 轮动态）** | 切到「增强」模式后导出与「描边」模式**逐文件不同**、与基线也不同 ⇒ 该路径确实生效；Canny 强阈值 120、弱阈值 40 分别改变导出 |
| Canny 描边 | `EdgeSharpener::buildCannyMask` | **已验证（第 105 轮动态）** | `edgeStroke` 模式导出 ≠ 基线；`edgeStrongThreshold`=120、`edgeWeakThreshold`=40 各自改变导出（滞后连接按阈值生效） |
| 高斯预滤波 | `applyGaussianBlur` | **已验证（第 105 轮动态）** | 默认 `enabled=true, sigma=1.1`（无 UI 控件，走 `experimental`）；改 `edgePrefilterSigma` 为 **0.3 / 5.0** 后导出均变化；**`sigma=0` 被工程校验拒绝**（`Unable to load project`） |
| 曲线边缘 | `EdgeSmoother::apply/applyMasked` | 已验证（单测） | 修复实心块永不圆角的 P1；新增 2 个回归用例 |
| 细碎小点清除 | `SpeckFilter::apply`、`lut16` | **已验证（单测）** | CORE-14 **已修复（第 46 轮）**：合成回填改用 `lut16`（穷举 20 万随机掩码，35 → 0 例不一致）；CORE-14 相关位序由 `SpeckFilter::lutIndexForState()` 统一，并有**跨模块不变式测试**（`tst_adaptive_halftone.cpp:254/262`）。 |
| 网孔灰度丝印（全局/区域） | `ImageProcessor::applyHalftone`、GPU 着色器 | **已验证（单测 + 性能实测）** | AUD-06 **已修复（第 5 轮分桶 + 第 15 轮包围盒）**：256 区域 524→**66ms**（-87%），区域数 ×4 耗时 ×1.03；CORE-10 记忆化后 `processImage` 四档 -68%~-93%；`adaptive_halftone_tests` **9 项**全过。 |
| 区域选区（矩形/套索/画笔/魔棒/智能套索/自动分区） | `regionselection.cpp`、`mainwindowregions.cpp` | **已验证（第 110 轮动态，6/6）** | 用 `preview_pointer`（press/move/release）在 2D 预览上真拖拽：**矩形**、**套索**、**画笔**、**魔棒**（单击）、**智能套索**各创建 1 个区域（`autoCreated=false`），区域数 0→1→2→3→4→5 逐级递增；**自动分区**另测（`autoCreated=true`）。手绘区域 id `[1..5]` 唯一；5 区域同时存在时导出成功；`撤销` 后回到 4 个。 |
| 局部调参/区域覆盖 | `regionmodel.cpp`、`Regions::RenderContext` | **已验证（第 107 轮动态）** | 展开 `regionalControls` 并选中区域后，`local_goldThresh` 设 **0 / 200** 两次都改变导出哈希 ⇒ 区域参数确实覆盖全局；修复 GPU 局部 BareMin/BareMax 未规范化仍有效。**同时修了 REGION-ID（区域 id 全为 1）与 REGION-PARAM（未选中时静默无效）**。 |
| 撤销重做 | `mainwindowregions.cpp`、`regionmodel.cpp` | **已验证（第 93 轮动态）** | 自动分区得 4 区域 → `撤销`(QPushButton_7) 后 0 区域、按钮启用态翻转（撤销→禁用 / 重做→启用）→ `重做`(QPushButton_8) 后回到 4 区域。50 步上限（`regionmodel.cpp:102`）仍为代码确认 |
| LED 自动布灯 | `LEDLayoutEngine::autoSuggestLEDs` | 已验证（单测） | 修复异形板框忽略、遮罩尺寸失配、穿孔、稳定排序；新增 3 用例 |
| LED 手动布灯 | 主窗口交互（预览区左键两点布灯） | **已验证（第 110 轮动态）** | 在 2D 预览左键点两点 → `app_state.leds.count` 0→1→2（`count` 与 `m_ledStrips.size()` 一致）；展开「灯光/显示/布灯」分组后 `enabled` false→true，合成图哈希变化 ⇒ 灯条参与渲染。注意：`check_lightEnable` 不显示，由分组展开状态控制（折叠=关闭） |
| 光照模拟/叠加 | `renderCompositeWithLEDs`、`generateLEDPreviewImage` | **部分验证（单测 + 实测）** | LED-F3 主要方向**已修**（第 28 轮：4 张全帧 float 缓冲收窄到「灯条包围矩形并集」、下标改 `size_t`；2000×1500 峰值 109.8→**74.8 MB**、耗时 11→**1 ms**）；LED-F6/F7 已修（第 27/42 轮）；残余 API 尺寸契约问题仍见 BUG_AUDIT。`led_layout_tests`/`led_composite_mask_tests` 各 5 项。 |
| 工程保存 `.pcblg` | `saveProjectToBlg` | 已验证 | 256 合成图保存 976 B ZIP；基准 512–3968 全部保存成功 |
| 工程加载 `.pcblg` | `importProjectFromBlg` | 已验证（修复版） | 修复版 4 档全部读回成功；**基线版在 Windows PowerShell 5.1 下全部失败**（Expand-Archive MethodCountCouldNotFindBest） |
| 图纸导出 | `exportAllLayersToDirectory` | 已验证 | 4 档均导出 5 文件；默认 ENIG 配置下与基线 SHA-256 完全一致 |
| 表面工艺 ENIG/HASL/OSP | `isMetal`、`currentSurfaceFinishKey`、导出命名 | 部分验证 | 导出 ENIG 命名已实测；HASL 误判已改代码，未做逐像素运行对比 |
| 颜色设置持久化 | `ImageProcessor::setCustom*`、`QSettings` | **已验证（第 109 轮动态）** | 经取色器把沉金色由 `#F0D98C` 改为 `#8CCFF0` → 合成图哈希变化；**杀进程重启后色块仍为 `#8CCFF0`**（`QSettings colors/*`）；点「重置」回到 `#F0D98C`。重置设置运行时复位仍有效 |
| 渐进式渲染 | `ProgressiveRenderController`、`renderAtSize` | 已验证（单测+动态） | 原 10 用例全过；修复板面切换失效与过期代次 |
| 界面缩放 75%–150% | 菜单 `ui/scale`、`main.cpp` | **已验证（第 92 轮动态）** | 7 档动作（75/80/90/100/110/125/150%）`ui_act click` 生效且互斥勾选；**125% 与 100% 的图层导出哈希逐字节相同**；设为 125% 重启后仍为 125%（`QSettings ui/scale` 持久化），已恢复 100%。DPI/多屏矩阵仍未测 |
| 中英文切换 | `applyLanguage` | **已验证（第 90 轮动态）** | `ui_act langEn` → `QLabel_1` 由「核心参数控制」变「Core Parameters」、`groupRegions` 等处同步英文；`ui_act langZhCN` 切回后全部控件名与切换前逐项一致 |
| 实时图片联动 | `m_tempImagePath` 时间戳轮询（`checkTempImageUpdated`，1.2 s 定时器） | **已验证（第 95 轮动态）** | 载 `real_art.png`（1083×1160）后，把 `temp/<PID>/source.png` 覆盖为 512×512 图 → **0.6–1.2 s 内自动重载**，`app_state.sourceSize` 变 `{512,512}`。写入非图片时走 `QMessageBox::warning` 提示，该分支未测（避免模态框阻塞自动化） |
| 3D 预览/灯光材质 | `Pcb3DPreviewWidget` | 部分验证 | GPU 后端实测可用；修复上下文重建后纹理不重传 |
| DXF/透明 PNG 板框导入 | `boardimportdialog.cpp`、`BoardShape` | **部分验证（单测）** | 审计指出的问题**均已修**：F03 越界孔不导出（`board_hole_tests` 4 项）、F08 宽高保持纵横比、F12 输出下限 64px 破坏长宽比、F14 DXF 解析上限+端网格拼接（`dxf_parse_tests` 7 项；`board_import_dxf_tests` 5 项）。**GUI 对话框内的图形交互（点选/拖拽裁剪框）仍未运行验证**。 |
| `.eprj3` 导出 | `Eprj3Exporter::exportProject` | 部分验证 | 非有限/超大宽高已拒绝（MCP 实测）；未实际在 JLCEDA 打开验证 |
| 嘉立创联动/下单 | `jlcedacli.cpp` | **部分验证（第 111 轮，仅未安装路径）** | `eprj3_export(showResultDialog=true)` 弹出结果对话框；**本机未安装客户端**时界面正确显示「未探测到嘉立创 EDA 专业版客户端（CLI 需要桌面客户端 v4.1.70 及以上并设为半离线/离线模式）」，一键下单按钮 `btnJlcOrderPcb` 为 **隐藏/不可用**（点击返回 `Control is hidden`）⇒ 降级路径正确、无崩溃。**未验证**：真机安装后的 CLI 调用链（`orderPcbOneClickAsync`）与下单页跳转——本机未装 JLCEDA，客观受限 |
| 内置 MCP（12 工具） | `mcpserver.cpp` | 已验证 | 握手、tools/list=12、导入/调参/导出/保存/重开/异常输入/断连/202 全部实测 |
| 新手教程 | `TutorialGuideController` | **已验证（第 91 轮动态）** | 教程卡片控件可见（`tutorialScale`/`tutorialChapters`/`tutorialClose` 等）；`start_basic` 后 `goto 1/2/3` 的 `stepId` 依次 `import_mode`/`preview_tools`/`mask_finish`；`resize_window`/`set_scale` 生效；`bogus` action 正确报错。修复项（打开 3D 设置重置卡片缩放）仍在 |
| 渲染后端切换 Auto/CPU/GPU | `ImageProcessor::setRenderBackend`、`GpuRenderBackend` | 已验证（Auto→GPU） | 1024/2048/3968 实测 `active=gpu`、device=AMD Radeon RX 9070 XT、error 为空 |
