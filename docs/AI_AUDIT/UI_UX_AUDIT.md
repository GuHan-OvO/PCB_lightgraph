# UI_UX_AUDIT — 界面、交互、自动化体验

> **状态提示（第 76 轮补）**：本报告是审计时点的结论，文中「未修复 / 未修」等表述只代表**当时**状态。
> 后续修复与最终处置以 `BUG_AUDIT.md` 台账为准（现仅 R5 为已知不修）。


> 本次未做真实鼠标键盘的视觉走查、截图对比、DPI/多屏/缩放矩阵测试；以下基于源码审计与 MCP 动态运行。未运行验证的条目标注为“代码确认/静态”。

## 1. 已修复的体验/状态一致性缺陷

| 问题 | 位置 | 修复 |
|---|---|---|
| 打开“3D 灯光与材质设置”会静默把新手教程卡片缩放重置为 100%，且磁盘仍保存旧值，下次启动跳回 | `mainwindow.cpp::open3DLightingSettingsDialog`、`tutorialguide.cpp::setCardScale` | 删除该重置调用；打开设置不再触碰教程卡片 |
| “重置所有设置”清空 QSettings 后，本次会话仍保持旧抗锯齿、旧 MCP 端口/开关、旧渲染后端，与“已恢复默认”矛盾 | `mainwindow.cpp::resetAllSettings` | 同步复位 action_antialias/m_previewSmooth、m_mcpEnabled=true/m_mcpPort=18765 + applyMcpState()、applyRenderBackend(0)、m_savedNormalFinishIndex=0 |
| MCP `project_open` 在参数校验/加载失败前已切换丝印/艺术画模式，返回失败但界面已变 | `mainwindowautomation.cpp` | 先校验 backPath；失败恢复原 silk/art 模式 |
| 双面工程缺背面图/背面图损坏时静默降级成单面透光，用户以为加载成功，再保存丢背面数据 | `mainwindow.cpp::importProjectFromBlg` | 改为拒绝导入并弹中文说明，保护原工程 |
| MCP 通知返回 `HTTP/1.1 202 Request Header Fields Too Large`，缺 Content-Length 返回 411 同样错误短语 | `mcpserver.cpp::sendResponse` | 补全 202 Accepted / 411 Length Required / 431 映射 |
| MCP 请求处理中客户端断开或停用服务可能崩溃/堆破坏 | `mcpserver.cpp` | 生命周期修复，动态断连测试通过 |
| 板面切换后旧面细化帧可能继续跑并污染新面导出 | `mainwindow.cpp::setPreviewSide`、`renderAtSize`、`renderInactiveSideIfNeeded` | 切面 invalidate、过期代次丢弃、缓存代次+尺寸校验 |

## 2. 已确认未修复的 UI/自动化问题

| 问题 | 位置 | 影响 | 状态 |
|---|---|---|---|
| MCP handler 内多处 `QApplication::processEvents()` 造成嵌套事件循环，另一连接/后续请求可在当前 handler 栈内完整执行，截图/状态可能跨工程错乱 | `mainwindowautomation.cpp:453,615,653,665,690` | 自动化结果不一致，中风险 | **已缓解（第 8 轮）**：`MainWindow` 新增 `m_automationInCall` 重入闸门，`automationCall` 入口检测到嵌套调用直接返回 `Automation busy: nested call rejected while another call is in progress`，阻止第二个请求在第一个 handler 栈内改写工程状态。`processEvents` 保留用于布局/截图；30 轮并发 `tutorial_control resize_window` + `app_state` 压测未触发重入（两侧均成功）。**第 18 轮确定性验证**：env-gated 探针 `PCBLG_TEST_NESTED_CALL` 在最外层调用置位后主动发起嵌套调用，`app_state.automation.nestedProbe` 返回 `{"rejected":true,"error":"Automation busy: ..."}`，工程状态完好；不设探针时字段为空 |
| `ui_act` 在权限校验前展开/打开开关型分组，失败返回仍留下已开启的处理；自动化 ID 对重名控件（`foo_1`）无法反查 objectName | `mainwindowautomation.cpp:316-321,782-795`、`automationui.cpp:253-283` | 失败调用有副作用；部分控件被判 hidden | 未修 |
| `lighting3d_set` 绕过已打开的 3D 灯光对话框 working/original，取消/拖动会覆盖自动化设置 | `mainwindowautomation.cpp:465-529`、`mainwindow.cpp:1444-1446,1874-1878` | 状态互相覆盖 | **已修（第 2 轮）**：对话框可见时 `lighting3d_set` 返回失败，提示先关闭对话框 |
| `AutomationUi::queue` 对最终被丢弃的异步操作仍回 `accepted/queued:true` | `automationui.cpp:639-653` | 调用方误以为已应用 | 未修 |
| 界面缩放改变时教程卡片字体/控件高度缓存不刷新，直到切步或重开 | `tutorialguide.cpp:436-486`、`mainwindow.cpp:1119-1126` | 卡片文字与预留高度不匹配 | **已修（第 2 轮）**：`refreshTexts()` 先 `applyScaleFonts()`；缩放 lambda 调 `m_tutorial->refreshTexts()` |
| Qt5 构建启动不读取已保存 `ui/scale`（仅在菜单勾选） | `main.cpp:34-52` | 仅影响 Qt5 构建；当前实际构建为 Qt6 | 未修 |
| 超过 1600 万像素的图片导入弹模态信息框；通过 MCP 调用时 handler 阻塞，整个 MCP 服务无响应 | `mainwindow.cpp:4946-4958` | 自动化不可用；GUI 正常但需点确定 | **已修（第 2 轮，DYN-1）**：自动化期间抑制模态框；4096² 实测 559ms 成功 |
| 无空闲连接超时（已加并发上限 32） | `mcpserver.cpp` | 半开连接可占满 32 个槽位 | 部分修复 |

## 3. 视觉与布局（静态观察，未实测）

- FluentUI3Style 为内嵌第三方库，Qt 6.9+ 通过 `fluentstylecompat.cpp` 补齐；本次未修改任何样式/布局/颜色/图标。
- `mainwindow.ui` 只有空菜单栏/工具栏/状态栏占位，实际全部 UI 由 `setupUI()` 代码构建，无法通过 Designer 直观维护。
- 未验证：1920×1080 / 2560×1440 / 3840×2160、多显示器、Windows DPI 100%–200%、全局缩放 75%–150% 下的控件错位/截断/滚动区域。
- 未验证：中英文切换后的截断、快捷键冲突、弹窗焦点、教程遮挡。
- 界面配色/抗锯齿/3D 渲染观感属主观项，本次没有截图对照证据，不给出“更好看/更专业”的结论。

## 4. 结论

已修复 7 项状态一致性/自动化可靠性问题，其中 MCP 崩溃与导入降级属用户可感知的严重问题。UI 的视觉一致性、DPI/缩放适配、画布交互精度与大规模 UI 重构**未验收**，需专门的人机交互测试轮次。
