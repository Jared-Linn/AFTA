import { Section, Subsection, CodeBlock, Raw } from "reacticle";

export function SectionSystemArch() {
  return (
    <Section index="10" title="系统架构与代码结构">
      <Subsection title="工程目录">
        <CodeBlock code={`04-串口通信实验/
├── USER/    main.c + 启动文件
├── SYSTEM/  delay / sys / usart
├── HARDWARE/
│   ├── MLX90614/  SMBus 位操作
│   ├── BH1750/    SoftIIC
│   ├── WS2812/    归零码
│   ├── SteerGear/ TIM2_CH2 PWM
│   └── OLED/      SSD1306 驱动
├── CORE/    CMSIS + 启动文件
├── FWLIB/   标准外设库
└── uarttest/test.py`} language="text"/>
      </Subsection>

      <Subsection title="引脚资源">
        <Raw title="全部 GPIO 分配">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>引脚</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>功能</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>模式</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA0</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>WS2812</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>推挽输出</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA1</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>舵机 PWM (TIM2_CH2)</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>复用推挽</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA2</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>I2C SCL</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>开漏/推挽</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA3</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>I2C SDA</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>开漏/浮空</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA9</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USART1 TX</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>复用推挽</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PA10</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USART1 RX</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>浮空输入</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PB8/PB9</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>OLED SPI</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>推挽输出</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PE1-PE3</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>OLED 控制</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>推挽输出</td></tr>
            </tbody>
          </table>
        </Raw>
      </Subsection>
    </Section>
  );
}
