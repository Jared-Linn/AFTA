import { Section, Subsection, CodeBlock, HighlightedCode, Raw } from "reacticle";

export function SectionISR() {
  return (
    <Section index="04" title="中断接收：ISR 帧缓冲区">
      <p>串口接收的硬实时要求决定了必须使用中断（而非轮询）。STM32 每收到一个字节即触发 <HighlightedCode code="USART1_IRQHandler" language="c" />，ISR 将字节填入帧缓冲区。</p>

      <Subsection title="中断服务函数">
        <CodeBlock code={`// usart.h
extern volatile uint8_t USART1_Rx_Frame[8];
extern volatile uint8_t USART1_Frame_Index;
extern volatile uint8_t USART1_Frame_Ready;

// usart.c
void USART1_IRQHandler(void) {
    if (USART_GetITStatus(USART1, USART_IT_RXNE) != RESET) {
        uint8_t Res = USART_ReceiveData(USART1);
        if (USART1_Frame_Index < 8)
            USART1_Rx_Frame[USART1_Frame_Index++] = Res;
        if (USART1_Frame_Index == 8)
            USART1_Frame_Ready = 1;
    }
}`} language="c"/>
      </Subsection>

      <Subsection title="volatile 关键字">
        <p><HighlightedCode code="volatile" language="c" /> 告知编译器：变量可能被"外部"（中断服务函数）修改，每次读取必须从内存地址取值。没有 volatile，编译器可能将 <HighlightedCode code="USART1_Frame_Ready" language="c" /> 优化为寄存器常量，导致主循环永远看不到 ISR 的修改。</p>
      </Subsection>

      <Subsection title="ISR 职责边界">
        <Raw title="ISR vs 主循环">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>职责</th><th style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>ISR</th><th style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>主循环</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>收字节填缓冲区</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☑</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☐</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>帧头尾校验</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☐</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☑</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>命令分发</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☐</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☑</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>驱动传感器</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☐（不能延时）</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☑</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>回传结果</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☐</td><td style={{padding:"6px 10px",textAlign:"center",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>☑</td></tr>
            </tbody>
          </table>
        </Raw>
      </Subsection>
    </Section>
  );
}
