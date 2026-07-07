import { Section, Subsection, CodeBlock, Raw } from "reacticle";

export function SectionPhysical() {
  return (
    <Section index="02" title="物理层：串口配置">
      <p>物理层决定了"怎么传字节"。PC 与 STM32 通过 USB 转 TTL 串口线连接，双方约定完全相同的串口参数。</p>

      <Subsection title="接线与参数">
        <Raw title="引脚配置表">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>引脚</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>功能</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>GPIO 模式</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA9</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USART1 TX</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>复用推挽输出 50MHz</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA10</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USART1 RX</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>浮空输入</td></tr>
            </tbody>
          </table>
        </Raw>
        <p>初始化参数：</p>
        <CodeBlock code={`USART_InitStructure.USART_BaudRate       = 115200;
USART_InitStructure.USART_WordLength     = USART_WordLength_8b;
USART_InitStructure.USART_StopBits       = USART_StopBits_1;
USART_InitStructure.USART_Parity         = USART_Parity_No;
USART_InitStructure.USART_Mode           = USART_Mode_Rx | USART_Mode_Tx;`} language="c"/>
        <p>每字节传输时间：<b>1/115200 x 10 ≈ 86.8 μs</b>，8 字节帧仅需 <b>0.7 ms</b>。</p>
      </Subsection>

      <Subsection title="中断优先级">
        <CodeBlock code={`NVIC_InitStructure.NVIC_IRQChannel                   = USART1_IRQn;
NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority  = 0;
NVIC_InitStructure.NVIC_IRQChannelSubPriority         = 0;
NVIC_InitStructure.NVIC_IRQChannelCmd                 = ENABLE;
USART_ITConfig(USART1, USART_IT_RXNE, ENABLE);`} language="c"/>
      </Subsection>

      <Subsection title="PC 端串口库">
        <p>my_uart 类自动遍历 COM 口，用户通过 port_index 选择：</p>
        <CodeBlock code={`class my_uart:
    def __init__(self, baud, timeout, port_index=0):
        self.port = self._find_port(port_index)
        self.ser = serial.Serial(port=self.port, baudrate=baud, timeout=timeout)
    def hex_send(self, data):
        if isinstance(data, list): send_data = bytes(data)
        self.ser.write(send_data)`} language="python"/>
      </Subsection>
    </Section>
  );
}
