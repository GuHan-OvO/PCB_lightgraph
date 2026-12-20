# ARCHITECTURE_REVIEW — 架构审计与判断

> **状态提示（第 76 轮补）**：本报告是审计时点的结论，文中「未修复 / 未修」等表述只代表**当时**状态。
> 后续修复与最终处置以 `BUG_AUDIT.md` 台账为准（现仅 R5 为已知不修）。


## 1. 现状判断

- 项目是单进程 Qt Widgets 桌面应用，按 `.pro` 直接编译 27 个 .cpp；没有库分层、没有 CMake、没有 CI。
- 模块边界以“文件”而非“接口”划分：`MainWindow` 直接持有并操作所有参数控件、`ImageProcessor`、`LayerGenerator`、`RegionSelection`、`LEDLayoutEngine`、`Pcb3DPreviewWidget`、`McpServer`。`mainwindow.cpp` 6,640 行、`mainwindow.h` 591 行，是最大的耦合中心。
- 数据流是“控件即状态”：渲染函数 `renderAtSize` 每次从控件读值；`saveActiveSideFromUI`/`loadActiveSideToUI` 在正背面之间复制控件状态。可测试性差——除渐进渲染控制器、LED 引擎、曲线平滑外，其余算法与 `MainWindow` 强绑定，没有无界面入口。
- 渲染是 GUI 主线程同步整帧；`ProgressiveRenderController` 只做计时/代次，不调度后台工作。优点是状态简单、无共享内存竞态；缺点是大图长计算时界面无响应，代次无法中断当前帧。
- 工程文件通过外部 `powershell.exe` 调 `Compress-Archive/Expand-Archive`。本次证明该路径同时带来命令注入风险、ZIP 炸弹风险和本机 PowerShell 5.1 下 `Expand-Archive` 不可用的兼容性问题；改用进程内 .NET/QuaZip 类方案更合理，但 .NET 运行时依赖也需评估。
- 静态/成员缓存多：`ImageProcessor` 五张全尺寸层、`GpuRenderBackend` 三份缓冲、`MainWindow::m_cachedRenderOrigin` 等；命中条件复杂，是本次多个缓存失效/一致性问题（R1、AUD-02、R8）的根源。

## 2. 本次采取的策略

- **不重写、不机械现代化**：只对可确证的缺陷做最小修复，保持公共接口与默认输出。默认 ENIG 导出哈希与基线一致是这一策略的验证。
- 新增测试全部是 QtTest 独立 .pro，不引入新第三方依赖，只链接被测算法的源文件。
- 未改任何公共函数签名（除 `mcpserver.h` 私有成员/方法）、未改 `.pro` 主工程结构、未改工程文件格式。

## 3. 需要架构决策的改进（未实施）

| 优先级 | 建议 | 理由/前置条件 |
|---|---|---|
| 高 | 把渲染流水线抽为无 UI 依赖的 `RenderPipeline`（输入：源图+参数结构体+区域/LED/板框；输出：层+合成+统计） | 目前 `renderAtSize` 从控件读参数且串联 9 个阶段，无法脱离 GUI 做单测/基准/后台渲染。抽取后可把主线程渲染移到 worker（R5），也便于 golden 测试 |
| 高 | 工程归档改为进程内 ZIP（或至少不再拼接 PowerShell 文本），统一保存/加载校验 | 本次只修复了注入与炸弹的主要路径；外部进程仍有启动开销（保存墙钟约 0.5–1.1s）与运行时依赖 |
| 中 | 把参数模型从控件中分离（`ProjectParams` 结构体 + 序列化/校验），控件只做绑定 | 消除 `saveActiveSideFromUI` 式手工搬运、`validateProjectArgs` 与控件范围不同步（F11 的根源） |
| 中 | 缓存生命周期管理：GPU/CPU 缓存按内存预算回收，预览与权威结果分仓 | R8 与 R1 都源于预览/导出共用 raw 层存储 |
| 中 | 拆分 `mainwindow.cpp`：参数面板、工程 IO、导出、渲染调度分别成类 | 6,640 行单文件修改风险高、并行开发冲突大 |
| 低 | 增加 `scripts/build.ps1`、`windeployqt` 打包与 CI（Qt 6.9.3 msvc2022 构建矩阵） | 当前无自动化构建，依赖手工装 Qt；注意 Qt 6.5.3 与 VS18 不兼容 |  <br>**已部分落地**：打包脚本以 `.bat` 形式落地（`scripts/build-and-package.bat` → `dist\` 免装 Qt；`scripts/check-dist-freshness.bat` 校验包未过期；`scripts/build-tests.bat --run` 建并跑 13 套单测）。**CI 未做**：GitHub Actions 工作流无法在本机验证正确性，按「不提交未验证内容」原则未提交。

## 4. 结论

架构层面没有发现必须立即整体重构才能继续的阻塞；当前最大技术债是“控件即状态 + 主线程同步渲染 + 单文件主窗口”。本次以最小修复控制了风险并建立了可执行测试/基准入口，架构重构留待有 golden 回归网之后进行。
