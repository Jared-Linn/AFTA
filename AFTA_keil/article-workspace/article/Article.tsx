import { Article, Hero, Lead, Raw } from "reacticle";
import { SectionOpening } from "./sections/01-opening";
import { SectionPhysical } from "./sections/02-physical";
import { SectionFrameProtocol } from "./sections/03-frame-protocol";
import { SectionISR } from "./sections/04-isr";
import { SectionCommands } from "./sections/05-commands";
import { SectionDrivers } from "./sections/06-drivers";
import { SectionTiming } from "./sections/07-timing";
import { SectionErrorHandling } from "./sections/08-error-handling";
import { SectionPCInterface } from "./sections/09-pc-interface";
import { SectionSystemArch } from "./sections/10-system-arch";
import { SectionFAQ } from "./sections/11-faq";
import { SectionCodeGuide } from "./sections/12-code-guide";

// Article.tsx is the ASSEMBLER — imports and orders Section components.
export function ArticleDoc() {
  return (
    <Article toc width="wide">
      <Hero
        title="基于 STM32F103VC 的多传感器与执行器控制系统"
        subtitle="PC 串口通信交互详解 —— 帧协议、驱动实现、全链路时序分析"
        meta={[
          { label: "实验", value: "04-串口通信实验" },
          { label: "MCU", value: "STM32F103VC" },
          { label: "通信", value: "USART 115200 8N1" },
        ]}
      />
      <Lead>
        本实验基于 STM32F103VC 微控制器，通过 USART 串口与 PC 通信，实现了红外测温
        （MLX90614）、光照检测（BH1750）、RGB 彩灯（WS2812）、舵机控制（SG90）
        四个功能模块的协调控制。PC 端通过 Python 脚本发送 8 字节定长帧，STM32 解析
        命令后执行对应操作并通过 printf 回传结果。本文从物理层、帧协议层、应用层三个
        维度，完整呈现串口通信的全链路设计与实现。
      </Lead>

      <SectionOpening />

      <SectionPhysical />
      <SectionFrameProtocol />
      <SectionISR />
      <SectionCommands />
      <SectionDrivers />
      <SectionTiming />
      <SectionErrorHandling />
      <SectionPCInterface />
      <SectionSystemArch />
      <SectionFAQ />
      <SectionCodeGuide />

      {/*
        ─── Colophon ───
        每篇 Beautiful Article 必须保留这一段，位置在 </Article> 之前、所有 Section /
        Conclusion 之后。它是文章的"印记"，告诉读者文章是用什么工作流生成的。
      */}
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
          · tufte theme
        </footer>
      </Raw>
    </Article>
  );
}


