import { Section, Subsection, CodeBlock, HighlightedCode } from "reacticle";

export function SectionCommands() {
  return (
    <Section index="05" title="应用层：命令分发与执行">
      <p>主循环检测到 <HighlightedCode code="USART1_Frame_Ready" language="c" /> 后，校验帧头帧尾，通过 switch-case 分发到对应的处理函数。</p>

      <Subsection title="主循环调度">
        <CodeBlock code={`while (1) {
    if (USART1_Frame_Ready) {
        USART1_Frame_Ready = 0;
        USART1_Frame_Index = 0;
        if (Frame[0]==0x55 && Frame[7]==0xBB) {
            switch (Frame[1]) {
                case 0x00: // 读温度
                    printf("T:%.1fC\\r\\n", SMBus_ReadTemp());
                    break;
                case 0x01: // 读光照
                    printf("L:%uLx\\r\\n", BH1750_ReadLight());
                    break;
                case 0x02: // 设 RGB
                    WS2812_SetRGB(Frame[2],Frame[3],Frame[4]);
                    printf("RGB:OK (%02X%02X%02X)\\r\\n"...);
                    break;
                case 0x03: // 设舵机
                    SteerGear_PWM((int16_t)Frame[2]);
                    printf("SERVO:%d\\r\\n", Frame[2]);
                    break;
                case 0x04: // 关 RGB
                    WS2812_Off();
                    printf("RGB:OFF\\r\\n");
                    break;
            }
        }
    }
    // 自动刷新 OLED（每 200ms）
    Delay_ms(1);
}`} language="c"/>
      </Subsection>

      <Subsection title="printf 重定向">
        <CodeBlock code={`int fputc(int ch, FILE *f) {
    USART_SendData(USART1, ch);
    while (USART_GetFlagStatus(USART1, USART_FLAG_TC) == RESET);
    return ch;
}`} language="c"/>
        <p>轮询发送模式：每字节等待移位寄存器腾空。9 字节响应 ≈ 0.8ms，简单可靠。</p>
      </Subsection>

      <Subsection title="清零顺序的关键性">
        <p><HighlightedCode code="Frame_Ready" language="c" /> 和 <HighlightedCode code="Frame_Index" language="c" /> 必须在处理帧内容<b>之前</b>清零。这确保 ISR 在处理期间收到的新帧能被下一轮循环捕获。</p>
      </Subsection>
    </Section>
  );
}
