import { Section, Subsection, Table, Raw, CodeBlock } from "reacticle";
import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionHardware() {
  return (
    <Section index="03" title="硬件设计">
      <p>
        STM32F103C8 (Cortex-M3 @ 72MHz) 通过 GPIO、定时器、中断资源驱动 8 个外设，
        构成完整的传感器采集与执行器控制硬件层。
      </p>

      <Subsection index="3.1" title="硬件拓扑">
        <MermaidRaw
          title="硬件拓扑"
          chart={`flowchart LR
    MCU["STM32F103C8\\nCortex-M3 @ 72MHz"]
    MCU -->|"PA2,PA3 · SMBus"| MLX["MLX90614\\n红外测温"]
    MCU -->|"PB10,PB11 · TIM3+EXTI"| HCSR["HC-SR04\\n超声波"]
    MCU -->|"PA1 · PWM 50Hz"| SG90["SG90 舵机"]
    MCU -->|"PA0 · GPIO位带"| LED["WS2812\\nRGB LED"]
    MCU -->|"PB8-9,PE1-3 · SPI"| OLED["SSD1306\\n128x64 OLED"]
    MCU -->|"PB0 · 上拉"| TAMPER["防撬开关"]
    MCU -->|"PB1 · 推挽"| BUZZER["蜂鸣器"]
    MCU -->|"PA9,PA10 · USART1"| CH340["CH340G"]`}
        />
        <p>
          📸 <strong>实物照片位置</strong>：系统整体装配 / MLX90614 模块特写 /
          舵机门锁结构 — 请在此处插入对应照片。
        </p>
      </Subsection>

      <Subsection index="3.2" title="外设资源完整映射">
        <Table
          caption="STM32 外设资源分配"
          columns={[
            { key: "dev", label: "外设", align: "left" as const },
            { key: "model", label: "型号", align: "left" as const },
            { key: "iface", label: "接口", align: "left" as const },
            { key: "pins", label: "引脚", align: "left" as const },
            { key: "param", label: "关键参数", align: "left" as const },
          ]}
          rows={[
            { dev: "红外测温", model: "MLX90614", iface: "GPIO 模拟 SMBus", pins: "PA2, PA3", param: "±0.5°C, CRC-8 PEC" },
            { dev: "超声波", model: "HC-SR04", iface: "TIM3 + EXTI11", pins: "PB10, PB11", param: "分辨率 1.7mm/tick" },
            { dev: "舵机", model: "SG90", iface: "TIM2_CH2 PWM", pins: "PA1", param: "50Hz, 0.5~2.5ms" },
            { dev: "RGB LED", model: "WS2812", iface: "GPIO 位带协议", pins: "PA0", param: "GRB 24-bit" },
            { dev: "OLED", model: '0.96" SSD1306', iface: "GPIO 模拟 SPI", pins: "PB8,9, PE1-3", param: "128×64, 中文" },
            { dev: "防撬开关", model: "微动开关 NC", iface: "GPIO 上拉输入", pins: "PB0", param: "3 次采样防抖" },
            { dev: "蜂鸣器", model: "有源", iface: "GPIO 推挽", pins: "PB1", param: "与 LED 同步" },
            { dev: "串口", model: "CH340G", iface: "USART1", pins: "PA9(TX), PA10(RX)", param: "115200 8N1" },
          ]}
        />
      </Subsection>

      <Subsection index="3.3" title="核心驱动时序">
        <p>
          <strong>MLX90614 — SMBus 红外测温</strong>：纯 GPIO 模拟 SMBus 协议
          (~82.5 kHz)，每次读取包含 START → 写命令 → RepeatedStart → 读数据+PEC →
          STOP 共 5 次总线操作。CRC-8 (多项式 0x107) 校验失败自动重试。
        </p>

        <CodeBlock
          language="c"
          title="MLX90614 温度读取"
          code={`uint16_t raw = SMBus_ReadMemory(0x00, 0x07);  // TOBJ1
float temp = raw * 0.02 - 273.15;              // K → °C
// PEC CRC-8 校验 (多项式 0x107)，失败则 goto repeat 重试`}
        />

        <p>
          <strong>HC-SR04 — 超声波测距</strong>：Trig 发送 8 个 40kHz 脉冲，
          TIM3 以 10µs/tick 计数 (PSC=71, ARR=10)，Echo 下降沿触发 EXTI11
          捕获计数值：<code>distance = status × 1.7 − 2 (mm)</code>。
        </p>
      </Subsection>
    </Section>
  );
}
