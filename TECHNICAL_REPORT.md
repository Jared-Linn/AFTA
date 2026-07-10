# AFTA (AI Face Temperature Access) 智能门禁系统 — 技术报告

> **项目名称**：AI人脸核验测温门禁系统  
> **团队**：滇池学院 · 人工智能班  
> **版本**：1.0  
> **日期**：2026-07-09  

---

## 目录

1. [项目概述](#1-项目概述)
2. [系统架构](#2-系统架构)
3. [硬件设计详解](#3-硬件设计详解)
4. [STM32 固件分析](#4-stm32-固件分析)
5. [上位机软件分析](#5-上位机软件分析)
6. [通信协议](#6-通信协议)
7. [人脸检测与识别](#7-人脸检测与识别)
8. [数据库与持久化](#8-数据库与持久化)
9. [功能实现清单](#9-功能实现清单)
10. [部署与运行](#10-部署与运行)
11. [开发与扩展](#11-开发与扩展)
12. [附录](#12-附录)

---

## 1. 项目概述

AFTA（AI Face Temperature Access）是一套基于 **STM32F103 (Cortex-M3)** 与 **PC 上位机** 联动的智能门禁系统。系统实现"人员检测 → 人脸识别身份核验 → 非接触体温检测 → 门禁逻辑控制 → 记录存档"的完整安全通行闭环。

### 1.1 核心业务流程

```
人员靠近（<10cm）
    ↓
超声波触发 → 上位机启动摄像头检测
    ↓
人脸检测 + 身份识别
    ↓
体温采集（MLX90614）
    ↓
身份 + 体温综合判定：
  ├── 通过 → 舵机开门（5s自动关闭）→ RGB绿灯 → 记录
  └── 拒绝 → RGB红灯闪烁报警 → 保持关门 → 记录
```

### 1.2 设计目标

| 维度 | 目标 | 实现情况 |
|------|------|----------|
| 安全性 | 人脸识别 + 体温门槛双重核验 | ✅ 已实现 |
| 实时性 | 从触发到结果反馈 < 3 秒 | ✅ 已实现 |
| 可扩展 | 支持多种推理后端 | ✅ yuNet / YOLOX / ONNX / 模板匹配 |
| 可追溯 | 通行记录持久化存储与导出 | ✅ CSV 存储 + 导出 |
| 分级管理 | 管理员/普通用户分时段通行 | ✅ 已实现 |

---

## 2. 系统架构

### 2.1 整体架构

```
┌──────────────────────────────────────────────────────────┐
│                    上位机 (PC / Python)                     │
│                                                          │
│   ┌──────────────┐    ┌──────────────┐                   │
│   │  app_gui.py  │◄──►│yolo_detector │                   │
│   │ (tkinter GUI)│    │ .py          │                   │
│   │  状态机 +    │    │ yuNet(ONNX)  │                   │
│   │  业务流程    │    │ HaarCascade  │                   │
│   └──────┬───────┘    │ 模板匹配     │                   │
│          │            │ face_recognition(可选)           │
│          │            └──────────────┘                   │
│          │                                                │
│   ┌──────┴───────┐    ┌──────────────┐                   │
│   │  face_db.py  │    │ record_log   │                   │
│   │  (JSON存储)  │    │ .py (CSV)    │                   │
│   └──────────────┘    └──────────────┘                   │
│          │                                                │
│   ┌──────┴───────┐                                       │
│   │serial_protocol                                       │
│   │ .py (pyserial)                                       │
│   └──────┬───────┘                                       │
└──────────┼───────────────────────────────────────────────┘
           │ UART @115200bps
           │ 下行：8字节帧 (0x55 CMD DATA[5] 0xBB)
           │ 上行：printf文本行 (T:36.5↵, D:32.0↵, ...)
┌──────────┼───────────────────────────────────────────────┐
│          │                下位机 (STM32F103)               │
│   ┌──────┴───────┐                                       │
│   │  main.c      │ 主循环：串口命令+OLED刷新+定时采样     │
│   └──────┬───────┘                                       │
│          │                                                │
│   ┌──────┴───────┐    ┌──────────────┐                   │
│   │  SYSTEM/     │    │  HARDWARE/   │                   │
│   │  ├─ delay    │    │  ├─ MLX90614 │ ← SMBus(I2C)     │
│   │  ├─ usart    │    │  ├─ HC-SR04  │ ← TIM3+EXTI      │
│   │  └─ sys      │    │  ├─ SG90     │ ← TIM2_PWM       │
│   │              │    │  ├─ WS2812   │ ← GPIO位带       │
│   │              │    │  ├─ OLED     │ ← SPI模拟        │
│   │              │    │  └─ BH1750   │ ← I2C(备)        │
│   └──────────────┘    └──────────────┘                   │
└──────────────────────────────────────────────────────────┘
```

### 2.2 上位机技术栈

| 组件 | 技术选型 | 说明 |
|------|----------|------|
| GUI 框架 | tkinter + ttk | Python 标准库，跨平台 |
| 摄像头 | OpenCV (cv2.VideoCapture) | USB 摄像头捕获 |
| 人脸检测 | yuNet (ONNX) / Haar Cascade / 运动检测 | 自动优先选择 |
| 人脸识别 | face_recognition (128-d embedding) > 区域 LBPH > 模板匹配 | 三级降级策略 |
| 中文渲染 | Pillow + msyh.ttc | 解决 OpenCV 不支持 CJK |
| 串口通信 | pyserial | 与 STM32 数据交换 |
| 推理后端 | onnxruntime / PyTorch (可选) | 可切换 |

### 2.3 STM32 外设资源分配

| 外设 | 型号 | 接口方式 | 占用引脚 | 功能 |
|------|------|----------|----------|------|
| 红外测温 | MLX90614 | GPIO 模拟 SMBus | PA2(SCL), PA3(SDA) | 非接触体温检测 |
| 超声波 | HC-SR04 | GPIO + TIM3 + EXTI | PB10(Trig), PB11(Echo) | 人员距离检测 |
| 舵机 | SG90 | TIM2_CH2 PWM | PA1 | 模拟开关门 (0-90°) |
| RGB LED | WS2812 | GPIO 位带协议 | PA0 | 状态指示 |
| OLED | 0.96" SSD1306 | GPIO 模拟 SPI | PB8-9, PE1-3 | 本地显示 |
| 串口 | CH340G | USART1 | PA9(TX), PA10(RX) | 与上位机通信 |

---

## 3. 硬件设计详解

### 3.1 MLX90614 — 红外测温驱动 (SMBus 协议)

**物理连接**：PA2=SCL, PA3=SDA，GPIO 开漏输出 + 外部上拉电阻

**协议特点**：
- 纯 GPIO 模拟 SMBus（非硬件 I2C 外设），工作量约 82.5kHz
- 支持 START / STOP / 字节收发 / ACK 应答 / PEC 校验
- 时序通过嵌套循环 `SMBus_Delay(n)` ≈ n×4µs 产生

**关键函数调用链**：

```
SMBus_ReadTemp()
  └─ SMBus_ReadMemory(SA=0x00, cmd=RAM_ACCESS|RAM_TOBJ1=0x07)
       ├─ StartBit()
       ├─ SendByte(slaveAddr<<1 | Wr)  // 写命令
       ├─ SendByte(command)             // 0x07 = To1
       ├─ RepeatedStart()
       ├─ SendByte(slaveAddr<<1 | Rd)  // 读数据
       ├─ ReceiveByte(ACK) → DataL
       ├─ ReceiveByte(ACK) → DataH
       ├─ ReceiveByte(NACK) → PEC
       └─ StopBit()
       └─ PEC_Calculation(arr) 校验 ← 多项式 0x107
  └─ return (DataL | DataH<<8) * 0.02 - 273.15  // 开尔文→摄氏度
```

**工程要点**：
- PEC（Packet Error Code）采用 CRC-8 多项式 `0x107`，校验 6 字节的完整通信数据
- `SMBus_ReadMemory` 内含错误重试机制（`do-while` 循环，出错则 `goto repeat`）
- 自动地址左移：`slaveAddress <<= 1` 适配 MLX90614 7-bit → 8-bit 地址格式

### 3.2 HC-SR04 — 超声波测距驱动

**硬件连接**：PB10(Trig 推挽输出), PB11(Echo 上拉输入 + EXTI11 下降沿触发)

**时序原理**：

```
┌──────┐      ┌──────────────────┐
│ TRIG │______│ 8个40kHz脉冲     │______  10µs 以上高电平触发
└──────┘      └──────────────────┘
      ┌────────────────────────────────┐
ECHO  │  高电平宽度 = 距离 × 58µs/cm   │
______└────────────────────────────────┘────
      ↑ 上升沿                  ↑ 下降沿(触发 EXTI11)
```

**软件实现**：

```c
// 1. 发 Trig 脉冲
for(i=0;i<8;i++) {
    CSB_TX(1); Delay_us(12);
    CSB_TX(0); Delay_us(12);
}

// 2. TIM3 以 10µs/tick 递增计数（72MHz/72=1MHz, 向下计数10）
//    初始化：PSC=71, ARR=10, CounterMode_Down

// 3. EXTI11 下降沿 → 捕获 status 值
void EXTI15_10_IRQHandler() {
    TIM_Cmd(TIM3, DISABLE);
    dis = status * 1.7 - 2;  // 毫米单位: 10µs×340m/s/2=1.7mm/tick，-2mm误差补偿
}

// 4. 主循环读取全局变量 dis
```

**定时参数**：
- TIM3 时钟：`SYSCLK(72MHz) / (71+1) = 1MHz` → 1µs 分辨率
- ARR=10 向下计数 → 每个 update 事件 10µs
- 距离分辨率：`340m/s × 10µs / 2 = 1.7mm`
- 精度补偿：减 2mm 抵消电路延迟

### 3.3 SG90 舵机驱动 (TIM2 PWM)

**硬件连接**：PA1(TIM2_CH2) 复用推挽输出

**定时参数**：
- TIM2 时钟：72MHz，PSC=71999 → 1kHz → ARR=199 → 50Hz (20ms 周期)
- 脉宽范围：0.5ms(0°) ~ 2.5ms(180°)，映射到 CCR 值 15~30
- `SteerGear_PWM(duty)` 转换公式：`Duty_cycle = 15 + duty / 9`，限幅 -90~+90

### 3.4 WS2812 RGB LED 驱动

**硬件连接**：PA0 GPIO 推挽输出, 50MHz

**时序协议**（精确位带延时）：
```
逻辑1: GPIO=H → 延迟 ~5 个循环 → GPIO=L
逻辑0: GPIO=H → 延迟 ~1 个循环 → GPIO=L → 延迟 ~2 个循环
RESET: GPIO=L → 延迟 60µs
数据格式: GRB 24-bit (G8R8B8)
```

**软件实现**：
- `WS2812_SetRGB(r, g, b)`：将 r/g/b 组合为 32-bit 变量，循环 24 位逐位输出
- 使用 `do-while` 非 volatile 循环实现纳秒级延迟（依赖编译器优化保持循环体）
- 通过 GPIO 的 BSRR/BRR 寄存器直接操作，比 `GPIO_SetBits` 更快

### 3.5 OLED 显示屏驱动 (SSD1306)

**硬件连接**：4-wire SPI 模拟（PB8=SCLK, PB9=SDIN, PE1=CS, PE2=DC, PE3=RST）

**功能**：
- 128×64 像素，支持 ASCII（8×16 点阵）和中文（16×16 / 32×32 字库）显示
- 初始显示："AFTA" + "AI-3-1" + 温度/距离实时数据
- 主循环每 200 ticks（约 200ms）刷新一次温度+距离显示

---

## 4. STM32 固件分析

### 4.1 主循环状态机 (`USER/main.c`)

```c
while (1) {
    // ── 阶段 1: 串口命令处理（中断触发）──
    if (USART1_Frame_Ready) {
        解析 8 字节帧 (0x55 CMD DATA[5] 0xBB)
        switch (cmd) {
            0x00: SMBus_ReadTemp() → printf("T:%.1fC\n") + OLED更新
            0x01: Tran() → printf("D:%.1fcm\n") + OLED更新
            0x02: WS2812_SetRGB(R,G,B) → printf("RGB:OK\n")
            0x03: SteerGear_PWM(angle) → printf("SERVO:%d\n")
            0x04: WS2812_Off() → printf("RGB:OFF\n")
            0x05: 同 0x01 (距离命令别名)
        }
    }

    // ── 阶段 2: 定时自动采样（每~200ms）──
    if (++tick >= 200) {
        tick = 0;
        读取温度 → OLED 更新
        读取距离 → OLED 更新
    }

    Delay_ms(1);
}
```

**设计特点**：
- 中断驱动帧接收，非阻塞主循环
- 定时自动刷新 OLED，保证本地显示实时性
- fputc 重定向到 USART1，使 printf 可用

### 4.2 串口中断接收 (`SYSTEM/usart/usart.c`)

**帧接收模式**（条件编译 `USART1_ITRX_ENABLE`）：
```c
void USART1_IRQHandler() {
    Res = USART_ReceiveData(USART1);
    if (USART1_Frame_Index < 8) {
        USART1_Rx_Frame[USART1_Frame_Index++] = Res;
    }
    if (USART1_Frame_Index == 8) {
        USART1_Frame_Ready = 1;  // 标志位供主循环消费
    }
}
```

- 固定 8 字节帧累加，第 8 字节到达后置标志位
- 主循环在消费后将 `Frame_Index` 和 `Frame_Ready` 清零
- 无硬件流控，波特率 115200

### 4.3 系统层

- **delay.c**: 基于 SysTick 的微秒/毫秒延迟，精准定时
- **sys.c**: STM32 系统时钟配置（72MHz HSE + PLL）

### 4.4 项目文件结构 (Keil MDK)

```
AFTA_keil/
├── CORE/              # Cortex-M3 内核 (core_cm3.c/.h, startup_stm32f10x_hd.s)
├── FWLIB/             # STM32 标准外设库 (inc/ + src/)
├── HARDWARE/          # 用户外设驱动
│   ├── BH1750/        # 光照传感器（I2C，备选未启用）
│   ├── MLX90614/      # 红外测温（SMBus）
│   ├── OLED/          # OLED 显示
│   ├── SteerGear/     # 舵机（PWM）
│   ├── UltrasonicWave/# 超声波（TIM+EXTI）
│   └── WS2812/        # RGB LED（位带协议）
├── SYSTEM/            # 系统抽象层
│   ├── delay/         # 延时函数
│   ├── sys/           # 系统时钟
│   └── usart/         # 串口驱动
├── USER/              # 主程序入口 + 工程文件
│   ├── main.c         # 主逻辑
│   └── Test.uvprojx   # Keil 工程
└── uarttest/          # 串口调试脚本 (Python)
```

---

## 5. 上位机软件分析

### 5.1 程序入口 (`main.py`)

```python
def main():
    mode = "demo"    # 默认: yuNet ONNX
    if "--yolox": mode = "yolox_torch"
    if "--onnx":  mode = "onnx"

    gui = AccessControlGUI()
    gui.run()
```

- 支持 3 种启动模式，默认为 yuNet ONNX 检测 + 模板匹配识别
- 初始化 GUI → 启动摄像头 → 进入 tkinter mainloop

### 5.2 GUI 主控模块 (`app_gui.py`)

**AccessControlGUI 类 — 核心状态机**

```
         ┌──────────┐
         │   idle   │ ← 初始/复位，等待检测
         └────┬─────┘
              │ distance < 20cm (超声波)
              ▼
         ┌────────────┐
         │ detecting  │ ← 人员靠近，自动开启摄像头检测
         └─────┬──────┘
               │ 检测到人脸 & 置信度 > 0.5
               ▼
         ┌────────────┐
         │ verifying  │ ← 查数据库 → 时段检查 → 请求体温
         └─────┬──────┘
               │                                     
      ┌────────┴────────┐                    
      │ temp < 37.3°C   │ temp ≥ 37.3°C     
      ▼                  ▼                    
 ┌──────────┐    ┌──────────────┐
 │ granted  │    │ denied(temp) │
 │ 开门+绿灯 │    │ RGB 闪烁报警  │
 │ 5s自动关门 │    │ 3s后复位     │
 └──────────┘    └──────────────┘
      │                  │
      ▼                  ▼
 ┌──────────┐    ┌──────────┐
 │   idle   │    │   idle   │
 └──────────┘    └──────────┘
```

**关键方法与职责**：

| 方法 | 功能 |
|------|------|
| `_build_ui()` | 构建 1200×760 界面，包含串口栏、摄像头画面、通行状态、控制面板、记录列表、日志 |
| `start_camera()` / `stop_camera()` | 摄像头生命周期管理 |
| `_process_frame()` | 50ms 定时帧处理：检测→识别→绘制→显示 |
| `_start_access(name)` | 开始核验：查库→时段→请求体温→设置 5s 超时 |
| `_on_temp_gui(temp)` | 体温回调：≥37.3°C 拒绝，否则授权 |
| `_on_distance_gui(dist)` | 距离回调：<10cm 触发检测状态 |
| `_access_granted(name)` | 授权通过：舵机开门 + RGB 绿灯 + 记录 + 5s 自动关门 |
| `_access_denied(name, reason, detail)` | 拒绝：RGB 闪烁 + 记录 + 重复抑制(10s内同人不再记录) |
| `_on_tailgating_detected()` | 防尾随：连续 3 帧多人 → LED 橙色 + 禁止通行 |
| `_open_user_manager()` | 人员管理对话框（增/删/改） |
| `_launch_enroll()` | 子进程启动 face_enroll.py |
| `_on_tamper_gui(state)` | 防拆报警：PC 端状态指示灯 + 日志记录 |
| `_on_alarm_reset()` | 发送 CMD 0x06 复位 STM32 防拆报警 |
| `_on_remote_door_open()` | 🔑 管理员远程开门 |
| `_on_remote_door_close()` | 🔑 管理员远程关门 |
| `MaskDetector.predict(roi)` | 口罩检测：ONNX/颜色启发式，拒绝未佩戴口罩者 |

**防尾随实现细节**：

```python
# 连续 N 帧多人检测 → 触发尾随
face_cnt = len([d for d in detections if d.confidence > 0.3])
if face_cnt > 1:
    self._tailgating_frame_count += 1
else:
    self._tailgating_frame_count = max(0, self._tailgating_frame_count - 1)

if self._tailgating_frame_count >= 3 and not self.tailgating_detected:
    self.tailgating_detected = True
    # 触发报警：LED橙色 + UI警示 + 禁止通行
```

**关键防抖措施**：
- 人脸匹配每 5 帧执行一次（`_match_frame_counter % 5 == 0`）
- 拒绝日志 10s 内不重复记录同人
- 体温请求有 5s 超时，无响应自动复位
- 尾随检测有 5s 冷却期防重复触发
- 尾随解除有 2s 延迟退出门槛

### 5.3 串口协议模块 (`serial_protocol.py`)

**Send 方法**（PC → STM32，8 字节命令帧）：

```python
def send(self, cmd, data=None):
    frame = bytes([0x55, cmd] + data[:5] + [0xBB])
    self.ser.write(frame)
```

**高层接口**：

```python
read_temp()      → send(0x00)
read_distance()  → send(0x01)
set_rgb(r,g,b)  → send(0x02, [r,g,b,0,0])
set_servo(ang)   → send(0x03, [max(0,min(90,ang)),0,0,0,0])
rgb_off()        → send(0x04)
door_open()      → set_servo(90)
door_close()     → set_servo(0)
alarm_reset()    → send(0x06)
query_tamper()   → send(0x07)
```

**Receive 线程**：

```python
_rx_loop():  # 后台线程
    while running:
        data = ser.read(ser.in_waiting)
        buf += data.decode('utf-8', errors='replace')
        while '\n' in buf:
            line, buf = buf.split('\n', 1)
            self._parse(line)  # 正则匹配 TEMP/T/D/D2 回调

_parse(line):
    r'TEMP:\s*([\d\.\-]+)' → on_temp(float(value))
    r'T[:\s]*([\d\.\-]+)'   → on_temp(float(value))
        r'D2[:\s]*([\d\.\-]+)'  → on_distance(float(value))
        r'D[:\s]*([\d\.\-]+)'   → on_distance(float(value))
        r'TAMPER:\s*(\d)'       → on_tamper(float(value))
```

**线程安全**：使用 `root.after(0, callback)` 将串口数据安全注入 tkinter 主线程。

### 5.4 距离轮询 (`_poll_distance`)

- 500ms 间隔定时发送距离请求
- 带重入保护（`_polling` 标志位）
- 仅在串口已连接时发送

---

## 6. 通信协议

### 6.1 下行帧 (PC → STM32, 8 字节固定长度)

```
┌──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┐
│ 0x55 │ CMD  │ D0   │ D1   │ D2   │ D3   │ D4   │ 0xBB │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┴──────┘
 帧头    命令    数据区 (5 字节)              帧尾
```

| 命令 | 值 | 数据参数 | STM32 响应 | 说明 |
|------|----|----------|------------|------|
| CMD_READ_TEMP | 0x00 | 无 | `T:36.5↵` | 读取体温 |
| CMD_READ_DIST | 0x01 | 无 | `D:32.0↵` | 读取距离 |
| CMD_SET_RGB | 0x02 | R,G,B,0,0 | `RGB:OK (FF0000)↵` | 设置 LED |
| CMD_SET_SERVO | 0x03 | angle,0,0,0,0 | `SERVO:90↵` | 控制舵机 |
| CMD_RGB_OFF | 0x04 | 无 | `RGB:OFF↵` | 关灯 |
| CMD_TAMPER_RESET | 0x06 | 无 | `TAMPER:0↵` | 复位防拆报警 |
| CMD_TAMPER_STATUS | 0x07 | 无 | `TAMPER:1/0↵` | 查询防拆状态 |

### 6.2 上行数据 (STM32 → PC, 文本行)

STM32 通过 `printf` 发送 `\r\n` 结尾的文本行。上位机正则解析：

| 格式 | 示例 | 回调 |
|------|------|------|
| `T:36.5` | `T:36.5\r\n` | `on_temp(36.5)` |
| `TEMP:36.5` | `TEMP:36.5\r\n` | `on_temp(36.5)` |
| `D:32.0` | `D:32.0\r\n` | `on_distance(32.0)` |
| `D2:18.5` | `D2:18.5\r\n` | `on_distance(18.5)` |
| `TAMPER:1` | `TAMPER:1\r\n` | `on_tamper(1)` |
| 其他 | 任意日志 | `on_line("RGB:OK")` |

### 6.3 完整通信时序示例

```
PC → STM32:  [0x55 0x01 0x00 0x00 0x00 0x00 0x00 0xBB]  // 请求距离
STM32 → PC:  D:32.5\r\n                                   // 距离回复
PC → STM32:  [0x55 0x00 0x00 0x00 0x00 0x00 0x00 0xBB]  // 请求温度
STM32 → PC:  T:36.3\r\n                                   // 温度回复
PC → STM32:  [0x55 0x02 0x00 0xFF 0x00 0x00 0x00 0xBB]  // 设置 RGB 绿色
PC → STM32:  [0x55 0x03 0x5A 0x00 0x00 0x00 0x00 0xBB]  // 舵机 90°(开门)
```

---

## 7. 人脸检测与识别

### 7.1 多后端架构

`FaceDetector` 类在 `__init__` 时按优先级选择检测后端：

```
初始化顺序:
1. yuNet (FaceDetectorYN, ONNX Runtime)
   ├── 精度最高，OpenCV 内置支持
   ├── 模型: face_detection_yunet_2023mar.onnx (320×320输入)
   └── 输出: N×15 矩阵 [x,y,w,h, 5个关键点, confidence]
   ↓ 失败自动降级
2. YOLOX (PyTorch)
   ├── 需要 yolox_s.pth 模型
   ├── 预处理: letterbox 640×640 + 归一化
   ├── 推理 → postprocess (NMS, 阈值0.3)
   └── 需要 PyTorch 环境
   ↓ 失败自动降级
3. ONNX (YOLOX 转 ONNX)
   ├── 需要 yolox.onnx 模型
   ├── onnxruntime 推理
   └── 无需 PyTorch 环境
   ↓ 失败自动降级
4. Demo (Haar Cascade + 运动检测)
   ├── haarcascade_frontalface_default.xml
   ├── 帧差法运动检测（无面部检测时的兜底）
   └── 零外部依赖
```

### 7.2 人脸识别：三级降级策略

```
识别 `_match_face(face_roi)`:
  1. face_recognition (128-d embedding)
     ├── dlib 提取 128 维特征向量
     ├── 欧氏距离阈值 0.6
     ├── 已知人脸区域 (0, w, h, 0) 避免重新检测
     └── 需要 face_recognition + dlib 库
     ↓ 无匹配或库不可用
  2. 区域 LBPH (Local Binary Pattern Histogram)
     ├── 8×8 网格划分 (GRID_X=8, GRID_Y=8)
     ├── 每个格子 59-bin 均匀 LBP 直方图
     ├── 特征向量拼接 → 卡方距离 (cv2.compareHist)
     ├── 指数核置信度: exp(-chi2/0.8)
     └── 匹配阈值 0.55
     ↓ 无参考图
  3. cv2.matchTemplate (TM_CCOEFF_NORMED)
     ├── 灰度图 100×100 缩放
     └── 相似度阈值 0.20
```

**LBPH 特征提取细节**：
- 均匀 LBP(8,1)：8 采样点，半径=1，均匀模式 ≤2 次跳变
- 256 种模式映射到 59 个 bins（58 均匀 + 1 非均匀兜底）
- 每个 100×100 人脸 → (8×8)×59 = 3776 维特征向量
- 每个 cell 直方图独立归一化，增强局部对比度不变性

### 7.3 中文渲染

```python
def put_cn(img, text, pos, size=20, color=(0,255,0)):
    # OpenCV → PIL → ImageDraw.text(msyh.ttc) → OpenCV
    img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)
    draw.text(pos, text, font=font, fill=color[::-1])  # RGB→BGR
    return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
```

### 7.4 CJK 路径兼容

为解决 Windows 中文路径下 OpenCV/ONNX Runtime 读取失败的问题：

```python
def _init_yunet_ort(self):
    if 路径含非ASCII字符:
        # 将模型字节复制到纯 ASCII 路径 (D:/_yunet_afta.onnx)
        with open(model, 'rb') as f: bytes = f.read()
        with open(ascii_path, 'wb') as f: f.write(bytes)
        model_to_load = ascii_path
    self._yunet = cv2.FaceDetectorYN.create(model_to_load, ...)
```

人脸参考图片读取同样使用 `cv2.imdecode(np.frombuffer(data, dtype=...))` 而非 `cv2.imread`，避免 Windows GBK 编码文件名报错。

---

## 8. 数据库与持久化

### 8.1 人员数据库 (`face_db.json`)

```json
[
  {
    "person_id": "001",
    "name": "林秋萌",
    "role": "admin",
    "image_path": "faces/林秋萌.jpg",
    "allow_start": "00:00",
    "allow_end": "23:59"
  },
  {
    "person_id": "002",
    "name": "孙仲才",
    "role": "user",
    "image_path": "faces/孙仲才.jpg",
    "allow_start": "08:00",
    "allow_end": "18:00"
  }
]
```

**PersonInfo 类 API**：
- `is_allowed_now()` → 检查当前时间是否在允许时段（支持跨午夜）
- `to_dict()` / `from_dict()` → JSON 序列化/反序列化
- 字段：person_id, name, role, image_path, allow_start, allow_end

**FaceDatabase 类**：
- `load()` / `save()` → JSON 文件持久化
- `add_person(p)` → 自动生成递增 ID (max+1 格式化为 3 位)
- `remove_person(id)` → 按 ID 删除
- `update_person(id, **kwargs)` → 按 key 更新任意字段
- `get_by_name(name)` → 按姓名查询
- 默认预置 2 人：林秋萌(admin)、孙仲才(user)

### 8.2 通行记录 (`pass_records.csv`)

```csv
timestamp,person_name,person_id,temperature,result,detail
2026-07-08 10:30:15,林秋萌,,36.5,pass,
2026-07-08 10:31:20,孙仲才,,37.5,temp_reject,体温异常: 37.5C
```

**RecordLog 类**：
- `add(name, id, temp, result, detail)` → 插入新记录，自动写 CSV
- `export_csv(path)` → 导出为当日独立 CSV（UTF-8 BOM）
- `max_records=1000` → 循环覆盖
- 字段：timestamp, person_name, person_id, temperature, result, detail

---

## 9. 功能实现清单

### 9.1 基础功能

| 功能 | 实现方式 | 涉及文件 | 状态 |
|------|----------|----------|------|
| 超声波触发检测 | _on_distance_gui() 判断 <10cm | app_gui.py | ✅ |
| AI 人脸身份核验 | yuNet 检测 + 三级识别 | yolo_detector.py | ✅ |
| 体温采集 | 串口读取 MLX90614 | main.c + serial_protocol.py | ✅ |
| 门禁逻辑（身份+体温） | 双条件判断 → 舵机/RGB | app_gui.py + main.c | ✅ |
| 结果实时反馈 | tkinter 界面 50ms 刷新 | app_gui.py | ✅ |
| 本地 OLED 显示 | main.c 定时 200ms 刷新 | main.c + oled.c | ✅ |
| RGB LED 状态指示 | 绿=通过, 红闪=拒绝, 橙=尾随 | app_gui.py + WS2812.c | ✅ |

### 9.2 进阶功能

| 功能 | 实现方式 | 状态 |
|------|----------|------|
| 分级权限管理 | role=="admin" 绕过时段检查 | ✅ |
| 防尾随检测 | 视觉多脸计数(连续3帧>1人) | ✅ |
| 通行记录存储 | CSV 持久化 + 导出 | ✅ |
| 人员管理 | GUI 对话框 CRUD | ✅ |
| 人脸录入 | 独立 face_enroll.py 工具 | ✅ |
| 重复拒绝抑制 | 10s 内同人不重复记录 | ✅ |
| 体温超时保护 | 5s 无响应自动复位 | ✅ |
| 串口重连 + 保活 | 自动检测断开/重连 | ✅ |
| 摄像头故障恢复 | 连续5帧失败自动重连 | ✅ |
| 口罩检测 | MaskDetector(ONNX/颜色启发式) + 开关控制 | ✅ |
| 远程开门 | GUI 🔑 远程开门/关门按钮 | ✅ |
| 防拆报警 | PB0 NC开关 + PB1蜂鸣器 + WS2812闪烁 + PC报警UI | ✅ |

### 9.3 技术难点与解决方案

| 问题 | 解决方案 |
|------|----------|
| OpenCV 不支持中文渲染 | PIL + msyh.ttc 字体渲染后转回 OpenCV |
| 中文路径导致模型/图片加载失败 | 模型复制到纯 ASCII 路径；使用 imdecode 替代 imread |
| 模板匹配光照敏感 | 灰度图 + 直方图均衡化 + 降至阈值 0.20 |
| 串口粘包/断包 | 文本行协议 + 缓冲区累积按 \n 切分 |
| 体温远距离精度差 | 串行流程：人脸通过后才采集体温 |
| tkinter 线程安全 | 串口回调通过 root.after(0, fn) 注入主线程 |
| 帧处理防重入 | _processing_frame 标志位保护 |
| yuNet ONNX 无中文分类 | 检测框 ROI 做二次匹配识别 |
| 口罩检测无专用模型 | 颜色启发式回退（HSV 口罩色分割，阈值 12%） |
| 防拆开关防抖 | 3 次连续采样确认 + 报警需上位机指令复位 |

---

## 10. 部署与运行

### 10.1 环境要求

- **硬件**：STM32F103 开发板 + USB 摄像头 + USB 串口模块(CH340/CP2102)
- **OS**：Windows 10/11（依赖 msyh.ttc 系统字体）
- **Python**：3.8+

### 10.2 依赖安装

```bash
conda create -n my-yolo python=3.8
conda activate my-yolo

# 核心依赖
pip install opencv-python pillow pyserial numpy

# 推理后端（选装）
pip install onnxruntime            # yuNet + ONNX 模式
pip install torch torchvision      # YOLOX 模式
pip install face_recognition       # 高精度人脸识别
```

### 10.3 初始化

```bash
cd pc_app
python setup.py          # 下载 Haar Cascade + 创建 faces 目录
```

### 10.4 启动

```bash
# 默认模式 (yuNet + 模板匹配)
python main.py

# YOLOX 模式
python main.py --yolox

# ONNX 模式
python main.py --onnx
```

### 10.5 操作说明

1. 选择串口号 → 点击"连接"
2. 超声波检测到人员靠近 (<10cm) 自动触发
3. 在 GUI 中可手动开门/关门、模拟通过/拒绝、管理人员
4. 独立运行 `python face_enroll.py` 录入新人员照片

### 10.6 项目文件清单

```
pc_app/
├── main.py                          # 程序入口
├── app_gui.py                       # 主界面 + 业务流程 (1250行)
├── mask_detector.py                 # 口罩检测模块
├── yolo_detector.py                 # 人脸检测/识别 (400行)
├── face_db.py                       # 人员数据库
├── face_db.json                     # 人员数据（自动生成）
├── serial_protocol.py               # 串口通信协议
├── record_log.py                    # 通行记录管理
├── face_enroll.py                   # 人脸录入工具
├── setup.py                         # 初始化脚本
├── face_detection_yunet_2023mar.onnx # yuNet ONNX 模型
├── haarcascade_frontalface_default.xml # Haar Cascade
├── faces/                           # 人脸参考照片
│   ├── 林秋萌.jpg
│   └── 孙仲才.jpg
└── pass_records.csv                 # 通行记录（自动生成）

AFTA_keil/
├── USER/main.c                      # STM32 主程序
├── HARDWARE/                         # 外设驱动
├── SYSTEM/                           # 系统层
├── CORE/                             # Cortex-M3 内核
├── FWLIB/                            # STM32 标准库
└── USER/Test.uvprojx                 # Keil 工程文件
```

---

## 11. 开发与扩展

### 11.1 添加新人员流程

1. `app_gui.py` → 人员管理 → 添加（姓名、角色、时段）
2. `face_enroll.py` → 摆正人脸 → 空格拍照
3. 照片保存至 `faces/<姓名>.jpg`，数据写入 `face_db.json`

### 11.2 替换检测模型

| 模式 | 模型文件位置 | 启动参数 |
|------|-------------|----------|
| 默认 (yuNet ONNX) | `face_detection_yunet_2023mar.onnx` | 默认 |
| YOLOX | `models/yolox_s.pth` | `--yolox` |
| ONNX (YOLOX) | `yolox.onnx` | `--onnx` |
| Haar (降级) | `haarcascade_frontalface_default.xml` | 自动 |

### 11.3 已知限制

| 限制 | 说明 | 优先级 |
|------|------|--------|
| 无活体检测 | 照片/视频可绕过 | 🔴 高 |
| 模板匹配精度有限 | 光照/角度变化大时识别率下降 | 🟡 中 |
| 单摄像头 | 无法同时覆盖人脸识别和防尾随 | 🟡 中 |
| 无音频报警 | 仅 RGB 灯光，不够醒目 | 🟢 低 |
| 无网络远程 | 需额外 ESP8266/WiFi 模块 | 🟢 低 |
| STM32 无 RTC | 断电时钟丢失，时段检查依赖 PC | 🟡 中 |

### 11.4 后续优化方向

1. **人脸识别升级**：用 face_recognition 128-d embedding 替代模板匹配，已在代码中内置但需安装 dlib
2. **活体检测**：集成眨眼检测或 liveness 分类器防照片欺骗
3. **多线程**：人脸检测放到独立线程避免阻塞 UI
4. **Web 仪表盘**：Flask 后端 + Web 前端展示通行记录和实时状态
5. **STM32 固件增强**：Flash 存储 20 条记录 + RTC 时间戳（已有 I2C 总线可复用）
6. **日志分析**：出入频次统计、异常时段报警、热力图

---

## 12. 附录

### 附录 A：STM32 外设配置参数速查

| 外设 | 时钟 | 关键参数 |
|------|------|----------|
| SysTick | HCLK/8=9MHz | 1ms 中断 |
| USART1 | APB2=72MHz | 115200-8N1 |
| TIM2_CH2 | APB1=72MHz | PSC=71999, ARR=199 → 50Hz |
| TIM3 | APB1=72MHz | PSC=71, ARR=10 → 10µs/tick |
| GPIO | APB2=72MHz | 50MHz 速度 |

### 附录 B：串口参数

| 参数 | 值 |
|------|-----|
| 波特率 | 115200 |
| 数据位 | 8 |
| 停止位 | 1 |
| 校验位 | None |
| 流控 | None |

### 附录 C：摄像头参数

| 参数 | 值 |
|------|-----|
| 分辨率 | 640×480 |
| 帧率 | ~20fps（含检测推理） |
| 接口 | USB (V4L2 / DirectShow) |

### 附录 D：MLX90614 温度换算

```
温度(°C) = 原始值 × 0.02 - 273.15
         = SMBus_ReadMemory(0x00, 0x07) × 0.02 - 273.15
```

- 原始值范围：0x0000 ~ 0x7FFF (0~32767)
- 温度范围：-273.15°C ~ 382.19°C
- 典型人体温度原始值 ≈ (36.5+273.15)/0.02 = 15482 (0x3C7A)

---

*文档版本 1.0 · 2026-07-09 · 基于 AFTA v1.0 代码库分析*
