# 基于 STM32F103VC 的多传感器与执行器控制系统 — PC 串口通信详解

> **来源**：04-串口通信实验 / 技术报告 + PC与单片机通信交互详解
> **领域**：嵌入式系统 · STM32 · USART 串口通信

---

## 第一部分：技术报告

### 1 概述

本系统基于 **STM32F103VC** 微控制器，通过 **USART 串口**与 PC 通信，实现了四个功能模块的协调控制：

| 功能 | 传感器/执行器 | 通信协议 | GPIO |
|------|-------------|---------|------|
| 红外测温 | MLX90614 | SMBus (I2C) | PA2(SCL), PA3(SDA) |
| 光照检测 | BH1750 | I2C (嵌入式 SoftIIC) | PA2(SCL), PA3(SDA) |
| RGB 彩灯 | WS2812 | 单线归零码 | PA0 |
| 舵机控制 | SG90 等标准舵机 | PWM (50Hz) | PA1 (TIM2_CH2) |
| OLED 显示 | SSD1306 | SPI (4-wire) | PB8,PB9,PE1,PE2,PE3 |

PC 端通过 Python 脚本 test.py 发送 8 字节定长帧（帧头 0x55，帧尾 0xBB），STM32 解析命令后执行对应操作并通过 printf 回传结果。

---

### 2 系统架构与代码结构

#### 2.1 工程目录

```
04-串口通信实验/
├── USER/              main.c + 启动文件
├── SYSTEM/            delay / sys / usart（中断帧接收）
├── HARDWARE/
│   ├── MLX90614/      红外测温（SMBus 位操作）
│   ├── BH1750/        光照检测（独立 SoftIIC 位操作）
│   ├── WS2812/        RGB 彩灯（归零码时序）
│   ├── SteerGear/     舵机（TIM2_CH2 PWM）
│   └── OLED/          SSD1306 驱动
├── CORE/              CMSIS 核心 + 启动文件
├── FWLIB/             STM32 标准外设库
└── uarttest/
    └── test.py        PC 端交互工具
```

#### 2.2 main.c 主循环逻辑

main() 的执行流程分为三个阶段：

**第一阶段 — 初始化**：
```c
Delay_Init();                     // 系统时钟延时
USART1_Configure(115200);          // 串口 115200 8N1
SMBus_Init();                      // MLX90614 SMBus (PA2,PA3 开漏)
BH1750_Init();                     // BH1750 初始化
WS2812_Init();                     // WS2812 (PA0 推挽)
TIM2_PWM_Init(199, 71999);         // 舵机 PWM 50Hz (PA1 AF_PP)
OLED_Init();                       // OLED 显示
```

**第二阶段 — 主循环**：每次迭代检查 USART1_Frame_Ready 标志，收到完整帧后进入 switch-case 分发。

**第三阶段 — 自动刷新**：每 200ms 自动更新 OLED 上的温度和光照值，即使没有 PC 指令也能看到最新数据。

#### 2.3 串口帧协议

采用 **8 字节定长帧**，中断接收：

```
[0]    [1]    [2]    [3]    [4]    [5]    [6]    [7]
0x55   CMD    D0     D1     D2     D3     D4     0xBB
├─ 帧头    └─ 命令   └─ 数据负载（5 字节）     └─ 帧尾
```

| CMD | 功能 | 数据负载 | STM32 响应 |
|-----|------|---------|-----------|
| 0x00 | 读温度 | 忽略 | T:25.3C |
| 0x01 | 读光照 | 忽略 | L:1234Lx |
| 0x02 | 设 RGB | R,G,B | RGB:OK (FF0000) |
| 0x03 | 设舵机 | 角度(0~90) | SERVO:45 |
| 0x04 | 关 RGB | 忽略 | RGB:OFF |

---

### 3 各模块实现详解

#### 3.1 串口中断接收（USART）

**文件**：SYSTEM/usart/usart.c + usart.h

使用 **USART1 接收中断**（USART_IT_RXNE），在 ISR 中逐字节填入 USART1_Rx_Frame[8] 环形数组，填满 8 字节后置 USART1_Frame_Ready = 1。

```c
void USART1_IRQHandler(void)
{
    uint8_t Res = USART_ReceiveData(USART1);
    if(USART1_Frame_Index < 8)
        USART1_Rx_Frame[USART1_Frame_Index++] = Res;
    if(USART1_Frame_Index == 8)
        USART1_Frame_Ready = 1;    // 通知主循环处理
}
```

主循环在 Delay_ms(1) 的间隙检测该标志，读取后将索引清零。这种中断+轮询的模式保证：**PC 随时发帧都不会丢字节**，且主循环不被阻塞。

**注意**：USART1_Rx_Frame、Frame_Index、Frame_Ready 均声明为 volatile，防止编译器优化掉 ISR 与主循环之间的共享变量。

#### 3.2 红外测温（MLX90614）

**文件**：HARDWARE/MLX90614/mlx90614.c + mlx90614.h

MLX90614 通过 **SMBus 协议**（System Management Bus，I2C 的子集）通信，芯片地址 0x00。

关键实现：

**SMBus_Init**：将 PA2(SCL)、PA3(SDA) 配置为**开漏输出**（Open-Drain）。开漏是 I2C/SMBus 的标准模式——多个设备共用总线时，任意设备都可以将 SDA 拉低（线与），不会短路。

**SMBus_ReadTemp**：调用 SMBus_ReadMemory(0x00, 0x07) 读取 RAM 地址 0x07 处的目标温度寄存器。返回的 16 位原始值换算公式为 Raw × 0.02 - 273.15（开尔文转摄氏度）。

**PEC 校验**：SMBus 协议要求循环冗余校验（Packet Error Code）。PEC_Calculation 实现了多项式 x⁸ + x² + x + 1 的计算，确保传输可靠性。

#### 3.3 光照检测（BH1750）

**文件**：HARDWARE/BH1750/bh1750.c + bh1750.h

BH1750 与 MLX90614 **共用同一组 I2C 总线**（PA2/PA3），但地址不同（BH1750 为 0x46）。这是本文最关键的集成点。

**软 I2C 实现**：BH1750 驱动**内嵌了完整的 SoftIIC 位操作函数**（BH_I2C_Start/Stop/Send/Read/Ack），不依赖 MLX90614 的 SMBus 驱动。这样做是因为两者的 GPIO 模式不同：

| 驱动 | SCL 模式 | SDA 模式 |
|------|---------|---------|
| MLX90614 (SMBus) | 开漏输出 | 开漏输出 |
| BH1750 (SoftIIC) | 推挽输出 | 写:开漏 / 读:浮空输入 |

为避免冲突，每次 BH1750 操作前后都会切换 GPIO 模式：

```c
void BH1750_ReadLight(void)
{
    BH_I2C_Init();              // PA2,PA3 → 推挽（SoftIIC 模式）
    BH1750_WriteCmd(0x20);      // 启动单次 H-分辨率测量
    Delay_ms(180);              // 等待测量完成（≥120ms）
    lux = BH1750_ReadData();    // 读取 2 字节
    BH_I2C_Restore();           // PA2,PA3 → 开漏（恢复 SMBus 模式）
    return lux;
}
```

**BH_I2C_Restore** 将引脚恢复为开漏输出，确保后续 MLX90614 的 SMBus 通信正常。

#### 3.4 WS2812 RGB LED

**文件**：HARDWARE/WS2812/WS2812.c + WS2812.h

WS2812 使用**单线归零码协议**：每位数据通过高低电平的持续时间来区分 0 和 1。

```
"1" 码：高电平 ~850ns → 低电平 ~400ns
"0" 码：高电平 ~400ns → 低电平 ~850ns
复位：低电平 ≥ 50μs
```

24 位数据按照 **G8R8B8** 顺序发送（绿-红-蓝各 8 位）。

**时序精度的关键**：延时函数不能使用 volatile 变量。参考例程直接使用裸循环：

```c
static void WS2812_Delay(uint8_t nns)
{
    uint8_t i = nns;
    do { ; } while(--i);       // 无 volatile，编译器优化为寄存器操作
}
```

如果将 i 声明为 volatile，每次循环都会从内存读写，速度慢 5-10 倍，导致时序超出 WS2812 的 150ns 容差，灯不亮。

#### 3.5 舵机控制（SteerGear）

**文件**：HARDWARE/SteerGear/SteerGear.c + SteerGear.h

舵机通过 **TIM2_CH2 (PA1) PWM** 控制，频率要求 **50Hz (周期 20ms)**。

**TIM2 配置计算**：

```
72MHz ÷ (71999 + 1) = 1kHz  (定时器计数频率)
ARR = 199  →  (199 + 1) / 1kHz = 20ms  (PWM 周期)
```

**角度映射**：标准舵机的脉冲宽度范围为 0.5ms(-90°) ~ 1.5ms(0°) ~ 2.5ms(+90°)。换算为 TIM2 的 CCR 值：

```
CCR = 15 + angle / 9
  angle = -90 → CCR = 5  → 脉宽 0.5ms
  angle =   0 → CCR = 15 → 脉宽 1.5ms
  angle = +90 → CCR = 25 → 脉宽 2.5ms
```

PC 端发送角度值 0~90，对应实际的舵机转动范围。

#### 3.6 OLED 显示（SSD1306）

**文件**：HARDWARE/OLED/oled.c + oled.h + oledfont.h

SSD1306 通过 SPI 4-wire 接口驱动：

| 引脚 | 功能 | GPIO |
|------|------|------|
| MOSI | 数据输入 | PB8 |
| CLK  | 时钟 | PB9 |
| DC   | 数据/命令选择 | PE1 |
| RES  | 复位 | PE2 |
| CS   | 片选 | PE3 |

显示布局（128×64 分辨率，16×16 字体）：

```
HongWai CeWen    ← 行0 (y=0)
AI-3-1           ← 行2 (y=2)
Temp:  25.3C     ← 行4 (y=4) 动态更新
Light: 1234Lx    ← 行6 (y=6) 动态更新
```

OLED_Show_Str 函数自动区分 ASCII 字符（8×16）和中文字符（16×16），中文字库存储在 oledfont.h 中，以 GBK 编码索引。

---

### 4 PC 端交互工具（test.py）

**文件**：uarttest/test.py

基于 my_uart 串口库实现交互式控制：

```python
def send_frame(uart, cmd, data=None):
    # 构造 8 字节帧
    frame = [0x55, cmd] + data[:5] + [0xBB]
    uart.hex_send(frame)
    time.sleep(0.3)          # 等待 STM32 处理
    resp = uart.ser.read_all()
```

支持命令：

| 输入 | 功能 |
|------|------|
| t | 读取温度 |
| l | 读取光照 |
| r 255 0 0 | 设置 RGB 为红色 |
| s 45 | 舵机转 45° |
| off | 关闭彩灯 |
| auto | 自动循环读温+光 |

---

### 5 常见问题与调试

#### 5.1 编译错误 BH1750_Addr undefined

**原因**：头文件被工具重复追加，旧的 BH1750_ADDR（全大写）和新的 BH1750_Addr 同时存在，但第二个 #ifndef 因宏已定义而被跳过。
**解决**：清理头文件，保留一份正确的定义。

#### 5.2 OLED 中文不显示

**原因**：Keil ARMCC 要求源文件为 **ANSI (GBK)** 编码，中文字符的 GBK 编码必须与 oledfont.h 中的 Index[2] 数组匹配。使用 UTF-8 编码时，汉字被存储为 3 字节序列，与 GBK 的 2 字节索引不匹配。
**解决**：将 .c 文件另存为 ANSI 编码。

#### 5.3 WS2812 不亮

**原因**：延时函数使用了 volatile 关键字，导致时序过慢。
**解决**：移去 volatile，使用与参考例程完全相同的 do{}while(--i) 结构。

#### 5.4 BH1750 和 MLX90614 共用 I2C 总线

**关键**：两者地址不同（0x46 vs 0x00），物理上可共享总线。但 SMBus 使用开漏模式，BH1750 的 SoftIIC 需要推挽模式。解决方案是每次 BH1750 操作前后切换 GPIO 模式，用 BH_I2C_Restore() 恢复为开漏。

---

### 6 引脚资源汇总

| 引脚 | 功能 | 模式 | 归属 |
|------|------|------|------|
| PA0 | WS2812 数据 | 推挽输出 | RGB LED |
| PA1 | TIM2_CH2 PWM | 复用推挽 | 舵机 |
| PA2 | I2C SCL | 开漏/推挽 | MLX90614 + BH1750 |
| PA3 | I2C SDA | 开漏/浮空 | MLX90614 + BH1750 |
| PA9 | USART1 TX | 复用推挽 | 串口 |
| PA10 | USART1 RX | 浮空输入 | 串口 |
| PB8 | OLED MOSI | 推挽输出 | OLED |
| PB9 | OLED CLK | 推挽输出 | OLED |
| PE1 | OLED DC | 推挽输出 | OLED |
| PE2 | OLED RES | 推挽输出 | OLED |
| PE3 | OLED CS | 推挽输出 | OLED |

---

## 第二部分：PC 与单片机通信交互详解

### 1 通信架构概览

```
┌─────────────────────┐         ┌──────────────────────────────┐
│       PC 端          │         │        STM32F103VC           │
│                     │         │                              │
│  test.py            │  USB    │  USART1 (PA9 TX, PA10 RX)    │
│  my_uart.py         │ ──────→ │  115200 8N1                  │
│  Python 3           │  UART   │  IRQ → 帧缓冲区 → 主循环     │
│                     │ ←────── │  printf → 串口发送           │
└─────────────────────┘         └──────────────────────────────┘
```

整个通信链路分为三层：

| 层次 | PC 端 | STM32 端 |
|------|-------|---------|
| **物理层** | USB 转 TTL 串口线 | USART1 外设 (PA9 TX, PA10 RX) |
| **帧协议层** | send_frame() 构造 8 字节帧 | ISR 逐字节接收，Frame_Ready 通知 |
| **应用层** | 交互菜单 → 发送命令 → 打印响应 | switch-case 分发 → 传感器/执行器 → printf 回显 |

---

### 2 物理层：串口配置

#### 2.1 STM32 端（usart.c）

**引脚配置**：
- PA9：USART1 TX，复用推挽输出 50MHz
- PA10：USART1 RX，浮空输入

**参数配置**（USART1_Configure(115200)）：

```c
USART_InitStructure.USART_BaudRate       = 115200;
USART_InitStructure.USART_WordLength     = USART_WordLength_8b;   // 8 位数据
USART_InitStructure.USART_StopBits       = USART_StopBits_1;      // 1 位停止位
USART_InitStructure.USART_Parity         = USART_Parity_No;       // 无校验
USART_InitStructure.USART_HardwareFlowControl = USART_HardwareFlowControl_None;
USART_InitStructure.USART_Mode           = USART_Mode_Rx | USART_Mode_Tx; // 双工
```

**中断优先级**（NVIC）：
```c
NVIC_InitStructure.NVIC_IRQChannel                   = USART1_IRQn;
NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority  = 0;  // 主优先级 0（最高）
NVIC_InitStructure.NVIC_IRQChannelSubPriority         = 0;  // 子优先级 0
NVIC_InitStructure.NVIC_IRQChannelCmd                 = ENABLE;
```

开启 USART_IT_RXNE 中断——每当 USART 收到一个字节，硬件自动触发中断。

#### 2.2 PC 端（my_uart.py）

**自动串口发现**：遍历 serial.tools.list_ports.comports()，列出所有可用串口，用户通过 port_index 选择（默认第 0 个）。

```python
def __init__(self, baud, timeout, port_index=0):
    self.port = self._find_port(port_index)
    self.ser = serial.Serial(
        port=self.port,
        baudrate=baud,    # 115200
        timeout=timeout    # 3 秒超时
    )
```

**hex_send 方法**：支持三种输入格式——字符串 "55 00 BB"、列表 [0x55, 0x00, 0xBB]、字节 b'\x55\x00\xBB'，统一转换为 bytes 后通过 self.ser.write() 发送，并在终端打印 HEX 格式的 TX 日志。

---

### 3 帧协议层：8 字节定长帧

#### 3.1 协议设计

选择 **8 字节定长帧**而非不定长协议（如 AT 指令或 JSON），原因有三：

1. **ISR 简单确定**：填满 8 字节即为一帧，无需检测帧尾或超时
2. **实时性好**：8 字节 @115200 ≈ 0.7ms 即可收完一帧
3. **内存占用小**：仅需 8 字节缓冲区 + 1 字节索引

帧格式：

```
  Byte 0      Byte 1      Byte 2-6      Byte 7
┌─────────┬─────────────┬─────────────┬─────────┐
│  0x55   │    CMD      │   DATA[5]   │  0xBB   │
│  帧头   │  命令码     │  数据负载   │  帧尾   │
└─────────┴─────────────┴─────────────┴─────────┘
```

命令表：

| CMD | 功能 | DATA[0..4] | STM32 响应 |
|-----|------|-----------|-----------|
| 0x00 | 读温度 | 忽略 | T:25.3C\r\n |
| 0x01 | 读光照 | 忽略 | L:1234Lx\r\n |
| 0x02 | 设 RGB | R, G, B, 0, 0 | RGB:OK (FF0000)\r\n |
| 0x03 | 设舵机 | angle[0..90], 0,0,0,0 | SERVO:45\r\n |
| 0x04 | 关 RGB | 忽略 | RGB:OFF\r\n |

**帧头 0x55 / 帧尾 0xBB 的选取理由**：
- 0x55 = 0b1010101，在串口上产生均匀的方波，方便示波器观察
- 0xBB = 10111011，与 0x55 有显著差异，降低误判率

#### 3.2 PC 端构造帧：send_frame()

```python
def send_frame(uart, cmd, data=None):
    # 补齐数据负载为 5 字节
    if data is None:
        data = [0] * 5
    elif len(data) < 5:
        data = data + [0] * (5 - len(data))

    # 构造 8 字节帧
    frame = [0x55, cmd] + data[:5] + [0xBB]

    # 发送
    uart.hex_send(frame)

    # 等待 STM32 处理 + 回传
    time.sleep(0.3)           # 300ms 等待
    resp = uart.ser.read_all()
    if resp:
        text = resp.decode("utf-8", errors="ignore").strip()
        print(f"  << {text}")
    else:
        print("  << (no response)")
```

关键细节：
- data[:5] 截断保证最多 5 字节，防止越界
- time.sleep(0.3) 给 STM32 留出足够时间完成传感器读取 + printf 回传
- read_all() 读取缓冲区中的所有数据，兼容响应长度不定

#### 3.3 STM32 端接收帧：中断服务函数

```c
// usart.h — 全局变量声明
extern volatile uint8_t USART1_Rx_Frame[8];   // 帧缓冲区
extern volatile uint8_t USART1_Frame_Index;    // 当前已收字节数 (0~8)
extern volatile uint8_t USART1_Frame_Ready;    // 帧就绪标志

// usart.c — 中断服务函数
void USART1_IRQHandler(void)
{
    if (USART_GetITStatus(USART1, USART_IT_RXNE) != RESET)
    {
        uint8_t Res = USART_ReceiveData(USART1);

        if (USART1_Frame_Index < 8)
        {
            USART1_Rx_Frame[USART1_Frame_Index++] = Res;
        }
        if (USART1_Frame_Index == 8)
        {
            USART1_Frame_Ready = 1;   // 通知主循环帧已收齐
        }
    }
}
```

**为什么用 volatile？**——这三个变量在 ISR 中写入、在主循环中读取。没有 volatile，编译器可能将 USART1_Frame_Ready 优化为寄存器常量，主循环永远看不到 ISR 的修改。

**为什么 ISR 不处理帧内容？**——中断服务应短小快速。传感器读取（如 BH1750 需 180ms 延时）放在中断里会阻塞整个系统。ISR 只负责"收齐字节"，主循环负责"理解命令"。

**帧同步丢失的处理**：如果 PC 发送了 7 个字节后中断，然后再发 1 个字节，ISR 会把这 1 个字节当作新帧的第 8 个字节，导致 Frame_Ready=1 但内容错误。主循环通过检查 [0]==0x55 && [7]==0xBB 过滤无效帧。更完善的方案需要超时重同步，但对本项目的简单协议已足够。

---

### 4 应用层：命令分发与响应

#### 4.1 主循环调度逻辑

```c
while (1)
{
    // ---- 步骤 A：检查串口帧 ----
    if (USART1_Frame_Ready)
    {
        USART1_Frame_Ready = 0;     // 清除标志（必须在读取数据前清零）
        USART1_Frame_Index = 0;     // 重置索引，准备接收下一帧

        // 帧头尾校验
        if (USART1_Rx_Frame[0] == 0x55 && USART1_Rx_Frame[7] == 0xBB)
        {
            uint8_t cmd = USART1_Rx_Frame[1];
            switch (cmd)
            {
                case 0x00: /* 读温度 */     break;
                case 0x01: /* 读光照 */     break;
                case 0x02: /* 设 RGB */     break;
                case 0x03: /* 设舵机 */     break;
                case 0x04: /* 关 RGB */     break;
                default:   printf("ERR:..."); break;
            }
        }
    }

    // ---- 步骤 B：自动刷新 OLED（每 200ms） ----
    {
        static uint16_t tick = 0;
        if (++tick >= 200)
        {
            tick = 0;
            // 读取温度 + 光照，更新 OLED 显示
        }
    }

    Delay_ms(1);  // 1ms 轮询间隔
}
```

**注意**：Frame_Ready 和 Frame_Index 必须在读取帧内容之后立即清零，且**先清零再处理**。原因：清零到处理之间 ISR 可能又收到新的一帧，但处理完当前帧后会立即回到循环顶部检查标志，不会错过新帧。如果先处理再清零，处理期间收到的字节可能破坏当前帧数据。

#### 4.2 各命令的处理细节

**命令 0x00 — 读温度**

```c
case 0x00:
    temperature = SMBus_ReadTemp();           // 读取 MLX90614（~10ms）
    printf("T:%.1fC\r\n", temperature);       // 回显给 PC
    sprintf(disp_buf, "Temp:%5.1fC", temperature);
    OLED_Show_Str(8, 4, disp_buf, 16);        // 更新 OLED
    break;
```

**命令 0x01 — 读光照**

```c
case 0x01:
    light_lux = BH1750_ReadLight();           // 耗时 ~180ms（含测量等待）
    printf("L:%uLx\r\n", light_lux);
    sprintf(disp_buf, "Light:%4uLx", light_lux);
    OLED_Show_Str(8, 6, disp_buf, 16);
    break;
```

**重要**：BH1750_ReadLight() 内部有 Delay_ms(180)。在此期间，USART ISR 仍然可以接收字节（中断不阻塞），但主循环暂停处理新帧。这就是为什么 PC 端 send_frame 中需要 time.sleep(0.3) 来等待。

**命令 0x02 — 设置 RGB**

```c
case 0x02:
    WS2812_SetRGB(
        USART1_Rx_Frame[2],   // R
        USART1_Rx_Frame[3],   // G
        USART1_Rx_Frame[4]    // B
    );
    printf("RGB:OK (%02X%02X%02X)\r\n",
           USART1_Rx_Frame[2],
           USART1_Rx_Frame[3],
           USART1_Rx_Frame[4]);
    break;
```

**命令 0x03 — 设置舵机**

```c
case 0x03:
{
    int16_t angle = (int16_t)USART1_Rx_Frame[2];
    if (angle > 90) angle = 90;
    SteerGear_PWM(angle);
    printf("SERVO:%d\r\n", angle);
    break;
}
```

**命令 0x04 — 关闭 RGB**

```c
case 0x04:
    WS2812_Off();
    printf("RGB:OFF\r\n");
    break;
```

#### 4.3 响应回传机制：printf → USART

STM32 通过 printf 将响应字符串发送回 PC。printf 的底层由 fputc 重定向实现：

```c
int fputc(int ch, FILE *f)
{
    USART_SendData(USART1, ch);
    while (USART_GetFlagStatus(USART1, USART_FLAG_TC) == RESET);  // 等待发送完成
    return ch;
}
```

这是 **轮询发送** 模式：每发一个字节都等待移位寄存器腾空。相比中断发送（TXE 中断），轮询发送在主循环中会阻塞 9 字节 × (每位 8.68μs) ≈ 78μs，但对于本应用完全可以接受。优点是实现简单，无需额外缓冲区。

---

### 5 时序分析

#### 5.1 单次命令交互时序

以 t（读温度）为例：

```
PC                                     STM32
 │                                       │
 ├─ 用户输入 "t"                         │
 ├─ send_frame(0x00)                     │
 │   └─ TX: 55 00 00 00 00 00 00 BB      │
 │                                       ├─ ISR: 收第 1 字节 → Frame[0]=0x55
 │                                       ├─ ISR: 收第 2 字节 → Frame[1]=0x00
 │                                       ├─ ISR: ...
 │                                       ├─ ISR: 收第 8 字节 → Frame_Ready=1
 │                                       ├─ 主循环检测到 Frame_Ready
 │                                       ├─ 校验通过, cmd=0x00
 │                                       ├─ SMBus_ReadTemp() (约 10ms)
 │                                       ├─ printf("T:25.3C\r\n")
 │                                       │   └─ TX: 54 3A 32 35 2E 33 43 0D 0A
 │  ← 收到 9 字节                         │
 ├─ print("<< T:25.3C")                  │
```

**关键时间点**：
- 帧传输：8 字节 × (1/115200 × 10bit) ≈ **0.7ms**
- STM32 处理：SMBus 读取 ≈ **10ms**
- 响应传输：9 字节 × 87μs ≈ **0.8ms**
- PC 等待 time.sleep(0.3)：**300ms**（含安全余量）

对于光照命令（180ms 测量延时），总耗时 ≈ 0.7 + 180 + 0.8 + 300 ≈ **481ms**。

#### 5.2 自动刷新时序（OLED 更新）

```
主循环每次迭代耗时：约 1ms (Delay_ms(1)) + 零星检查开销
每 200 次迭代 → 200ms 触发自动刷新
自动刷新：
    SMBus_ReadTemp()  ≈  10ms
    BH1750_ReadLight() ≈ 180ms  ← 这期间新帧仍然可通过 ISR 接收！
    合计 ≈ 190ms
```

**注意**：自动刷新中的 BH1750 180ms 延时会**延迟** PC 命令的处理。如果 PC 在这 180ms 内发了帧，ISR 会正常接收，但主循环要等自动刷新完成才会处理该帧。PC 端的 300ms 等待已经考虑了这种情况。

---

### 6 异常处理与鲁棒性

#### 6.1 帧头尾校验

```c
if (USART1_Rx_Frame[0] == 0x55 && USART1_Rx_Frame[7] == 0xBB)
```

如果 PC 端在发送过程中掉线重连、或发送了错误的字节序列，该条件不成立，主循环跳过处理，帧缓冲区被下一帧覆盖。相当于"丢帧但不崩溃"。

#### 6.2 未知命令处理

```c
default:
    printf("ERR:0x%02X\r\n", cmd);
    break;
```

收到无法识别的命令码时，回传 ERR:0x?? 方便 PC 端调试。

#### 6.3 数据范围保护

```c
// 舵机角度限幅
if (angle > 90) angle = 90;
SteerGear_PWM(angle);

// SteerGear_PWM 内部二次限幅
if ((duty < -90) || (duty > 90)) return;

// RGB 值直接写入（无范围检查——由 PC 端保证 0~255）
WS2812_SetRGB(USART1_Rx_Frame[2], USART1_Rx_Frame[3], USART1_Rx_Frame[4]);

// PC 端限幅
r = max(0, min(255, int(inp[1])));
ang = max(0, min(90, int(inp[1])));
```

采用**双重保险**：PC 端和 STM32 端各自做一次范围检查。

#### 6.4 volatile 关键字

```c
volatile uint8_t USART1_Rx_Frame[8] = {0};
volatile uint8_t USART1_Frame_Index = 0;
volatile uint8_t USART1_Frame_Ready = 0;
```

volatile 告知编译器：这些变量可能被"外部"（中断服务函数）修改，每次读取必须从内存地址取值，不能使用寄存器缓存。

没有 volatile 可能导致以下 Bug：
```c
// 假设没有 volatile
while (1) {
    if (USART1_Frame_Ready) {  // 编译器可能优化为：if (0)，因为上次清零时它是 0
        ...
    }
}
```

---

### 7 PC 端交互界面

#### 7.1 命令循环

```python
while True:
    inp = input("> ").strip().split()
    c = inp[0].lower()
    if c == "t":  send_frame(uart, 0x00)
    elif c == "l":  send_frame(uart, 0x01)
    elif c == "r" and len(inp) >= 4:
        r, g, b = map(clamp_0_255, inp[1:4])
        send_frame(uart, 0x02, [r, g, b])
    elif c == "s" and len(inp) >= 2:
        ang = clamp_0_90(inp[1])
        send_frame(uart, 0x03, [ang])
    elif c == "off":  send_frame(uart, 0x04)
    elif c == "auto":
        # 自动循环：每 2 秒发一次温度和光照
        while True:
            send_frame(uart, 0x00); time.sleep(0.9)
            send_frame(uart, 0x01); time.sleep(0.9)
```

#### 7.2 运行示例

```
STM32 Multi-Sensor Tool
==================================================
Commands:
  t          - Read temperature
  l          - Read light
  r R G B    - Set RGB color (0-255)
  s ANG      - Set servo angle (0~90)
  off        - Turn off RGB
  auto       - Auto read temp+light every 2s
  q          - Quit
==================================================
当前可用串口：
[0] COM5  USB Serial Port
串口连接成功 COM:COM5
> t
  >> Reading temperature...
TX: 55 00 00 00 00 00 00 BB
  << T:25.3C
> l
  >> Reading light...
TX: 55 01 00 00 00 00 00 BB
  << L:1234Lx
> r 255 0 0
  >> Setting RGB (255,0,0)...
TX: 55 02 FF 00 00 00 00 BB
  << RGB:OK (FF0000)
> r 0 255 0
  >> Setting RGB (0,255,0)...
TX: 55 02 00 FF 00 00 00 BB
  << RGB:OK (00FF00)
> s 45
  >> Setting servo 45 deg...
TX: 55 03 2D 00 00 00 00 BB
  << SERVO:45
> off
  >> Turning off RGB...
TX: 55 04 00 00 00 00 00 BB
  << RGB:OFF
> auto
  >> Auto read (Ctrl+C to stop)...
TX: 55 00 00 00 00 00 00 BB
  << T:25.3C
TX: 55 01 00 00 00 00 00 BB
  << L:1234Lx
...
```

---

### 8 总结

PC 与 STM32 的通信交互采用"**定长帧 + 中断接收 + 轮询主循环**"的架构：

| 要素 | 方案 | 优势 |
|------|------|------|
| 帧格式 | 8 字节定长 (0x55 CMD DATA[5] 0xBB) | ISR 简单、内存占用小、实时性好 |
| 接收方式 | USART RXNE 中断，ISR 填缓冲区 | 不丢字节，主循环不被阻塞 |
| 帧验证 | 主循环校验帧头帧尾 | 过滤残留数据，防误触发 |
| 命令分发 | switch-case | 可读性强，扩展新命令只需加 case |
| 响应方式 | printf → fputc → 轮询 USART | 实现简单，无需额外缓冲区 |
| 错误处理 | 帧校验失败→丢弃；未知命令→ERR 回显 | 健壮，不崩溃 |

这种架构适用于大多数"PC 发命令 → MCU 执行并回传结果"的场景，兼顾了实时性、可靠性和代码简洁性。
