# PROJECT_OVERVIEW — PCB_lightgraph v1.8.0 项目架构与现状

> **状态提示（第 79 轮补）**：本报告是审计时点的记录，文中状态/数字只代表**当时**（后续已有多轮修复与优化）。
> 现行状态与最终处置以 `BUG_AUDIT.md` 台账、`FINAL_ACCEPTANCE.md` 与 `README.md` 索引为准。


> 审计日期：2026-12-19。基线：`D:\Github\PCB_lightgraph` 分支 `audit/v1.8.0-quality`，起点 `5dc6567`（release-v1.8.0 + 已合并的 PR #11）。
> 本文件只描述代码与本次实测事实；未运行验证的内容会明确标注。

## 1. 项目定位

把 2D 插画转换为可制造的 PCB 分层图纸（铜层 / 阻焊 / 丝印 / 背透光），并提供 LED 布灯、灯光预览、3D 预览、工程保存与导出。C++17 + Qt 6，Windows 桌面程序，.pro（qmake）构建。

## 2. 仓库规模

- 受跟踪文件 105 个（clone 时）；核心源码约 2.87 万行 C++/头文件。
- 最大文件：`mainwindow.cpp` 约 6,640 行（350 KB），`pcb3dpreviewwidget.cpp` 2,309 行，`mainwindowtutorial.cpp` 2,040 行，`boardimportdialog.cpp` 2,036 行，`boardshape.cpp` 1,600 行，`tutorialguide.cpp` 1,473 行，`imageprocessor.cpp` 1,137 行。
- 第三方：`third_party/FluentUI3Style`（MIT，Qt 样式库）。
- 测试：审计前只有 `tests/tst_progressive_rendering.cpp`（10 个用例）；本次新增 LED 与曲线边缘两组 QtTest。

## 3. 模块与职责

| 层 | 文件 | 职责 |
|---|---|---|
| 入口 | `main.cpp`, `appinfo.h`, `app.rc` | QApplication、全局字体/缩放、版本信息 1.8.0 |
| 主窗口/参数 | `mainwindow.cpp/.h`, `mainwindowregions.cpp`, `regionslider.cpp` | UI 构建、全部参数控件、渲染调度、工程保存/加载、导出、语言/主题 |
| 图像核心 | `imageprocessor.cpp/.h` | 逐像素分类（金属/丝印/铜下/开窗/基材）、合成 LUT、基础层缓存、网点后处理 |
| GPU | `gpurenderbackend.cpp/.h` | OpenGL 4.3 compute shader 基础分类，1 字节/像素回读，失败回落 CPU |
| 边缘 | `edgesharpener.cpp/.h`, `edgesmoother.cpp/.h`, `gaussian_blur.cpp/.h`, `dp_simplify.cpp/.h` | Canny 描边 / 拉普拉斯增强、曲线边缘（距离场平滑）、高斯预滤波、Douglas-Peucker（实验性 API） |
| 碎点/网点 | `speckfilter.cpp/.h`, `regionmodel.cpp/.h` | 连通域小点清除、区域模型/参数覆盖/网点参数 |
| 区域选区 | `regionselection.cpp/.h` | 矩形/套索/画笔/魔棒/智能套索/自动分区与撤销 |
| LED | `ledlayoutengine.cpp/.h`, `ledstrip.h` | 自动布灯（加权采样 + 确定性最远点 + K-Means + PCA 灯条）、灯光叠加预览 |
| 图层输出 | `layergenerator.cpp/.h` | 反色、1-bit、EDA 锚点、文件命名、板框 DXF/PNG 输出 |
| 工程文件 | `mainwindow.cpp`（`saveProjectToBlg` / `importProjectFromBlg` / `projectArgs` / `applyProjectArgs`） | `.pcblg` = ZIP{source.png, [source_back.png], args.json}，PowerShell 压缩/解压 |
| 3D 预览 | `pcb3dpreviewwidget.cpp/.h` | OpenGL 3D 预览、灯光材质、贴图上传、相机动画 |
| 板框 | `boardshape.cpp/.h`, `boardimportdialog.cpp/.h` | 圆角/钥匙孔/自定义多边形、DXF 与透明 PNG 轮廓导入、裁剪 |
| 导出扩展 | `eprj3exporter.cpp/.h`, `jlcedacli.cpp/.h` | 嘉立创 EDA `.eprj3` 文件夹工程、JLCEDA CLI 联动下单 |
| 自动化/MCP | `mcpserver.cpp/.h`, `automationui.cpp/.h`, `mainwindowautomation.cpp` | 本机回环 HTTP JSON-RPC，12 个工具；控件树/操作/预览截图 |
| 教程 | `tutorialguide.cpp/.h`, `mainwindowtutorial.cpp` | 交互式新手引导 |

## 4. 实际渲染数据流（v1.8.0）

1. `MainWindow::renderAtSize(targetSize, generation, authoritative)` 在 **GUI 主线程同步**执行；`ProgressiveRenderController` 只负责计时、合并与代次，不含工作线程。
2. `renderOriginForSize` 按目标尺寸缩放源图（缓存），`scaleLedStrips` 缩放 LED 几何。
3. 读当前控件参数；若存在区域覆盖/网点，构建 `Regions::RenderContext`（owners、parameters、meshes、edges）。
4. `ImageProcessor::processImage`：源图 ≥20 万像素且后端允许时走 `GpuRenderBackend::render`，否则 CPU 按行分带多线程；产出 copper/mask/silk/bottom 四张二值层 + 32 色 LUT 合成图；结果写入 `ImageProcessor` 的五张基础层缓存。
5. 主线程依次：边缘叠加（按区域分组）→ `EdgeSmoother` 曲线平滑 → `SpeckFilter` 碎点清理 → `applyHalftone` 网点 → 彩色丝印后处理 → `BoardShape` 裁剪 → `LayerGenerator::generateLayers` 生成导出层。
6. 只有 `authoritative && renderOrigin.size()==m_origin.size()` 才更新 `m_layers`、`m_sides[].exportLayers`、`m_fullResolutionGeneration`，并写 `args.json`。
7. `exportAllLayersToDirectory` / `exportEprj3ToDirectory` 在代次不匹配时先同步 `updateProcess()` 全分辨率重渲；双面时 `renderInactiveSideIfNeeded()` 补齐另一面。

## 5. 并发模型

- 渲染：GUI 主线程同步整帧；`buildBaseLayers` 与 `applyHalftoneImpl` 内部用 `std::thread` 按行分带并在返回前 `join()`；GPU 路径 `glFinish` 后回读，再在 CPU 解包。
- MCP：`QTcpServer` 与主窗口同一事件循环；请求通过 `QTimer::singleShot(0)` 排队，handler 同步调用 `MainWindow::automationCall`。
- JLCEDA 联动：`QThread` watcher 轮询 UIA 进度，主线程阻塞执行 CLI。

## 6. 构建环境（本次实测）

- 本机只有 VS 18 Community（MSVC 14.52.37025）与 Windows SDK 10.0.26100。
- **Qt 6.5.3 msvc2019_64 与 MSVC 14.52 不兼容**：Qt 头文件 `qvarlengtharray.h` 使用已被移除的 `stdext::checked_array_iterator`，编译报 C3861/C2065。
- 实际采用 **Qt 6.9.3 msvc2022_64**（`C:\software\Qt\6.9.3\msvc2022_64`）+ MSVC 14.52，qmake Release 构建成功。`.pro` 内已为 Qt 6.9+ 准备 `fluentstylecompat.cpp`。
- 仓库没有 CI、没有 windeployqt/打包脚本；运行需把 Qt bin 加入 PATH 或自行部署 DLL。

## 7. 已知结构性风险（详见 ARCHITECTURE_REVIEW.md）

- `mainwindow.cpp` 单文件 6,640 行，UI、参数、渲染、工程文件、导出、设置全部耦合。
- 整帧同步阻塞 GUI，快速拖动时输入事件排队，代次只能阻止新帧启动，不能取消正在计算的帧。
- 工程压缩/解压依赖外部 `powershell` 进程；原始实现存在命令拼接注入与 ZIP 炸弹问题（本次已修复主要路径）。
- 大量静态/成员缓存（ImageProcessor 五张全尺寸层、GPU 缓冲）长期驻留。
