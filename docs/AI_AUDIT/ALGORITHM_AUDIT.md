# ALGORITHM_AUDIT — 图像/LED/光照算法审计

> **状态提示（第 76 轮补）**：本报告是审计时点的结论，文中「未修复 / 未修」等表述只代表**当时**状态。
> 后续修复与最终处置以 `BUG_AUDIT.md` 台账为准（现仅 R5 为已知不修）。


## 1. 图像基础分层

- 实际实现：`ImageProcessor::buildBaseLayers` 对每像素计算 gray=(11R+16G+5B)>>5，按全局或区域参数判定 metal / baseSilk / silk / copperUnderMask / maskOpen / bottom，再查 32 项 LUT 生成合成色。GPU 路径 `GpuRenderBackend` 用 GLSL 430 compute 复刻同一逻辑，回读 1 字节/像素。
- 本次审计确认的语义缺陷：
  1. **HASL 银色判定错误（AUD-03，已修）**：旧式 `s<40 || (h>160 && h<260)` 把任何高饱和蓝/紫/青当金属。蓝色阻焊（#003296，h≈220,s≈255,V≈150）在喷锡模式下 `V>goldThresh(45)` 成立 → 被强制当作裸露焊锡，铜/阻焊/丝印层全部出错。修复为仅 `s<40 && v>goldThresh`，CPU 与 GLSL 同步。
  2. **色相环绕（CORE-13，已修）**：ENIG/OSP 的 `abs(hue-target)<25` 未处理 0°/360° 接缝，目标色相在 350° 附近会漏掉 0–14° 红色系。新增 hueDistance（GLSL 端为函数，CPU 端为 lambda）。
  3. CPU/GPU 的 OSP 自定义色 hue 可能为 -1（灰色），CPU 端已排除 `hue<0`；GPU 端 `hueDistance` 对负数返回 360 不匹配。
- 未改动的已知问题：GPU 局部 BareMin/BareMax 未排序（已修）；CPU 公共 API 不校验像素格式（API-only）；`isMetal` CPU 热循环构造 QColor（性能候选）。

## 2. 曲线边缘（EdgeSmoother）

- 算法：二值层 → 带 1px 哨兵边框的距离变换 → 有符号场 `min(distToBg,2r)` / `-min(distToFg,2r)` → 盒式模糊 → `field>0` 重采样；细组件按原图补回；合成图按平滑前后 layer tuple 重着色。
- **确认 P1（AUD-01）**：`thin` 判定为“任一成员 `pbg<=1.5`”。任何前景块的边界像素到背景距离恒为 1，因此所有非空块都 `thin=true`；凡面积≥40px 的实心块全部 `keep=1` 钉回原形，曲线边缘只对 <40px 碎块生效，与 README 声称的“细走线（≥40 像素）补回、成片形状正常圆角”相反。
- **修复**：改为 `thick = 存在 pbg>1.5 的成员`，仅 `!thick && members.size()>=40` 补回。新增 `tests/tst_edge_smoothing.cpp`：96×96 中 64×64 实心块 radius=4，修复后角点 (16,16) 变黑、边界变化 >20 像素；2px 细走线全部保留。旧代码在该用例下角点不变，会失败。
- 未修复：平滑后新 layer tuple 无调色板颜色时合成预览不更新（AUD-02）；`applyImpl` 未校验 composite 尺寸（API-only）；每层全图多份临时缓冲（性能/内存）。

## 3. 边缘增强（Laplacian）与 Canny

- Canny 路径：低/高阈值先排序，NMS 后滞后连接；本次未改。
- Laplacian 路径（AUD-12）：旧代码直接用 `ev > edgeThreshMin && ev < edgeThreshMax`，用户把 min 拖到 max 之上时增强模式永远空掩码，而描边模式会自动交换。**已修**：0..4096 钳制后排序再比较。
- 未修：偶数线宽 `thickenMask` 实际厚度 width+1；DP 路径输入为无序像素集（API-only）。

### 3.1 更正：AUD-04 的前提不成立（2026-12-19 实测推翻）

原报告称"阈值未随预览缩放，导致缩小图上边缘命中减少，预览比导出少"。**该结论错误**，实测数据如下。

用 `ref_pics/image_release.png` 中心 1024² 裁剪，在 numpy 中复刻同一算子（Laplacian `|4c-(L+R+U+D)|` 未归一化；Sobel 未归一化），统计超过阈值的像素**密度**（每百万像素）：

| scale | 尺寸 | Laplacian>50 密度 | Sobel>50 密度 |
|---|---|---|---|
| 1.0 | 1024² | 162,428 | 443,312 |
| 0.5 | 512² | 341,003 | 545,494 |
| 0.25 | 256² | 436,295 | 658,173 |

**两者都是上升（2.1× / 2.7×、1.2× / 1.5×），不是下降。**

原因：两个算子都**未归一化**——`edgesharpener.cpp` 用 `4*center - 四邻` 不除以 4，Sobel 核权重和为 0 且未除以 4。盒式/Lanczos 下采样把柔和过渡压缩成更陡的边，幅值反而**增大**；同时边界像素占比随面积按 1/s² 上升。因此"缩小图幅值变小"这一前提从根上错了。

独立复核：另一探针直接链接 `edgesharpener.cpp`（Qt 6.9.3）测 `buildEdgeMaskForImage`，Laplacian 掩码密度比（half/full）为 **1.96**，与上表一致。

**因此 AUD-04 按"阈值乘以缩放因子"修复会让预览更差**：网格搜索以"全分辨率掩码 max-pool 到低分辨率"为真值，F1 在 `thr×1/s` 与 `thr×1/s²` 两个方向上单调变差（s=0.5 时 F1 从 0.527 掉到 0.000）。该方案已否决。

**结论**：AUD-04 标记为「前提错误，不修」。若未来仍要改善预览与导出的一致性，唯一有实测收益的方向是**只按 renderScale 缩放高斯预滤波 σ 与 kernel**（s=0.5 时 F1 0.527→0.720），且必须补 `sigma >= 0.05` 的下限保护（否则 16384² 的拖动阶段 σ 会跳回 1.1）。但即便最优参数，s=0.25 档 F1 仅 0.588——**差异根源是分辨率本身，调参治不了**，故本轮不改代码。

## 4. 细碎小点 / 网点

- `SpeckFilter` 4 连通域按面积阈值清理；`applyHalftone` 支持全局/区域网点，GPU 只处理非自适应排列，自适应灰度由 CPU 后处理。
- 未修：自适应网点对每个 owner 都做两遍全图扫描，O(区域数×N)，自动分区几十~几百区域时会成为主瓶颈（AUD-06）；SpeckFilter 合成回填的未知状态借用邻色（CORE-14，触发几何未构造）。

## 5. LED 自动布灯（LEDLayoutEngine::autoSuggestLEDs）

实际流程：下采样最长边≤200 的采样网格 → 按亮度/饱和度算权重 → 确定性最远点加权初始化 k 个中心（k=qBound(1,targetCount,12)）→ 8 轮加权 K-Means → 每簇加权协方差 2×2 PCA 主轴 → 按标准差定半长 → 端点裁剪 → 间距去重 → 采样加权色并归一化 LED 灯丝色。

本次修复：
- **异形板框被忽略（LED-F1）**：`pointInsideSafeBoard` 只处理圆角矩形与孔，从不读 `customOutlineNorm`。修复为归一化多边形射线法判内外 + 到每条边距离≥marginPx；有自定义轮廓时跳过圆角矩形分支，孔检查保留。
- **遮罩尺寸失配退化为全图铺灯（LED-F2）**：旧代码仅当遮罩尺寸==源图才启用，渐进预览缓存的缩小遮罩会被当作未提供，`collectSamples(true)` 样本不足后无条件回退到无遮罩亮度采样。修复为遮罩最近邻重采样到源图尺寸并统一 RGB32；单测验证 300×200 遮罩与 600×400 遮罩输出完全相同。
- **灯条中段穿过钥匙孔（LED-F4）**：只检查端点。修复为从质心沿灯条轴向每约 2px 步进采样，遇第一个不安全点停在上一个安全位置，再整段复核，长度<2px 丢弃。
- **并列权重排序不确定（LED-F8）**：比较器加 id 次序。

未修：叠加发光渲染的内存/CPU（LED-F3）、`radius` 死字段（LED-F6）、“敏感度”实为条数（LED-F7）、`renderCompositeWithLEDs` 公共 API 尺寸/格式校验（LED-F5 部分）。

## 6. 光照模型

- `computeBacklightAttenuation`：半径内线性衰减 `1-d/r`；`renderCompositeWithLEDs` 对每条灯的外接矩形逐像素累加 RGB 浮点并用 sqrt 距离。它是屏幕艺术预览近似，不是光学散射仿真；本次未改模型，也未做与实测灯板的一致性验证。

## 7. 结论

- 修复了 1 个使整项“曲线边缘”对主要图形失效的 P1 算法错误、1 个会让 HASL 模式系统性误分类的 P2、3 类 LED 自动布局正确性缺陷。
- 预览与全分辨率一致性（AUD-04/AUD-02）、自适应网点复杂度（AUD-06）、制造几何（见 PCB_MANUFACTURING_AUDIT）仍需后续处理。
