import { Article, Hero, Lead, Summary, Raw } from "reacticle";
import { SectionOverview } from "./sections/01-overview";
import { SectionArchitecture } from "./sections/02-architecture";
import { SectionHardware } from "./sections/03-hardware";
import { SectionProtocol } from "./sections/04-protocol";
import { SectionFaceRecognition } from "./sections/05-face-recognition";
import { SectionSecurity } from "./sections/06-security";
import { SectionDemo } from "./sections/07-demo";

export function ArticleDoc() {
  return (
    <Article toc width="wide">
      <Hero
        title="AFTA 智能门禁系统 — 技术报告"
        subtitle="基于 STM32 与 PC 上位机联动的 AI 人脸识别门禁系统"
        meta={[
          { label: "团队", value: "滇池学院 · 人工智能3班1组" },
          { label: "成员", value: "黄芳若宇、孙仲才、余俊毅、林秋萌" },
          { label: "日期", value: "2026-07-10" },
          { label: "版本", value: "v1.0" },
        ]}
      />
      <Lead>
        传统门禁系统长期面临身份伪造、缺乏健康筛查、记录不可追溯三大痛点。
        AFTA（AI-powered Face &amp; Temperature Access）融合人脸识别、非接触测温与分级权限管理，
        采用 STM32F103 + PC 双端联动架构，实现从人员检测到记录存档的完整安全通行闭环。
        本文从系统架构、硬件设计、通信协议、人脸识别多级降级策略、安全机制等维度，
        全面解析这一嵌入式 AI 系统的工程实践。
      </Lead>

      <Summary
        title="执行摘要"
        points={[
          "STM32 硬实时 + PC AI 推理双端架构，完成\"检测→识别→测温→控制→记录\"闭环",
          "四级检测自动降级（yuNet → YOLOX → ONNX → Haar）+ 两级识别递进（dlib → LBPH），保证所有环境可用",
          "物理防撬 + 视觉尾随检测 + 时段权限分级，构成纵深安全防护",
          "端到端响应 < 3 秒，体温精度 ±0.5°C，CSV 记录容量 1000 条",
        ]}
      />

      <SectionOverview />
      <SectionArchitecture />
      <SectionHardware />
      <SectionProtocol />
      <SectionFaceRecognition />
      <SectionSecurity />
      <SectionDemo />

      {/* ─── Colophon ─── */}
      <Raw title="">
        <footer
          style={{
            marginTop: "var(--ra-space-7, 3rem)",
            paddingTop: "var(--ra-space-4, 1rem)",
            borderTop: "1px solid var(--ra-color-border, currentColor)",
            color: "var(--ra-color-muted, inherit)",
            fontSize: "var(--ra-text-xs, 0.78rem)",
            textAlign: "center",
            letterSpacing: "0.02em",
            opacity: 0.85,
          }}
        >
          Made with{" "}
          <a
            href="https://github.com/ConardLi/garden-skills"
            target="_blank"
            rel="noopener noreferrer"
            style={{
              color: "inherit",
              textDecoration: "underline",
              textUnderlineOffset: "0.2em",
            }}
          >
            beautiful-article
          </a>{" "}
          · shannon theme
        </footer>
      </Raw>
    </Article>
  );
}
