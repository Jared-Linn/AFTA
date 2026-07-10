# AFTA 智能门禁系统 — 演讲技术报告

> **滇池学院 · 人工智能班**  
> **分享人**：[姓名]  
> **日期**：2026-07-10  
> **时长**：10 分钟  
>
> ---
>
> **📋 本文档的双重角色**：
> - **演讲时**：本文档是详细参考稿，供演讲后分发阅读。实际 10 分钟演讲请提取核心要点，各节时间分配建议见下方。
> - **分发后**：作为独立技术报告，提供完整的技术细节、代码片段和架构图。
>
> **建议演讲时间分配**：
>
> | 节 | 内容 | 建议时长 | 要点 |
> |----|------|----------|------|
> | 1 | 项目概述 | 1.5 min | 痛点 → AFTA 定位 → 双端架构一句话 |
> | 2 | 系统架构 | 1 min | 放整体架构图，口述模块职责 |
> | 3 | 硬件设计 | 0.5 min | 放实物照片 + 外设表，不放代码 |
> | 4 | 通信协议 | 0.5 min | 只讲帧格式和时序示例 |
> | 5 | 人脸检测与识别 ⭐ | 2 min | **重点**：四级降级 + 三级递进流程图 |
> | 6 | 安全机制 ⭐ | 1.5 min | **重点**：防撬原理 + 尾随检测逻辑 |
> | 7 | 演示与总结 | 3 min | **演示视频为主** + 创新点 + 局限一句带过 |
>
> ---## 目录

1. [项目概述](#1-项目概述)
2. [系统总体架构](#2-系统总体架构)
3. [硬件设计](#3-硬件设计)
4. [通信协议设计](#4-通信协议设计)
5. [人脸检测与识别](#5-人脸检测与识别) ⭐
6. [安全机制设计](#6-安全机制设计) ⭐
7. [系统演示与总结](#7-系统演示与总结)

---

## 1. 项目概述

### 1.1 行业痛点

传统门禁系统长期面临三大核心问题：

| 痛点 | 传统方案 | 局限性 |
|------|----------|--------|
| **身份伪造** | IC 卡 / 密码 | 卡片可复制、密码可泄露，无法确保"人证合一" |
| **缺乏健康筛查** | 人工测温 / 无措施 | 效率低、接触式风险高，特殊时期无法满足防疫要求 |
| **记录不可追溯** | 纸质登记 / 无记录 | 事后审计困难，发生安全事件时无法准确定位责任人 |

### 1.2 项目定位

**AFTA**（**A**I-powered **F**ace & **T**emperature **A**ccess）是一套融合 **人脸识别、非接触测温、分级权限管理** 的智能门禁系统。采用 **STM32F103 (Cortex-M3) + PC 上位机** 双端联动架构，实现"人员检测 → 身份核验 → 体温筛查 → 门禁控制 → 记录存档"的完整安全通行闭环。

### 1.3 为什么选择双端架构？

> **核心决策**：STM32 负责硬实时传感器采集与执行器控制，PC 负责 AI 推理计算——**各取所长，协同互补。**

- STM32F103 的 Cortex-M3 算力（72 MHz）无法运行深度学习人脸识别模型
- 但 STM32 拥有丰富的定时器/中断资源，天然适合微秒级时序控制（舵机 PWM、超声波测距）
- PC 端借助 OpenCV + ONNX Runtime 可以毫秒级完成人脸检测与识别
- 两者通过 UART 松耦合通信，任一端的升级不影响另一端

### 1.4 核心指标

| 指标 | 数值 |
|------|------|
| 人脸检测距离 | ≤ 50 cm（USB 摄像头） |
| 体温检测精度 | ±0.5°C（MLX90614） |
| 端到端响应时间 | < 3 秒（触发至判定） |
| 识别准确率 | ≥ 95%（yuNet + dlib embedding） |
| 通行记录容量 | 1000 条（CSV 持久化） |

### 1.5 核心业务流程

```mermaid
flowchart TD
    A["人员靠近\n（HC-SR04 检测 &lt;10cm）"] --> B["上位机启动摄像头\n人脸检测（yuNet）"]
    B --> C{"检测到人脸？"}
    C -->|否| B
    C -->|是| D["人脸识别身份匹配\n（dlib 128-d embedding）"]
    D --> E{"身份在授权库中？"}
    E -->|否| F["⚠️ 未知人员\n红灯闪烁，保持关门"]
    E -->|是| G{"通行时段检查\n（allow_start ~ allow_end）？"}
    G -->|否| H["⏰ 非通行时段\n红灯闪烁，保持关门"]
    G -->|是| I["MLX90614 红外测温\n（非接触式）"]
    I --> J{"体温 &lt; 阈值？\n（默认 37.3°C）"}
    J -->|超温| K["🌡️ 体温异常\n红灯闪烁，保持关门"]
    J -->|正常| L["✅ 通行授权\n绿灯亮 → SG90 开门 5s\n记录写入 CSV"]
    L --> M["门自动关闭\n返回待机状态"]
    F --> M
    H --> M
    K --> M
```

### 1.6 设计目标

| 维度 | 目标 | 关键支撑技术 |
|------|------|-------------|
| **安全可靠** | 人脸 + 体温双重核验，防止尾随 | dlib embedding + MLX90614 + 多目标检测 |
| **实时高效** | 触发到结果反馈 < 3 秒 | yuNet 0.1s 检测 + 串口 115200bps |
| **可追溯** | 完整通行记录持久化 | CSV 1000 条 + 一键导出 + 时间戳精确到秒 |

### 1.7 功能总览

| 分类 | 功能 |
|------|------|
| 身份核验 | 人脸检测、人脸识别（三级降级）、口罩检测 |
| 健康筛查 | 非接触红外体温测量 |
| 门禁控制 | 舵机模拟开关门、RGB 状态指示、OLED 本地显示、管理员远程开门/关门 |
| 权限管理 | 角色分级（管理员/普通用户）、分时段通行控制 |
| 安全防护 | 防撬报警、尾随检测（多目标同时出现） |
| 数据管理 | 人员信息管理、通行记录查询与导出、人脸录入 |

---

## 2. 系统总体架构

### 2.1 整体架构图

系统采用 **异构双端协同** 设计，上位机 (PC/Python) 负责 AI 推理与业务逻辑，下位机 (STM32F103) 负责实时传感器采集与执行器控制，双方通过 UART 串行链路松耦合通信。

```mermaid
flowchart TB
    subgraph PC["🖥️ 上位机 (PC / Python)"]
        direction TB
        GUI["app_gui.py\n(tkinter 状态机 + 业务流程)"]
        YOLO["yolo_detector.py\n人脸检测 & 识别"]
        DB["face_db.py\n(JSON 人员库)"]
        LOG["record_log.py\n(CSV 通行记录)"]
        SERIAL["serial_protocol.py\n(pyserial 收发)"]
        MASK["mask_detector.py\n(口罩检测)"]

        GUI <--> YOLO
        GUI <--> DB
        GUI <--> LOG
        GUI <--> SERIAL
        GUI <--> MASK
    end

    subgraph STM32["🔌 下位机 (STM32F103C8)"]
        direction TB
        MAIN["main.c\n主循环: 命令处理 + 定时采样"]
        SENSORS["传感器驱动"]
        ACTUATORS["执行器驱动"]

        MAIN --- SENSORS
        MAIN --- ACTUATORS
    end

    subgraph HW["📡 外设硬件"]
        MLX["MLX90614\n红外测温"]
        HCSR["HC-SR04\n超声波测距"]
        SG90["SG90 舵机\n门锁控制"]
        LED["WS2812\nRGB LED"]
        OLED["OLED\n本地显示"]
        BUZZER["蜂鸣器 + 防撬开关"]
        CAM["USB 摄像头"]
    end

    SERIAL <==>|"UART 115200 8N1\n下行: 8字节帧 | 上行: 文本行"| MAIN
    SENSORS --- MLX
    SENSORS --- HCSR
    ACTUATORS --- SG90
    ACTUATORS --- LED
    ACTUATORS --- OLED
    ACTUATORS --- BUZZER
    CAM --- GUI
```

### 2.2 PC 端模块职责

| 模块 | 文件 | 行数 | 核心职责 |
|------|------|------|----------|
| **主控 & GUI** | `app_gui.py` | ~830 | tkinter 界面、状态机调度、业务流程编排 |
| **人脸引擎** | `yolo_detector.py` | ~710 | 4 级检测后端自动降级 + 3 级识别策略 |
| **串口协议** | `serial_protocol.py` | ~150 | 8 字节帧封装、后台 RX 线程、正则解析 |
| **人员数据库** | `face_db.py` | ~160 | JSON 持久化、CRUD、时段权限判断 |
| **通行记录** | `record_log.py` | ~125 | CSV 追加写入、循环覆盖、导出 |
| **口罩检测** | `mask_detector.py` | ~145 | ONNX / HSV 颜色启发式双模检测 |
| **人脸录入** | `face_enroll.py` | ~170 | 摄像头拍照、清晰度检测、入库 |

### 2.3 STM32 固件分层

```
AFTA_keil/
├── CORE/              # Cortex-M3 内核启动文件
├── FWLIB/             # STM32 标准外设库 v3.5.0
├── SYSTEM/            # 系统抽象层
│   ├── delay.c        # SysTick 微秒/毫秒延时
│   ├── sys.c          # 系统时钟配置 72MHz
│   └── usart.c        # USART1 中断帧接收
├── HARDWARE/          # 外设驱动层（6 个模块）
│   ├── MLX90614/      # SMBus 红外测温
│   ├── UltrasonicWave/# TIM3 + EXTI 超声波测距
│   ├── SteerGear/     # TIM2 PWM 舵机
│   ├── WS2812/        # GPIO 位带 RGB LED
│   ├── OLED/          # SSD1306 SPI 显示
│   └── BH1750/        # 光照传感器（预留）
└── USER/
    └── main.c         # 应用主循环
```

### 2.4 GUI 状态机

通行流程由 tkinter `root.after(50, ...)` 驱动的状态机管理：

```mermaid
stateDiagram-v2
    [*] --> idle: 系统启动
    idle --> detecting: 超声波距离 < 10cm
    detecting --> detecting: 持续检测人脸
    detecting --> verifying: 检测到人脸 (置信度 > 0.5)
    detecting --> idle: 人员离开 (> 20cm, 5s 超时)
    verifying --> granted: 身份匹配 + 时段通过 + 体温正常
    verifying --> denied: 身份未知 / 时段外 / 体温异常
    verifying --> idle: 体温请求超时 (5s)
    granted --> idle: 5s 后自动关门
    denied --> idle: 3s 红灯闪烁后复位
```

**关键时序参数**：

| 参数 | 值 | 说明 |
|------|-----|------|
| 帧处理周期 | 50 ms | `root.after(50, _update_timer)` |
| 人脸匹配频率 | 每 5 帧 | 降低 CPU 占用 |
| 距离轮询间隔 | 500 ms | 串口请求 HC-SR04 |
| 体温请求超时 | 5 s | 无响应自动复位 |
| 开门保持时间 | 5 s | 舵机 90° → 延时 → 0° |
| 拒绝报警时长 | 3 s | RGB 红灯 300ms 交替闪烁 |

### 2.5 口罩检测

在身份核验阶段，系统可选的口罩检测模块对被检测人脸进行口罩佩戴判断。未佩戴口罩时直接拒绝通行。

**双模策略**：

| 策略 | 方法 | 说明 |
|------|------|------|
| **主方案** | ONNX MobileNetV2 二分类 | 128×128 输入，需要 `face_mask_classifier.onnx` 模型 |
| **后备方案** | HSV 颜色启发式 | 无模型时自动回退 |

**HSV 颜色启发式原理**：截取人脸下半部分（55%~95% 高度区域），在 HSV 空间中检测蓝色、白色、绿色、黑色、灰色五类口罩典型色。当这五类颜色的像素覆盖率超过 12% 时判定为已佩戴口罩。

```python
# app_gui.py — 每帧 _process_frame() 中调用
if self.mask_detector is not None and best_det is not None:
    x, y, w, h = best_det.bbox
    face_roi = frame[y:y+h, x:x+w]
    ok, conf = self.mask_detector.predict(face_roi)
    self._mask_ok = ok
    self._mask_conf = conf
    if not ok:
        self._access_denied("未佩戴口罩", "mask_reject",
                           f"口罩置信度: {conf:.2f}")
        return
```

### 2.6 远程开门

上位机提供独立于自动门禁流程的**管理员远程控制**功能，可在 GUI 控制面板中直接操控门禁开关。

**实现方式**：
- GUI 控制面板新增 `🔑 远程开门` / `🔑 远程关门` 按钮
- 底层复用现有 `SerialProtocol.door_open()` / `door_close()` → `CMD 0x03 SetServo`
- 操作日志标注 `[远程] 管理员远程开门` / `[远程] 管理员远程关门`
- 不经过人脸识别和体温检测流程，直接控制舵机

```python
# app_gui.py — 远程控制
def _on_remote_door_open(self):
    self.serial_proto.door_open()         # → CMD 0x03, angle=90
    self._log_status("[远程] 管理员远程开门")

def _on_remote_door_close(self):
    self.serial_proto.door_close()        # → CMD 0x03, angle=0
    self._log_status("[远程] 管理员远程关门")
```

---

## 3. 硬件设计

### 3.1 硬件实物

> 📸 **插入实物照片**：[此处放置系统整体装配照片]

| 照片位置 | 说明 |
|----------|------|
| 图 3-1 | 系统整体装配（STM32 开发板 + 传感器 + 舵机 + OLED） |
| 图 3-2 | MLX90614 红外测温模块特写 |
| 图 3-3 | HC-SR04 超声波模块与舵机门锁结构 |

### 3.2 硬件拓扑

```mermaid
flowchart LR
    MCU["STM32F103C8\nCortex-M3 @ 72MHz"] 

    MCU -->|"PA2(SCL),PA3(SDA)\nGPIO 模拟 SMBus"| MLX90614["MLX90614\n红外测温"]
    MCU -->|"PB10(Trig),PB11(Echo)\nTIM3 + EXTI11"| HCSR04["HC-SR04\n超声波测距"]
    MCU -->|"PA1(TIM2_CH2)\nPWM 50Hz"| SG90["SG90 舵机\n0°~90°"]
    MCU -->|"PA0\nGPIO 位带协议"| WS2812["WS2812\nRGB LED"]
    MCU -->|"PB8-9,PE1-3\nGPIO 模拟 SPI"| OLED["SSD1306\n128×64 OLED"]
    MCU -->|"PB0\nGPIO 上拉输入"| TAMPER["防撬微动开关\nNC 常闭"]
    MCU -->|"PB1\nGPIO 推挽输出"| BUZZER["有源蜂鸣器"]
    MCU -->|"PA9(TX),PA10(RX)\nUSART1"| CH340["CH340G\nUSB-TTL"]
```

### 3.3 外设资源完整映射

| 外设 | 型号 | 接口 | 引脚 | 关键参数 |
|------|------|------|------|----------|
| 红外测温 | MLX90614 | GPIO 模拟 SMBus | PA2(SCL), PA3(SDA) | 精度 ±0.5°C, PEC CRC-8 校验 |
| 超声波 | HC-SR04 | TIM3 + EXTI11 | PB10(Trig), PB11(Echo) | 分辨率 1.7mm/tick |
| 舵机 | SG90 | TIM2_CH2 PWM | PA1 | 50Hz, 脉宽 0.5~2.5ms |
| RGB LED | WS2812 | GPIO 位带 | PA0 | GRB 24-bit 协议 |
| OLED | 0.96" SSD1306 | GPIO 模拟 SPI | PB8(SDIN), PB9(SCLK), PE1(DC), PE2(RST), PE3(CS) | 128×64 像素, 中文支持 |
| 防撬开关 | 微动开关(NC) | GPIO 上拉输入 | PB0 | 3 次采样防抖确认 |
| 蜂鸣器 | 有源蜂鸣器 | GPIO 推挽 | PB1 | 与 LED 同步报警 |
| 串口 | CH340G | USART1 | PA9(TX), PA10(RX) | 115200 8N1 |

### 3.4 核心驱动时序

**MLX90614 — SMBus 红外测温协议**：

使用纯 GPIO 模拟 SMBus（82.5 kHz），完整的一次温度读取涉及 5 次总线操作 + CRC 校验：

```c
// 温度读取核心流程
uint16_t raw = SMBus_ReadMemory(0x00, 0x07);  // SA=0x00, RAM_TOBJ1=0x07
float temp = raw * 0.02 - 273.15;             // 开尔文 → 摄氏度

// 每次读取包含:
// StartBit → SendByte(SA<<1|Wr) → SendByte(cmd) → RepeatedStart
// → SendByte(SA<<1|Rd) → RecvByte(ACK)→DataL, RecvByte(ACK)→DataH,
//    RecvByte(NACK)→PEC → StopBit
// → CRC-8 校验 (多项式 0x107), 失败则 goto repeat 重试
```

**HC-SR04 — 超声波测距**：

```c
// Trig 发送 8 个 40kHz 脉冲
for (i = 0; i < 8; i++) {
    CSB_TX(1); Delay_us(12);
    CSB_TX(0); Delay_us(12);
}
// TIM3 以 10µs/tick 计数 (PSC=71, ARR=10, 向下计数)
// EXTI11 下降沿中断 → 捕获 TIM3 计数值
// 距离 = status * 1.7 - 2 (mm)    // 340m/s × 10µs/2 = 1.7mm
```

---

## 4. 通信协议设计

### 4.1 协议分层

```mermaid
flowchart LR
    subgraph PC["PC 端"]
        APP["业务层\n(app_gui)"]
        PROT["协议层\n(serial_protocol.py)"]
        PHY_PC["物理层\n(pyserial)"]
    end

    subgraph STM32["STM32 端"]
        MAIN["业务层\n(main.c)"]
        USART["协议层\n(usart.c ISR)"]
        PHY_STM["物理层\n(USART1)"]
    end

    APP -->|"方法调用\nread_temp()"| PROT
    PROT -->|"8 字节帧\n0x55 CMD DATA[5] 0xBB"| PHY_PC
    PHY_PC <==>|"UART 115200 8N1"| PHY_STM
    PHY_STM -->|"中断接收\nFrame_Ready 标志"| USART
    USART -->|"switch(cmd)\n执行 + printf 响应"| MAIN
```

### 4.2 下行帧格式 (PC → STM32)

固定 **8 字节**二进制帧结构：

```
┌──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┐
│ 0x55 │ CMD  │ D[0] │ D[1] │ D[2] │ D[3] │ D[4] │ 0xBB │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┴──────┘
  帧头    命令  ═══════════ 数据区 (5 字节) ═══════════    帧尾
```

**命令表**：

| 命令 | 值 | 数据区 | 功能 | STM32 响应示例 |
|------|----|--------|------|----------------|
| `CMD_READ_TEMP` | `0x00` | 任意 | 读取红外体温 | `T:36.5\r\n` |
| `CMD_READ_DIST` | `0x01` | 任意 | 读取超声波距离 | `D:32.0\r\n` |
| `CMD_SET_RGB` | `0x02` | `[R,G,B,0,0]` | 设置 RGB LED 颜色 | `RGB:OK (FF0000)\r\n` |
| `CMD_SET_SERVO` | `0x03` | `[angle,0,0,0,0]` | 控制舵机角度 (0-90) | `SERVO:90\r\n` |
| `CMD_RGB_OFF` | `0x04` | 任意 | 关闭 RGB LED | `RGB:OFF\r\n` |
| `CMD_TAMPER_RESET` | `0x06` | 任意 | 复位防撬报警 | `TAMPER:0\r\n` |
| `CMD_TAMPER_STATUS` | `0x07` | 任意 | 查询防撬状态 | `TAMPER:1\r\n` |

### 4.3 上行数据 (STM32 → PC)

STM32 通过 `printf` 重定向到 USART1，发送 `\r\n` 结尾的 ASCII 文本行。PC 端后台 RX 线程按 `\n` 切分后正则匹配：

```python
# serial_protocol.py — 解析核心
def _parse(self, line):
    patterns = [
        (r'TEMP:\s*([\d\.\-]+)', self.on_temp),      # 体温
        (r'T[:\s]*([\d\.\-]+)',   self.on_temp),      # 体温 (短格式)
        (r'D2[:\s]*([\d\.\-]+)',  self.on_distance),   # 距离 (别名)
        (r'D[:\s]*([\d\.\-]+)',   self.on_distance),   # 距离
        (r'TAMPER:\s*(\d)',       self.on_tamper),     # 防撬状态
    ]
    for regex, callback in patterns:
        m = re.search(regex, line)
        if m:
            root.after(0, callback, float(m.group(1)))  # 线程安全注入
            break
```

> **设计要点**：文本行协议天然具备可读性和调试友好性；`root.after(0, fn)` 将串口数据安全注入 tkinter 主线程。

### 4.4 完整通信时序示例

```
场景：人员靠近 → 距离检测 → 人脸识别通过 → 体温检测 → 开门

PC → STM32:  [0x55 0x01 0x00 0x00 0x00 0x00 0x00 0xBB]    // 请求距离
STM32 → PC:  D:8.5\r\n                                       // 8.5cm, 触发检测
PC → STM32:  [0x55 0x00 0x00 0x00 0x00 0x00 0x00 0xBB]    // 请求体温
STM32 → PC:  T:36.3\r\n                                      // 体温正常
PC → STM32:  [0x55 0x02 0x00 0xFF 0x00 0x00 0x00 0xBB]    // RGB = 绿色
PC → STM32:  [0x55 0x03 0x5A 0x00 0x00 0x00 0x00 0xBB]    // 舵机 90° 开门
// ... 5 秒后 ...
PC → STM32:  [0x55 0x03 0x00 0x00 0x00 0x00 0x00 0xBB]    // 舵机 0° 关门
```

---

## 5. 人脸检测与识别

> ⭐ 本章是系统核心技术亮点：**四级检测后端自动降级 × 三级识别策略递进**
>
> **概念区分**：**检测**（Detection）回答"人脸在哪"，定位图像中的人脸区域；**识别**（Recognition）回答"这是谁"，将人脸 ROI 匹配到具体身份。两者各有多层后备，组合出 4×3 种运行路径。

### 5.1 检测后端：四级自动降级

`FaceDetector.__init__` 按优先级自动选择检测引擎，上层业务代码无感知：

```mermaid
flowchart TD
    START["FaceDetector.__init__()"] --> YUNET["① yuNet ONNX\nOpenCV FaceDetectorYN"]
    YUNET -->|"✅ 加载成功"| USE_YUNET["使用 yuNet\n320×320 → N×15 矩阵"]
    YUNET -->|"❌ 模型不存在/加载失败"| YOLOX["② YOLOX PyTorch\nyolox_s.pth"]
    YOLOX -->|"✅ 加载成功"| USE_YOLOX["使用 YOLOX\nletterbox 640×640"]
    YOLOX -->|"❌ torch 不可用/模型缺失"| ONNX["③ YOLOX ONNX\nonnxruntime 推理"]
    ONNX -->|"✅ 加载成功"| USE_ONNX["使用 ONNX Runtime\nCPU 推理"]
    ONNX -->|"❌ onnxruntime 不可用"| DEMO["④ Demo 模式\nHaar Cascade + 运动检测"]
    DEMO --> USE_DEMO["零外部依赖\n所有环境可用"]
```

### 5.2 识别策略：三级递进匹配

检测到人脸 ROI 后，`_match_face()` 按精度从高到低尝试三种匹配方案：

```mermaid
flowchart TD
    ROI["检测到人脸 ROI"] --> TIER1{"① face_recognition\n(dlib 128-d embedding)?"}
    TIER1 -->|"✅ 库可用"| EMB["提取 128-d 特征向量\n已知人脸位置 (0, w, h, 0)"]
    EMB --> EUC{"欧氏距离 < 0.6?"}
    EUC -->|是| MATCH1["✅ 匹配成功\n返回姓名"]
    EUC -->|否| FALLBACK

    TIER1 -->|"❌ 库不可用"| FALLBACK["② 区域 LBPH\n(8×8 网格, 59-bin 均匀 LBP)"]
    FALLBACK --> LBPH["每 cell 提取 LBP 直方图\n→ 拼接 3776 维特征向量"]
    LBPH --> CHI2{"卡方距离 →\n置信度 > 0.55?"}
    CHI2 -->|是| MATCH2["✅ 匹配成功\n返回姓名"]
    CHI2 -->|否| TIER3["③ 模板匹配\ncv2.matchTemplate\nTM_CCOEFF_NORMED"]
    TIER3 --> TM{"相关系数 > 0.20?"}
    TM -->|是| MATCH3["✅ 匹配成功\n返回姓名"]
    TM -->|否| UNKNOWN["❌ Unknown\n未知人员"]
```

### 5.3 核心代码：三级匹配入口

```python
def _match_face(self, face_img):
    """匹配检测到的人脸 → 返回姓名或 'Unknown'"""
    # 第一级：dlib 128-d embedding（最高精度）
    if self._use_face_recognition and self._ref_encodings:
        name = self._match_face_encoding(face_img)
        if name != 'Unknown':
            return name
        # 未匹配，降级到 LBPH
        if self._ref_faces:
            return self._match_face_fallback(face_img)
        return 'Unknown'

    # 第二级 + 第三级：LBPH → 模板匹配
    elif self._ref_faces:
        return self._match_face_fallback(face_img)

    return 'Unknown'
```

### 5.4 关键代码：dlib 128-d 嵌入匹配

```python
def _match_face_encoding(self, face_bgr):
    """使用 face_recognition 库的 128-d 嵌入向量进行匹配"""
    import face_recognition

    rgb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    # 关键优化：告诉 dlib 人脸填满整个图像，避免重新检测
    encodings = face_recognition.face_encodings(
        rgb, known_face_locations=[(0, w, h, 0)])

    if not encodings:
        return 'Unknown'

    face_encoding = encodings[0]
    best_name, best_distance = 'Unknown', 0.6  # 标准阈值

    for name, ref_encoding in self._ref_encodings.items():
        distance = np.linalg.norm(face_encoding - ref_encoding)
        if distance < best_distance:
            best_distance = distance
            best_name = name

    return best_name
```

### 5.5 关键代码：区域 LBPH 特征提取

```python
@staticmethod
def _uniform_lbp_hist(cell):
    """计算单个 cell 的 59-bin 均匀 LBP 直方图"""
    # LBP(8,1): 8 个采样点，半径 1
    offsets = [(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1)]
    padded = np.pad(cell, 1, mode='edge')
    center = padded[1:-1, 1:-1]

    # 逐位构造 LBP 码
    lbp = np.zeros_like(center, dtype=np.uint8)
    for k, (dy, dx) in enumerate(offsets):
        neighbour = padded[1+dy:1+dy+h, 1+dx:1+dx+w]
        lbp |= ((neighbour >= center).astype(np.uint8) << k)

    # 256 种 LBP 模式 → 59 个均匀 bins（≤2 次跳变）
    mapped = UNIFORM_TABLE[lbp]  # 预计算查找表
    hist = cv2.calcHist([mapped], [0], None, [59], [0, 59])
    cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
    return hist.flatten()
```

### 5.6 工程技巧

| 问题 | 解决方案 |
|------|----------|
| OpenCV 不支持中文渲染 | PIL + `msyh.ttc` 字体 → 转回 OpenCV |
| 中文路径导致 ONNX/图片加载失败 | 模型: 复制到 `D:/_yunet_afta.onnx` 纯 ASCII 路径；图片: `cv2.imdecode` 替代 `cv2.imread` |
| 人脸匹配性能 | 每 5 帧执行一次 + ROI 裁剪到 100×100 |
| 参考人脸加载兜底 | dlib 编码失败 → 自动保留灰度图做 LBPH 后备 |

---

## 6. 安全机制设计

> ⭐ 本章是系统第二个核心技术亮点：**防撬硬件报警 × 尾随视觉检测 × 分级时段权限**

### 6.1 安全机制全景图

```mermaid
flowchart TB
    subgraph PHYSICAL["🛡️ 物理安全层"]
        TAMPER["防撬检测\nPB0 NC 微动开关"]
        BUZZER_ALARM["蜂鸣器 + LED 报警\nWS2812 红灯闪烁"]
    end

    subgraph ACCESS["🔐 逻辑安全层"]
        IDENTITY["身份核验\n人脸识别 + 授权库匹配"]
        TEMP_CHECK["体温筛查\nMLX90614 < 37.3°C"]
        TIME_CHECK["时段权限\nallow_start ~ allow_end"]
        ROLE_CHECK["角色分级\nadmin 绕时段 / user 受时段限制"]
    end

    subgraph BEHAVIOR["👁️ 行为安全层"]
        TAILGATING["尾随检测\n连续 3 帧多人 → 禁止通行"]
        DUPLICATE["重复拒绝抑制\n同一人 10s 内不重复记录"]
        TIMEOUT["超时保护\n体温请求 5s → 自动复位"]
    end

    PHYSICAL --> ACCESS
    ACCESS --> BEHAVIOR
    BEHAVIOR --> RESULT["通行判定\n✅ granted / ❌ denied"]
```

### 6.2 防撬报警系统

**硬件原理**：PB0 外接常闭 (NC, Normally Closed) 微动开关，内部上拉。机箱闭合时 PB0=LOW，撬开时 PB0=HIGH。

**固件实现**（防抖 + 锁存 + 同步报警）：

```c
// main.c — 每 200ms 采样一次
if (PBin(0) == 1) {                    // 检测到撬开 (HIGH)
    debounce_cnt++;
    if (debounce_cnt >= 3) {           // 3 次连续确认 → 防抖
        tamper_alarm = 1;
    }
} else {
    if (debounce_cnt > 0) debounce_cnt--;
}
// 报警锁存（STM32 RAM 中，掉电丢失）— 只有 CMD 0x06 可复位
if (tamper_alarm) {
    // RGB 红灯 500ms 交替闪烁
    if ((tamper_tick & 0x3F) == 0) {        // 每 64 个 tick
        if (tamper_tick & 0x40)             // 交替亮灭
            WS2812_SetRGB(255, 0, 0);       // 红灯亮
        else
            WS2812_Off();                   // 红灯灭
    }
    PBout(1) = (tamper_tick & 0x40) ? 1 : 0; // 蜂鸣器同步
    // 仅上报一次
    if (!tamper_rpt) { printf("TAMPER:1\r\n"); tamper_rpt = 1; }
}
```

**PC 端联动**：收到 `TAMPER:1` → UI 警示图标 + 日志记录 + 管理员手动复位。

### 6.3 尾随检测

与超声波方案不同，本系统采用 **视觉多目标检测** 区分单人与多人：

```python
# app_gui.py — 每帧处理时调用
face_cnt = len([d for d in detections if d.confidence > 0.3])

if face_cnt > 1:
    self._tailgating_frame_count += 1          # 连续计数
else:
    self._tailgating_frame_count = max(0,      # 缓慢递减
        self._tailgating_frame_count - 1)

# 连续 3 帧多人 → 触发尾随报警
if self._tailgating_frame_count >= 3 and not self.tailgating_detected:
    self.tailgating_detected = True
    # → RGB 橙色 + UI 红色警示 + 禁止通行
```

| 防抖措施 | 参数 | 说明 |
|----------|------|------|
| 触发阈值 | 连续 3 帧 | 防止瞬时误检 |
| 解除延迟 | 2 秒 | 避免帧间抖动反复触发 |
| 冷却期 | 5 秒 | 防止同一事件重复报警 |
| 递减机制 | 每帧 -1 | 偶发多人不会累积触发 |

### 6.4 分级权限模型

```mermaid
flowchart LR
    REQ["通行请求"] --> MATCH{"人脸识别\n匹配成功?"}
    MATCH -->|"❌ 未知"| DENY1["拒绝: unknown"]
    MATCH -->|"✅ 匹配"| ROLE{"角色检查"}
    ROLE -->|"admin"| BYPASS["绕过时段限制\n全天 24h 通行"]
    ROLE -->|"user"| TIME{"时段检查\nallow_start~allow_end"}
    TIME -->|"时段内"| TEMP{"体温 < 37.3°C?"}
    TIME -->|"时段外"| DENY2["拒绝: time_deny"]
    BYPASS --> TEMP
    TEMP -->|"✅ 正常"| GRANT["通行授权 ✅"]
    TEMP -->|"❌ 超温"| DENY3["拒绝: temp_deny"]
```

**时段检查算法**（支持跨午夜，如 22:00 ~ 06:00）：

```python
def is_allowed_now(self) -> bool:
    now = datetime.datetime.now()
    current_m = now.hour * 60 + now.minute
    start_m   = start_h * 60 + start_m
    end_m     = end_h * 60 + end_m

    if end_m < start_m:           # 跨午夜
        end_m += 24 * 60
    if current_m < start_m:
        current_m += 24 * 60

    return start_m <= current_m <= end_m
```

---

## 7. 系统演示与总结

### 7.1 演示视频

> 🎬 **演示视频**：[此处嵌入或放置视频链接]

**演示场景建议**：

| 序号 | 场景 | 预期结果 | 时长 |
|------|------|----------|------|
| 1 | 授权人员 (林秋萌, admin) 靠近 | 人脸识别 → 体温正常 → 绿灯开门 → 5s 自动关闭 | ~20s |
| 2 | 授权人员在非通行时段 (用户) | 人脸识别通过 → 时段检查拒绝 → 红灯闪烁 | ~15s |
| 3 | 未授权陌生人靠近 | 人脸检测到但不匹配 → 标记 Unknown → 红灯报警 | ~15s |
| 4 | 尾随检测（两人同时出现） | 多人检测 → 橙色 LED 警告 → 禁止通行 | ~15s |
| 5 | 防撬演示（模拟机箱被打开） | 蜂鸣器响 + 红灯闪烁 + PC 报警 UI | ~10s |

### 7.2 技术总结

本系统通过 **异构双端架构** 和 **多层递进策略**，实现了从硬件传感器到 AI 推理的完整闭环：

```mermaid
flowchart LR
    subgraph SENSE["感知层"]
        HC["HC-SR04"] & MLX["MLX90614"] & CAM["USB 摄像头"]
    end
    subgraph COMPUTE["计算层"]
        DET["yuNet 人脸检测"] --> REC["三级识别匹配"]
        REC --> TEMP2["体温判定"]
    end
    subgraph DECIDE["决策层"]
        TEMP2 --> AUTH["身份+时段+体温\n三重综合判定"]
    end
    subgraph ACT["执行层"]
        AUTH --> SG90_2["SG90 开门"]
        AUTH --> LED2["RGB LED"]
        AUTH --> LOG2["CSV 记录"]
    end

    SENSE --> COMPUTE --> DECIDE --> ACT
```

**核心创新点**：

| 创新点 | 技术手段 | 工程价值 |
|--------|----------|----------|
| **四级检测降级** | yuNet → YOLOX → ONNX → Haar/运动检测 | 保证所有环境可用，不因缺依赖崩溃 |
| **三级识别递进** | dlib embedding → LBPH → 模板匹配 | 精度与鲁棒性兼顾，无 dlib 环境亦可运行 |
| **硬件防撬 + 视觉防尾随** | NC 微动开关 + 多帧视觉计数 | 物理 + 逻辑双重防护 |
| **协议分层设计** | 8 字节定长帧 + 文本行上行 | 解析简单、调试友好、跨平台 |
| **CJK 路径兼容** | ASCII 临时拷贝 + imdecode | 解决 Windows 中文路径业界常见痛点 |

### 7.3 已知局限与未来方向

| 局限 | 优先级 | 改进方向 |
|------|--------|----------|
| 无活体检测（照片可欺骗） | 🔴 高 | 集成眨眼检测或静默活体分类器 |
| 依赖 PC 端运行 | 🟡 中 | 探索树莓派/香橙派等边缘设备 |
| 模板匹配对光照/角度敏感 | 🟡 中 | 已内置 dlib embedding 作为主方案，LBPH/模板匹配仅作后备 |
| 单摄像头覆盖有限 | 🟢 低 | 双摄像头实现尾随检测全覆盖 |
| STM32 无 RTC 断电丢时钟 | 🟢 低 | 外接 DS3231 RTC 模块 |

---

> **谢谢！欢迎提问 🙋**
>
> ---
> 📄 **完整技术文档**：参见 `TECHNICAL_REPORT.md` (878 行)  
> 💻 **源码仓库**：`D:\stm32\work\作业\AFTA`  
> 🏷️ **版本**：v1.0 · 2026-07-10
