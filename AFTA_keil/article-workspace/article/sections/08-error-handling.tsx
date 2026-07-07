import { Section, Subsection, CodeBlock, HighlightedCode } from "reacticle";

export function SectionErrorHandling() {
  return (
    <Section index="08" title="异常处理与鲁棒性">
      <p>嵌入式系统必须能在异常情况下持续运行——"丢帧但不崩溃"。</p>
      <Subsection title="帧头尾校验">
        <CodeBlock code={`if (USART1_Rx_Frame[0] == 0x55 && USART1_Rx_Frame[7] == 0xBB)`} language="c"/>
        <p>不满足条件则跳过处理，帧缓冲区被下一帧覆盖。自动丢弃。</p>
      </Subsection>
      <Subsection title="未知命令处理">
        <CodeBlock code={`default: printf("ERR:0x%02X\\r\\n", cmd); break;`} language="c"/>
      </Subsection>
      <Subsection title="双重数值限幅">
        <p>PC 端：<HighlightedCode code="max(0, min(90, angle))" language="python" /></p>
        <p>STM32：<HighlightedCode code="if (angle > 90) angle = 90;" language="c" /></p>
        <p>驱动层：<HighlightedCode code="if((duty < -90) || (duty > 90)) return;" language="c" /></p>
      </Subsection>
    </Section>
  );
}
