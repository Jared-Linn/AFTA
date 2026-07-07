import { Section, Subsection, CodeBlock, HighlightedCode, Raw } from "reacticle";

export function SectionCodeGuide() {
  return (
    <Section index="12" title="面向工程：模块化代码编写指南">
      <p>
        本章以"能复刻"为目标，按模块逐一讲解每个驱动从引脚配置到功能实现的代码编写步骤。
        每个模块都是独立的 .c/.h 文件对，最终由 main.c 统一调度。
      </p>

      <Subsection title="1. 串口中断框架 — 不让字节跑丢">
        <p><b>文件</b>：<HighlightedCode code="SYSTEM/usart/usart.c + usart.h" language="text" /></p>
        <p>
          串口是整个系统的通信命脉。选择<b>中断方式</b>而非轮询，是因为主循环还需要刷新 OLED、
          读取传感器，不能阻塞在等待串口上。
        </p>
        <p><b>Step 1</b>：声明全局变量（必须在 .h 中用 <HighlightedCode code="extern volatile" language="c" /> 导出）：</p>
        <CodeBlock code={`// usart.h
#define USART1_ITRX_ENABLE  1
extern volatile uint8_t  USART1_Rx_Frame[8];  // 帧缓冲区
extern volatile uint8_t  USART1_Frame_Index;   // 已收字节数
extern volatile uint8_t  USART1_Frame_Ready;   // 帧就绪标志`} language="c" />
        <p><b>Step 2</b>：初始化 USART1（PA9 TX, PA10 RX, 115200 8N1）：</p>
        <CodeBlock code={`// usart.c
void USART1_Configure(uint32_t baudrate) {
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_9;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF_PP;   // TX: 复用推挽
    GPIO_Init(GPIOA, &GPIO_InitStructure);
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_10;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IN_FLOATING; // RX: 浮空输入
    GPIO_Init(GPIOA, &GPIO_InitStructure);

    USART_InitStructure.USART_BaudRate = baudrate;       // 115200
    USART_InitStructure.USART_Mode = USART_Mode_Rx | USART_Mode_Tx;
    USART_Init(USART1, &USART_InitStructure);

    NVIC_InitStructure.NVIC_IRQChannel = USART1_IRQn;
    NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority = 0;
    NVIC_Init(&NVIC_InitStructure);
    USART_ITConfig(USART1, USART_IT_RXNE, ENABLE);       // 开接收中断
    USART_Cmd(USART1, ENABLE);
}`} language="c" />
        <p><b>Step 3</b>：写中断服务函数（ISR 只做一件事：收字节）：</p>
        <CodeBlock code={`// usart.c
void USART1_IRQHandler(void) {
    if (USART_GetITStatus(USART1, USART_IT_RXNE) != RESET) {
        uint8_t Res = USART_ReceiveData(USART1);
        if (USART1_Frame_Index < 8)
            USART1_Rx_Frame[USART1_Frame_Index++] = Res;
        if (USART1_Frame_Index == 8)
            USART1_Frame_Ready = 1;   // 通知主循环
    }
}`} language="c" />
        <p><b>Step 4</b>：在 main.c 中读取帧：</p>
        <CodeBlock code={`// main.c 主循环
if (USART1_Frame_Ready) {
    USART1_Frame_Ready = 0;
    USART1_Frame_Index = 0;           // 先清零，后处理
    if (Frame[0]==0x55 && Frame[7]==0xBB) {
        // 帧校验通过，按 Frame[1] 分发命令
    }
}`} language="c" />
      </Subsection>

      <Subsection title="2. MLX90614 红外测温 — 手写 SMBus">
        <p><b>文件</b>：<HighlightedCode code="HARDWARE/MLX90614/mlx90614.c + mlx90614.h" language="text" /></p>
        <p>MLX90614 使用 SMBus 协议通信（I<sup>2</sup>C 的子集），地址 0x00。我们通过软件
        模拟 SMBus 时序，使用 PA2(SCL) 和 PA3(SDA) 两根线。</p>
        <p><b>Step 1</b>：引脚初始化（开漏输出 — I<sup>2</sup>C 标准模式）：</p>
        <CodeBlock code={`// mlx90614.c
void SMBus_Init() {
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_2 | GPIO_Pin_3;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_OD;  // 开漏！
    GPIO_Init(GPIOA, &GPIO_InitStructure);
    SCL=1; SDA=1;  // 总线释放
}`} language="c" />
        <p><b>Step 2</b>：实现 I<sup>2</sup>C 基本时序（START / STOP / 发字节 / 收字节）：</p>
        <CodeBlock code={`// 产生 START 条件：SCL=1 时 SDA 下降沿
void SMBus_StartBit(void) {
    SDA_H();  SMBus_Delay(5);
    SCL_H();  SMBus_Delay(5);
    SDA_L();  SMBus_Delay(5);
    SCL_L();  SMBus_Delay(5);
}
// 发送一个字节，返回 ACK 状态（0=收到 ACK）
uint8_t SMBus_SendByte(uint8_t data) {
    for (uint8_t i=8; i; i--, data<<=1)
        SMBus_SendBit(data & 0x80);
    return SMBus_ReceiveBit();  // 读取从机应答
}`} language="c" />
        <p><b>Step 3</b>：读温度寄存器（0x07），换算公式：<HighlightedCode code="raw × 0.02 − 273.15" language="c" />：</p>
        <CodeBlock code={`float SMBus_ReadTemp(void) {
    uint16_t raw = SMBus_ReadMemory(0x00, 0x07);  // 读 RAM 地址 0x07
    return raw * 0.02 - 273.15;                     // 开尔文 → 摄氏度
}`} language="c" />
        <p><b>注意</b>：MLX90614 每帧含 PEC 校验字节，<HighlightedCode code="SMBus_ReadMemory" language="c" />
        会计算 CRC 并重试直到校验通过。这是 SMBus 协议的要求。</p>
      </Subsection>

      <Subsection title="3. BH1750 光照检测 — 共享 I2C 总线">
        <p><b>文件</b>：<HighlightedCode code="HARDWARE/BH1750/bh1750.c + bh1750.h" language="text" /></p>
        <p>BH1750 和 MLX90614 <b>共用同一组引脚</b>（PA2/PA3），但地址不同（0x46）。区别在于
        BH1750 的 SoftIIC 驱动需要切换推挽/开漏模式，而 SMBus 全程开漏。</p>
        <p><b>Step 1</b>：实现独立的 SoftIIC 位操作函数（以 BH_I2C_ 前缀避免冲突）：</p>
        <CodeBlock code={`// bh1750.c — 内嵌 SoftIIC
#define BH_SCL_H  GPIOA->BSRR = GPIO_Pin_2
#define BH_SDA_H  GPIOA->BSRR = GPIO_Pin_3
#define BH_SDA_I  (GPIOA->IDR & GPIO_Pin_3)

static void BH_SDA_OUT(void) {  // SDA → 开漏输出
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_OD;
    GPIO_Init(GPIOA, &GPIO_InitStructure);
}
static void BH_SDA_IN(void) {   // SDA → 浮空输入（读从机应答）
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA, &GPIO_InitStructure);
}`} language="c" />
        <p><b>Step 2</b>：实现 BH1750 专用写命令和读数据函数：</p>
        <CodeBlock code={`// 写一条命令（如 0x01=上电, 0x07=复位, 0x20=单次测量）
static void BH1750_WriteCmd(uint8_t cmd) {
    BH_I2C_Start();
    BH_I2C_Send_Byte(0x46 << 1);    // 地址 + 写
    BH_I2C_Wait_Ack();
    BH_I2C_Send_Byte(cmd);
    BH_I2C_Wait_Ack();
    BH_I2C_Stop();
    Delay_ms(10);
}
// 读 2 字节光照数据，除以 1.2 得到 lux 值
static uint16_t BH1750_ReadData(void) {
    BH_I2C_Start();
    BH_I2C_Send_Byte((0x46 << 1) | 1);  // 地址 + 读
    BH_I2C_Wait_Ack();
    uint8_t hi = BH_I2C_Read_Byte(1);    // ACK
    uint8_t lo = BH_I2C_Read_Byte(0);    // NACK
    BH_I2C_Stop();
    return ((uint16_t)hi << 8 | lo) / 1.2f;
}`} language="c" />
        <p><b>Step 3</b>：每次操作前后切换 GPIO 模式，用完恢复开漏给 SMBus 用：</p>
        <CodeBlock code={`void BH1750_ReadLight(void) {
    BH_I2C_Init();              // PA2,PA3 → 推挽
    BH1750_WriteCmd(0x20);      // 单次 H-分辨率
    Delay_ms(180);              // 等待测量
    uint16_t lux = BH1750_ReadData();
    BH_I2C_Restore();           // PA2,PA3 → 开漏（恢复 SMBus）
    return lux;
}`} language="c" />
      </Subsection>

      <Subsection title="4. WS2812 RGB 彩灯 — 纳秒级归零码">
        <p><b>文件</b>：<HighlightedCode code="HARDWARE/WS2812/WS2812.c + WS2812.h" language="text" /></p>
        <p>WS2812 通过单线归零码协议控制，每颗灯需要 24 位数据（G8R8B8），每位通过高低电平
        的持续时间区分 0 和 1。使用 PA0 作为数据线。</p>
        <p><b>Step 1</b>：延时函数——<b>绝不能加 volatile</b>：</p>
        <CodeBlock code={`// ✅ 正确写法：非 volatile，编译器用寄存器循环
// "1" 码：高 ~850ns → 低 ~400ns
// "0" 码：高 ~400ns → 低 ~850ns
static void WS2812_Delay(uint8_t nns) {
    uint8_t i = nns;
    do { ; } while(--i);
}
// ⚠️ 如果写成 volatile，循环慢 5-10 倍，灯不亮
static void WS2812_Set_1(void) {
    WS2812_PORT->BSRR = PIN;  WS2812_Delay(5);  WS2812_PORT->BRR = PIN;
}
static void WS2812_Set_0(void) {
    WS2812_PORT->BSRR = PIN;  WS2812_Delay(1);  WS2812_PORT->BRR = PIN;  WS2812_Delay(2);
}`} language="c" />
        <p><b>Step 2</b>：组装 24 位数据并发送：</p>
        <CodeBlock code={`void WS2812_SetRGB(uint8_t r, uint8_t g, uint8_t b) {
    uint32_t grb = ((uint32_t)g << 16) | ((uint32_t)r << 8) | b;
    WS2812_Reset();  // 先拉低 ≥50μs 复位
    for (int8_t i = 23; i >= 0; i--) {
        if (grb & (1UL << i))  WS2812_Set_1();
        else                   WS2812_Set_0();
    }
}
void WS2812_Off(void) { WS2812_SetRGB(0, 0, 0); }`} language="c" />
      </Subsection>

      <Subsection title="5. 舵机控制 — TIM2_CH2 PWM">
        <p><b>文件</b>：<HighlightedCode code="HARDWARE/SteerGear/SteerGear.c + SteerGear.h" language="text" /></p>
        <p>标准舵机需要 50Hz（周期 20ms）的 PWM 信号，脉宽 0.5ms~2.5ms 对应 -90°~+90°。
        使用 STM32 的 TIM2_CH2（PA1）输出 PWM。</p>
        <p><b>Step 1</b>：计算定时器参数：</p>
        <CodeBlock code={`/*
  SYSCLK = 72MHz
  PSC = 71999  → 72MHz / (71999+1) = 1kHz（1 次计数 = 1ms）
  ARR = 199    → (199+1) × 1ms = 20ms 周期
  CCR 值：
    5  → 0.5ms → -90°
    15 → 1.5ms →  0°
    25 → 2.5ms → +90°
*/`} language="c" />
        <p><b>Step 2</b>：初始化 TIM2_CH2：</p>
        <CodeBlock code={`void TIM2_PWM_Init(uint32_t arr, uint32_t psc) {
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM2, ENABLE);
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_AFIO, ENABLE);

    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_1;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF_PP;   // PA1 复用推挽
    GPIO_Init(GPIOA, &GPIO_InitStructure);

    TIM_TimeBaseStructure.TIM_Period = arr;             // 199
    TIM_TimeBaseStructure.TIM_Prescaler = psc;          // 71999
    TIM_TimeBaseInit(TIM2, &TIM_TimeBaseStructure);

    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;
    TIM_OCInitStructure.TIM_Pulse = 15;                 // 初始居中
    TIM_OC2Init(TIM2, &TIM_OCInitStructure);
    TIM_Cmd(TIM2, ENABLE);
}`} language="c" />
        <p><b>Step 3</b>：设置角度：</p>
        <CodeBlock code={`void SteerGear_PWM(int16_t duty) {  // duty = -90 ~ +90
    if (duty < -90 || duty > 90) return;
    TIM_SetCompare2(TIM2, 15 + duty / 9);
}`} language="c" />
      </Subsection>

      <Subsection title="6. main.c 主循环 — 调度一切">
        <p><b>文件</b>：<HighlightedCode code="USER/main.c" language="text" /></p>
        <p>main.c 是系统的"大脑"：上电后先初始化所有模块，然后进入循环交替执行<b>帧处理</b>
        和<b>自动刷新</b>。</p>
        <p><b>Step 1</b>：初始化顺序：</p>
        <CodeBlock code={`int main(void) {
    Delay_Init();
    USART1_Configure(115200);   // 串口必须最先初始化
    SMBus_Init();               // PA2,PA3 开漏（MLX90614 + BH1750 共享）
    BH1750_Init();              // 内嵌 SoftIIC
    WS2812_Init();              // PA0 推挽
    TIM2_PWM_Init(199, 71999);  // PA1 舵机 PWM
    OLED_Init();                // SPI 驱动 SSD1306
    OLED_Clear();               // 清屏`} language="c" />
        <p><b>Step 2</b>：主循环 — 帧处理 + 自动刷新：</p>
        <CodeBlock code={`    while (1) {
        // 帧处理（由 ISR 异步填入缓冲区）
        if (USART1_Frame_Ready) {
            USART1_Frame_Ready = 0;  USART1_Frame_Index = 0;
            if (Frame[0]==0x55 && Frame[7]==0xBB) {
                switch (Frame[1]) {
                    case 0x00: printf("T:%.1fC\\r\\n", SMBus_ReadTemp()); break;
                    case 0x01: printf("L:%uLx\\r\\n", BH1750_ReadLight()); break;
                    case 0x02: WS2812_SetRGB(Frame[2],Frame[3],Frame[4]); break;
                    case 0x03: SteerGear_PWM((int16_t)Frame[2]); break;
                    case 0x04: WS2812_Off(); break;
                }
            }
        }
        // 自动刷新 OLED（每 200ms）
        {   static uint16_t tick = 0;
            if (++tick >= 200) { tick = 0;
                sprintf(buf, "Temp:%5.1fC", SMBus_ReadTemp());
                OLED_Show_Str(8, 4, buf, 16);
                sprintf(buf, "Light:%4uLx", BH1750_ReadLight());
                OLED_Show_Str(8, 6, buf, 16);
            }
        }
        Delay_ms(1);
    }`} language="c" />
      </Subsection>

      <Subsection title="7. test.py — PC 端交互工具">
        <p><b>文件</b>：<HighlightedCode code="uarttest/test.py" language="text" /></p>
        <p>PC 端用 Python 通过串口发送 8 字节定长帧并接收响应。</p>
        <p><b>Step 1</b>：封装帧发送函数：</p>
        <CodeBlock code={`def send_frame(uart, cmd, data=None):
    if data is None: data = [0] * 5
    elif len(data) < 5: data = data + [0] * (5 - len(data))
    frame = [0x55, cmd] + data[:5] + [0xBB]
    uart.hex_send(frame)
    time.sleep(0.3)  # 等 STM32 处理并回传
    resp = uart.ser.read_all()
    if resp:
        print("  <<", resp.decode("utf-8", errors="ignore").strip())`} language="python" />
        <p><b>Step 2</b>：交互菜单：</p>
        <CodeBlock code={`def main():
    uart = my_uart(baud=115200, port_index=0)
    while True:
        inp = input("> ").strip().split()
        c = inp[0].lower()
        if   c == "t":   send_frame(uart, 0x00)
        elif c == "l":   send_frame(uart, 0x01)
        elif c == "r" and len(inp)>=4:
            send_frame(uart, 0x02, [int(inp[1]),int(inp[2]),int(inp[3])])
        elif c == "s" and len(inp)>=2:
            send_frame(uart, 0x03, [int(inp[1])])
        elif c == "off": send_frame(uart, 0x04)`} language="python" />
      </Subsection>

      <Subsection title="8. 工程文件配置 — UVPROJX">
        <p>在 Keil uVision 中需要配置三项：</p>
        <p><b>1. Include Paths</b>（C/C++ → Include Paths）：</p>
        <CodeBlock code={`..\\CORE;..\\FWLIB\\inc;..\\SYSTEM\\delay;..\\SYSTEM\\sys;..\\SYSTEM\\usart;
..\\USER;..\\HARDWARE\\MLX90614;..\\HARDWARE\\OLED;..\\HARDWARE\\BH1750;
..\\HARDWARE\\WS2812;..\\HARDWARE\\SteerGear`} language="text" />
        <p><b>2. 源文件分组</b>（Project → Manage → Components）：</p>
        <CodeBlock code={`HARDWARE 组添加：
  mlx90614.c   oled.c   bh1750.c   WS2812.c   SteerGear.c`} language="text" />
        <p><b>3. 启用 MicroLIB</b>（Target → Code Generation → Use MicroLIB），
        否则 printf 不支持浮点数。</p>
      </Subsection>

      <Subsection title="9. 复刻检查清单">
        <Raw title="完成每一个步骤后打勾">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>#</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>模块</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>关键文件</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>1</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USART1 中断接收</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>usart.c/h — 8 字节帧缓冲区 + ISR</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>2</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>MLX90614 SMBus</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>mlx90614.c/h — 开漏位操作 + PEC 校验</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>3</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>BH1750 SoftIIC</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>bh1750.c/h — 推挽/开漏切换 + 总线恢复</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>4</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>WS2812 归零码</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>WS2812.c/h — 非 volatile 延时 + 24 位 GRB</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>5</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>舵机 PWM</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>SteerGear.c/h — TIM2_CH2 50Hz</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>6</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>OLED 显示</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>oled.c/h/font.h — SPI 驱动 SSD1306</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>7</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>主循环调度</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>main.c — switch-case + 200ms 自动刷新</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>8</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>PC 端工具</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>test.py — send_frame + 交互菜单</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>9</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>Keil 工程配置</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>Test.uvprojx — IncludePath + MicroLIB</td></tr>
            </tbody>
          </table>
        </Raw>
      </Subsection>
    </Section>
  );
}
