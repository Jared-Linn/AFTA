# Final Review: AFTA 智能门禁系统 -- shannon 主题文章

审查日期：2026-07-10
审查范围：article/ 下所有源文件 + plan/plan.md + 主题 profile + node_modules 类型定义

---

## 一、Editorial Review

### E1. 仍是文章而非 App
**PASS** -- 输出是完整的静态长文 HTML。虽然有 Mermaid 动态渲染和 cover 内联 SVG，但这些都属于文章可视化增强，不影响文章的静态文档形态。

### E2. 信息保留率 vs plan.md
**FAIL** -- 当前文章与 `D:\stm32\work\作业\AFTA\AFTA_keil\plan\plan.md` 规划的内容大幅偏离。Plan 规划的是两篇源文档合并：第一部分为系统技术报告，第二部分为 STM32 串口通信协议深度详解（三层通信架构、USART ISR、5 个命令 case、WS2812 归零码时序、BH1750、时序分析、FAQ 等 11 个章节）。当前文章实际只覆盖了 PC 上位机角度的 AFTA 系统报告，完全没有出现 plan 第二部分的核心内容：USART 中断接收 ISR、send_frame()、printf 重定向 fputc、主循环 while(1) 调度、volatile 解释、WS2812 归零码协议、BH1750、OLED GBK 字库、时序分析、FAQ 调试等。

**修复建议**：需要与用户确认：是 plan.md 已过时需要更新为新 plan，还是文章需要补充缺失的 STM32 底层通信协议章节。如果 plan 仍有效，则当前文章信息覆盖率约 40%，大量 plan 的"必须保留"内容缺失。如果 plan 已废弃请更新 plan.md。

### E3. 必须保留内容检查
**FAIL (取决于 E2 结论)** -- 若 plan.md 仍为有效规划，则以下"必须保留"内容完全缺失：
- 第二部分全部：三层通信架构、USART 配置 + NVIC、ISR 代码、主循环调度、5 个命令 case 处理、printf 重定向 fputc
- WS2812 归零码时序、BH1750、舵机 PWM 计算、OLED SPI 4-wire + GBK 字库
- 时序分析（单次命令交互时序图、自动刷新时序）
- 四个 FAQ（BH1750_Addr 编译错误、OLED 中文不显示等）
- PC 端交互运行示例（命令循环 + 完整输出）

若 plan.md 已废弃，这里变为 PASS。

### E4. 章节结构与流畅通顺度
**PASS** -- 7 个章节按"概述 -> 架构 -> 硬件 -> 协议 -> 人脸识别 -> 安全 -> 演示总结"逻辑递进，每章内部有清晰的 subsection 划分，各部分之间引用自然。

### E5. AI-isms / 通用填充 / slop
**PASS**（轻微建议）-- 正文是技术说明文体，基本避免了通用 AI 填充语。唯一值得注意：
- 07-demo.tsx L58: "演示视频：[在此处嵌入演示视频链接或播放器]" 是占位文本，如果不是故意保留的待填项则属于未完成的标记。
- 03-hardware.tsx L78: "实物照片位置" 同上。
- 07-demo.tsx Conclusion L147-148: "感谢聆听！欢迎提问与交流" 略显口语化/PPT感，但对学生技术报告可接受。

### E6. 存在无用文件
**FAIL** -- `article/sections/01-opening.tsx` 是模板占位文件，export 为 `SectionOpening`，内容只有 Lorem ipsum 式的模板文字和样板 SVG。Article.tsx 中并未导入该文件，实际使用的是 `01-overview.tsx`。该文件应删除，否则会造成混淆。

---

## 二、Visual Review

### V1. Shannon 主题一致性
**PASS** -- 所有 Raw 样式和 Cover 组件均使用 `var(--ra-color-*)` CSS 变量，正确引用主题 token：
- bg (#121212 dark but not pure black), surface (#1a1a1a / #1e1e1a), fg (#f0f0e8 warm white), muted (#a0a090), accent (#f0a030 amber), border (#45423a)
- 无 `#0D1117` 赛博暗、无纯黑 `#000`、无霓虹发光

### V2. Raw hex colors
**PASS** -- Cover.tsx 中所有颜色均以 `var(--ra-color-*, fallback)` 形式呈现，fallback 值本身是正确的 shannon 色值，这是安全实践：当 CSS 变量未加载时提供后备。shannon.md 禁止 "比 #45423A 更亮的网格线"。Cover 中网格线使用 `var(--ra-color-border, #45423a)`，遵守了此约束。

### V3. 禁止项检查
**PASS** -- 全文无：
- 无卡片 `.card` 类，无面板/面板类名
- 无 `boxShadow` / `shadow` 属性
- 无 `neon` / `glow`
- 无纯黑 `#000` / 赛博暗 `#0D1117`
- 无 emoji 表情装饰（仅表格中有优先级指示圆点，属数据承载，非装饰）
- 无 rainbow/过饱和语法高亮
- 无 glass morphism / 粒子背景

### V4. Mermaid 暗色主题
**PASS** -- 所有 MermaidRaw 使用 `theme: "dark"`，与 shannon 暗底协调。

### V5. Cover 五大约束
**PASS** --
1. 模板 C 上下分屏：上半深色标题区（~38%），下半 STM32 芯片拓扑图（~62%）-- 满足
2. aspect-ratio 3/4 + max-width 计算 -- 满足
3. 不塞进 Article 内部，在 ThemeProvider 下做兄弟 -- main.tsx 满足
4. data-ra-cover 属性 -- 满足
5. aria-label -- 满足

### V6. 排版：斜体使用
**PASS** -- shannon 协议级禁用斜体。05-face-recognition.tsx L62 `<em>检测</em>` 和 `<em>识别</em>` 是定义术语的语义强调，可视为合理例外，也可以考虑改为 `<strong>`。

---

## 三、Technical Review

### T1. Build 状态
**FAIL** -- `npm run build` (即 `tsc --noEmit && vite build`) 因 TypeScript 类型错误失败，共 11 个错误：

**错误 1** (Article.tsx L1):
```
'Conclusion' is declared but its value is never read.
```
Article.tsx 从 reacticle 导入 `Conclusion` 但从未使用（Conclusion 实际在 07-demo.tsx 中使用）。
**修复**：从 `Article.tsx` L1 的 import 中移除 `Conclusion`。将这行：
```tsx
import { Article, Hero, Lead, Summary, Raw, Conclusion } from "reacticle";
```
改为：
```tsx
import { Article, Hero, Lead, Summary, Raw } from "reacticle";
```

**错误 2-11** (3 个文件中共 10 处):
所有 CodeBlock 组件使用 `children` 传递代码内容，但 reacticle 0.2.6 的 CodeBlockProps 定义不接受 `children`，只能通过 `code` prop 传入：
```typescript
export interface CodeBlockProps {
    code?: string;
    language?: string;
    title?: string;
    showLineNumbers?: boolean;
    copyable?: boolean;
}
```

受影响的文件和行：
| # | 文件 | 行号 | 当前写法 |
|---|------|------|----------|
| 1 | 03-hardware.tsx | L113 | `<CodeBlock language="c" caption="MLX90614 温度读取">{"..."}</CodeBlock>` |
| 2 | 04-protocol.tsx | L92 | `<CodeBlock language="text" caption="8字节帧结构">{"..."}</CodeBlock>` |
| 3 | 04-protocol.tsx | L126 | `<CodeBlock language="python" caption="上行数据解析核心">{"..."}</CodeBlock>` |
| 4 | 04-protocol.tsx | L146 | `<CodeBlock language="text" caption="通行完整通信时序">{"..."}</CodeBlock>` |
| 5 | 05-face-recognition.tsx | L134 | `<CodeBlock language="python" caption="三级匹配入口">{"..."}</CodeBlock>` |
| 6 | 05-face-recognition.tsx | L152 | `<CodeBlock language="python" caption="dlib 128-d 嵌入匹配">{"..."}</CodeBlock>` |
| 7 | 05-face-recognition.tsx | L174 | `<CodeBlock language="python" caption="均匀 LBP 直方图">{"..."}</CodeBlock>` |
| 8 | 06-security.tsx | L104 | `<CodeBlock language="c" caption="STM32 防撬检测固件">{"..."}</CodeBlock>` |
| 9 | 06-security.tsx | L138 | `<CodeBlock language="python" caption="尾随检测">{"..."}</CodeBlock>` |
| 10 | 06-security.tsx | L191 | `<CodeBlock language="python" caption="时段检查（支持跨午夜）">{"..."}</CodeBlock>` |

**重要**：CodeBlockProps 使用的 prop 名是 `title` 而非 `caption`。当前所有 CodeBlock 都传了 `caption`，需要改为 `title`。

**修复**：将每个 `<CodeBlock language="X" caption="Y">{"...code..."}</CodeBlock>` 改为 `<CodeBlock language="X" title="Y" code={"...code..."} />`。

### T2. Section 索引连续性
**PASS** -- 01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 07，无缺失无跳号。

### T3. Subsection 编号一致性
**PASS** -- 检查每个 Section 内的 subsection：
- 01-overview: 1.1, 1.2, 1.3, 1.4, 1.5 -- 连续
- 02-architecture: 2.1, 2.2, 2.3 -- 连续
- 03-hardware: 3.1, 3.2, 3.3 -- 连续
- 04-protocol: 4.1, 4.2, 4.3, 4.4 -- 连续
- 05-face-recognition: 5.1, 5.2, 5.3, 5.4 -- 连续
- 06-security: 6.1, 6.2, 6.3, 6.4 -- 连续
- 07-demo: 7.1, 7.2, 7.3 -- 连续

一致使用 `N.M` 格式。

### T4. CodeBlock `code` prop vs children
**FAIL** -- 见 T1 详细分析。所有 10 处 CodeBlock 需要从 children 改为 `code` prop，且 `caption` 需改为 `title`。

### T5. Colophon
**PASS** -- Article.tsx L48-77 有完整的 colophon，使用 `<Raw>` + `<footer>` 标签，包含 "Made with beautiful-article · shannon theme" 及链接。位置在 Conclusion 之后，符合 colophon 约定。

---

## 四、总结

| 类别 | PASS | FAIL |
|------|------|------|
| Editorial | 4 | 2 (E2 plan 偏离, E6 多余文件) |
| Visual | 6 | 0 |
| Technical | 3 | 2 (T1 build 失败, T4 CodeBlock API) |

### 阻断性问题（必须修复才能发布）

1. **T1/T4**: 所有 CodeBlock 需要从 children + caption 改为 `code` + `title` prop，同时 Article.tsx 需移除未使用的 `Conclusion` import。当前 `npm run build` 完全失败，0 个 CodeBlock 能通过类型检查。涉及 4 个文件共 10 处修改。

2. **E6**: 删除 `article/sections/01-opening.tsx`（模板残留文件，有被他人误用的风险）。

### 高优先级

3. **E2**: plan.md 与文章内容的对齐。当前文章只覆盖了原 plan 约 40% 的内容（仅 PC 上位机部分），大量 STM32 底层协议细节缺失。需确认 plan.md 是否已过时待更新。

### 低优先级（建议）

4. 07-demo.tsx 中 "演示视频" 和 03-hardware.tsx 中 "实物照片" 的占位文本，如果是故意的则保留，否则填写或删除。
5. 07-demo.tsx Conclusion 中的 emoji 可考虑删去以更贴近工程文档语气。
6. 05-face-recognition.tsx L62 的 `<em>` 标签在中文语境下可能渲染为斜体，shannon 协议级禁用斜体，可考虑改为 `<strong>`。
