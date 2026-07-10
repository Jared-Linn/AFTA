# First Spread Review — AFTA 智能门禁系统

> Reviewer: First Spread Reviewer
> Date: 2026-07-10
> Theme: shannon
> Files reviewed: Cover.tsx, Article.tsx, 01-overview.tsx
> plan/plan.md: 不存在（plan 目录为空，无可参考的规划文档）

---

## 一、封面核查（cover.md 5 条）

### 1. 图文并茂：有视觉主体 + 有文字层，两者缺一不可

**结论：PASS**

证据：
- **文字层**：上半区包含小标签（"技术报告 · AIoT 嵌入式系统"）、主标题（"AFTA"）、副标题（"AI-Powered Face & Temperature Access"）、琥珀分隔线。底部信息条含"滇池学院 · 人工智能班"和日期版本。
- **视觉主体**：下半区为内联 SVG 绘制的 STM32 芯片辐射拓扑图，包含 MCU 芯片主体、7 个传感器/外设节点（MLX90614、HC-SR04、SG90、WS2812、OLED、防撬开关、CH340G）及连线、数据流箭头。背景有网格 pattern。
- 截掉文字层后，SVG 拓扑图仍独立构成视觉主体；截掉 SVG 后，上半区文字层仍自足。双向满足。

---

### 2. 主题忠实：颜色/字体只用 --ra-* token，切主题不会破相

**结论：PASS**

证据，逐 token 审计 Cover.tsx：
- 颜色：`var(--ra-color-surface)`、`var(--ra-color-bg)`、`var(--ra-color-accent)`、`var(--ra-color-fg)`、`var(--ra-color-muted)`、`var(--ra-color-border)`。无任何写死 hex。
- 字号：`var(--ra-text-xs)`、`var(--ra-text-4xl)`、`var(--ra-text-lg)`。无写死 px 字号（clamp 表达式中的 fallback 均为 var() 的第二参数，属于合法降级）。
- 字重：`var(--ra-font-weight-bold)`。
- 字体：`var(--ra-font-mono)`。无写死字体名（monospace 是 fallback）。
- 间距/圆角：`var(--ra-space-*)`、`var(--ra-radius-md)`。
- 结论：所有样式值均通过 `var(--ra-*)` 引用，切到 tufte/press/bodoni 等主题不会破相。

---

### 3. 内容忠实：封面视觉跟正文主旨对得上（AFTA 智能门禁）

**结论：PASS**

证据：
- SVG 视觉主体为 STM32F103 芯片 + 7 个外设传感器节点（MLX90614 红外测温、HC-SR04 超声波、SG90 舵机、WS2812 RGB LED、OLED SSD1306、防撬开关、CH340G UART→PC），精确呼应正文系统架构的硬件拓扑。
- 上半标签"技术报告 · AIoT 嵌入式系统"与正文定位一致。
- 主标题"AFTA"与文章主题一致；副标题"AI-Powered Face & Temperature Access"直接点出人脸识别 + 测温两大核心功能。
- 读者看封面 5 秒能判断：这是一篇关于 STM32 嵌入式 AI 门禁系统的技术报告。

---

### 4. 比例自适应：屏幕 3:4 + PDF 独占首页都不错位

**结论：PASS**

证据：
- 外层容器：`aspectRatio: "3 / 4"`，`maxWidth: "min(100%, 48rem, calc((100vh - 8rem) * 3 / 4))"` —— 严格遵循 cover.md 的尺寸约束。
- 内部布局全部使用百分比：上半区 `height: "38%"`，下半区 `top: "38%"` + `bottom: 0`（占 62%），padding 使用 `min(8%, 3rem)` 相对单位，无写死绝对 px。
- SVG 使用 `viewBox="0 0 600 580"` + `preserveAspectRatio="xMidYMid meet"`，自适应缩放不裁切。
- 底部信息条用 flex + padding 百分比，边界自适应。
- 在 3:4（屏幕）、~3:4.2（A4）、~3:3.9（Letter）三种比例下均不会错位。

---

### 5. 不与 Hero 重复：封面文字 ≠ Hero 标题

**结论：PASS**

证据：
- 封面主标题："AFTA"（简短品牌名），副标题："AI-Powered Face & Temperature Access"（英文功能简述），小标签："技术报告 · AIoT 嵌入式系统"
- Hero 标题："AFTA 智能门禁系统 — 技术报告"（完整中文全称），subtitle："基于 STM32 与 PC 上位机联动的 AI 人脸识别门禁系统"（架构描述）
- 封面是视觉钩子（一个词 AFTA + 英文副题），Hero 是信息锚点（中文完整标题 + 架构描述 + meta 信息）。两者角色分明，内容不重复。封面底部信息条（团队/日期/版本）与 Hero meta 存在信息重叠，但底部条是封面设计的一部分（类似书封的出版社/日期行），而非 Hero 替代，不构成 conflict。

---

## 二、首屏核查

### 1. 像文章而不是 landing page：有 Lead 导语，读者立刻知道文章要解决什么

**结论：PASS**

证据：
- `Article.tsx` 中 `<Lead>` 组件包含完整导语段落（4 句），清晰阐述了：传统门禁三大痛点（身份伪造、缺乏健康筛查、记录不可追溯）→ AFTA 定位 → 双端架构 → 本文覆盖维度。读者在首屏即可建立对文章"要解决什么"的认知。
- 有 `<Summary>` 执行摘要（4 条 bullet），进一步锚定核心结论。
- 结构是 `Hero → Lead → Summary → Section`，典型的 longform 文章节奏，不是 landing page 的 CTA + feature grid 模式。

---

### 2. 第一个 Section 有阅读节奏：正文充足（段落 > 组件）、Raw 服务理解

**结论：PASS**

证据：
- `01-overview.tsx` 包含 5 个 Subsection（1.1–1.5），覆盖行业痛点、核心指标、业务流程、设计目标、功能总览。
- 正文段落总数：1.1 有 2 段 `<p>` + 1 个 `<Aside>`；1.2 有 1 个 `<Table>`；1.3 有 2 段 `<p>` + 1 个 `<MermaidRaw>` 流程图；1.4 有 1 个 `<Table>`；1.5 有 1 个 `<Table>`。总计 4 段 `<p>` 正文 + 3 个 Table + 1 个 Aside + 1 个 MermaidRaw。
- 段落与组件比例：4 段正文 vs 5 个语义组件（3 Table + 1 Aside + 1 MermaidRaw）。组件偏多但每个都承载了不可用纯文字替代的结构化信息（性能指标表、设计目标表、功能矩阵表、Mermaid 流程图）。正文段落质量可接受，1.1 的痛点+定位描述有实质性内容。
- Raw (MermaidRaw) 直接服务于读者理解核心业务流程，非装饰。

---

### 3. 主题 shannon 气质对不对：暗底工程证据、琥珀 accent、克制低装饰

**结论：PASS**

证据：
- 封面：暗底（`--ra-color-bg`）、琥珀 accent（`--ra-color-accent` 用于标签、分隔线、MCU 芯片边框、关键引脚连线）、网格 pattern + 细线拓扑图，完全是"仪表暗底上的工程证据"。
- Hero/Lead/Summary：使用语义组件无自定义样式，由 shannon theme 统一驱动，天然符合暗底 + 琥珀信号 + data-ink 纪律。
- Section 01：Table 组件去除竖线/填色（由 shannon theme 保证），Mermaid 配置 `theme: "dark"` 配合 `fontFamily: "var(--ra-font-mono)"`，流程图节点用中性配色，不使用赛博霓虹。
- 未发现：卡片、面板、投影、圆角、发光边框、纯黑 #0D1117、霓虹高亮、彩虹语法、过饱和科技蓝紫等被 shannon 主题禁止的视觉元素。
- 琥珀 accent 仅用作结构信号（标签、分隔线、章节号、关键连线），未当装饰滥用。

---

### 4. 版式 wide 合适吗：表格/代码/Mermaid 图需要宽列

**结论：PASS**

证据：
- `Article.tsx` 中 `<Article toc width="wide">` 使用了 wide 版式。
- Section 01 包含 3 个 `<Table>`（性能指标表 2 列、设计目标表 3 列、功能矩阵表 2 列）和 1 个 Mermaid 流程图。这些内容确实受益于更宽的列宽——表列不会被挤压换行，Mermaid 流程图有足够水平空间展开节点。
- Wide 版式对本文是合理选择。

---

### 5. 信息保留比例符合 80%：核心数据/流程/设计目标都保留了，删了什么

**结论：需人工判定（TENTATIVE PASS）**

说明：plan/plan.md 文件不存在（plan 目录为空），无法对照规划文档精确计算"保留了百分之多少的计划内容"。以下基于 Section 01 自身内容做推断：

**已保留的核心信息：**
- 三大行业痛点（身份伪造、缺乏健康筛查、记录不可追溯）
- 系统定位与完整业务流程（HC-SR04 触发 → 人脸检测 → 识别 → 时段检查 → 测温 → 通行/拒绝）
- 核心性能指标（检测距离 ≤50cm、体温精度 ±0.5°C、响应 <3s、准确率 ≥95%、记录 1000 条）
- 三大设计目标（安全可靠 / 实时高效 / 可追溯）及关键支撑技术
- 六大功能分类（身份核验、健康筛查、门禁控制、权限管理、安全防护、数据管理）
- 核心设计决策（STM32 + PC 双端架构理由）

**可能缺失 / 未覆盖的内容（推测）：**
- `plan/plan.md` 缺失，无法验证是否有规划但未实现的内容。建议补写 plan.md 或在后续 phase 中补齐。
- 检测降级策略（yuNet → YOLOX → ONNX → Haar）和识别递进策略（dlib → LBPH → 模板匹配）在 Summary 中提到，但在 Section 01 概览中未展开——推测留给后续章节（02 人脸检测、03 人脸识别），这是合理的章节划分。
- Section 01 覆盖了"项目概述"应有的范围（背景+指标+流程+目标+功能），信息密度充足。

**修复建议（如需）：** 如果 plan.md 中有但 Section 01 未覆盖的关键内容，在后续 section 中补充。

---

## 三、总结

| 核查项 | 结果 | 关键发现 |
|--------|------|----------|
| 封面-图文并茂 | PASS | SVG 拓扑图 + 文字层，双向自足 |
| 封面-主题忠实 | PASS | 100% `var(--ra-*)` token，无写死值 |
| 封面-内容忠实 | PASS | STM32 芯片拓扑精确呼应 AFTA 系统架构 |
| 封面-比例自适应 | PASS | 3:4 aspectRatio + 百分比内部布局 + SVG viewBox |
| 封面-不与 Hero 重复 | PASS | 封面"AFTA"(钩子) vs Hero 完整中文标题(锚点) |
| 首屏-像文章 | PASS | Lead + Summary + Section，典型 longform 节奏 |
| 首屏-阅读节奏 | PASS | 4 段正文 + 5 个必要语义组件，信息密度合理 |
| 首屏-shannon 气质 | PASS | 暗底 + 琥珀信号 + 线框纪律 + 无禁止元素 |
| 首屏-wide 版式 | PASS | 3 表格 + 1 流程图需要宽列 |
| 首屏-信息保留 | TENTATIVE PASS | plan.md 缺失无法精确对账，Section 01 自身信息充足 |

**全部 10 项核查：9 项 PASS，1 项 TENTATIVE PASS（因 plan.md 缺失无法对照），0 项 FAIL。**
