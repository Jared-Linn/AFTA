import { Section, Subsection, CodeBlock, HighlightedCode, Raw } from "reacticle";

export function SectionDrivers() {
  return (
    <Section index="06" title="驱动实现详解">
      <p>四个外设模块共享同一组 STM32 GPIO 引脚，但使用截然不同的通信协议。</p>

      <Subsection title="MLX90614 红外测温 — SMBus 协议">
        <p>MLX90614 通过 SMBus（I<sup>2</sup>C 子集）通信，地址 0x00。PA2(SCL)、PA3(SDA) 配置为<b>开漏输出</b>，这是 I<sup>2</sup>C 标准模式。</p>
        <CodeBlock code={`void SMBus_Init() {
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_OD;  // 开漏
    SCL=1; SDA=1;
}
float SMBus_ReadTemp(void) {
    uint16_t raw = SMBus_ReadMemory(0x00, 0x07);
    return raw * 0.02 - 273.15;  // 开尔文转摄氏度
}`} language="c"/>
        <p>SMBus 协议要求 PEC 循环冗余校验，多项式 x<sup>8</sup> + x<sup>2</sup> + x + 1。</p>
      </Subsection>

      <Subsection title="BH1750 光照检测 — 嵌入式 SoftIIC">
        <p>BH1750 与 MLX90614 <b>共用同一组 I<sup>2</sup>C 总线</b>（PA2/PA3），地址不同（0x46 vs 0x00）。两者 GPIO 模式需求不同：</p>
        <Raw title="GPIO 模式对比">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>驱动</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>SCL 模式</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>SDA 模式</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>MLX90614 (SMBus)</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>开漏输出</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>开漏输出</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>BH1750 (SoftIIC)</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>推挽输出</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>写:开漏 / 读:浮空输入</td></tr>
            </tbody>
          </table>
        </Raw>
        <p>解决方案：每次 BH1750 操作前后切换 GPIO 模式。</p>
        <CodeBlock code={`void BH1750_ReadLight(void) {
    BH_I2C_Init();           // PA2,PA3 → 推挽
    BH1750_WriteCmd(0x20);   // 单次 H-分辨率测量
    Delay_ms(180);
    lux = BH1750_ReadData();
    BH_I2C_Restore();        // → 开漏（恢复 SMBus）
    return lux;
}`} language="c"/>
        <p><HighlightedCode code="BH_I2C_Restore()" language="c" /> 将引脚恢复为开漏，确保 MLX90614 的 SMBus 通信正常。</p>
      </Subsection>

      <Subsection title="WS2812 RGB 彩灯 — 归零码时序">
        <p>每位数据通过高低电平的持续时间区分 0 和 1。24 位顺序：G8R8B8。</p>
        <CodeBlock code={`// "1" 码：高 ~850ns → 低 ~400ns   "0" 码：高 ~400ns → 低 ~850ns
void WS2812_Set_1(void) {
    PORT->BSRR = PIN;  WS2812_Delay(5);  PORT->BRR = PIN;
}
// 复位：低 ≥ 50μs`} language="c"/>
        <p><b>关键陷阱</b>：延时函数不能使用 <HighlightedCode code="volatile" language="c" /> 关键字。volatile 导致每次循环读内存，慢 5-10 倍，时序超出 150ns 容差。</p>
        <CodeBlock code={`// ✅ 正确（非 volatile，寄存器操作）
void Delay(uint8_t n) { uint8_t i=n; do{;}while(--i); }
// ❌ 错误（volatile，内存操作，过慢）
void Delay(uint8_t n) { volatile uint8_t i=n; while(i--); }`} language="c"/>
      </Subsection>

      <Subsection title="舵机控制 — TIM2_CH2 PWM">
        <CodeBlock code={`// 72MHz ÷ (71999+1) = 1kHz → ARR=199 → 20ms (50Hz)
TIM2_PWM_Init(199, 71999);
// 角度：-90°(CCR=5,0.5ms)  0°(CCR=15,1.5ms)  +90°(CCR=25,2.5ms)
void SteerGear_PWM(int16_t duty) {
    TIM_SetCompare2(TIM2, 15 + duty / 9);
}`} language="c"/>
      </Subsection>
    </Section>
  );
}
