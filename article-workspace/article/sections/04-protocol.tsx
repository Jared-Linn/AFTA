import { Section, Subsection, Table, Raw, CodeBlock } from "reacticle";
import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionProtocol() {
  return (
    <Section index="04" title="通信协议设计">
      <p>
        PC 与 STM32 之间的 UART 通信采用<strong>非对称协议</strong>：下行为 8 字节定长二进制帧
        （简洁可靠），上行为 printf 文本行（可读、可调试）。波特率 115200，8N1，无硬件流控。
      </p>

      {/* ── 协议分层 ── */}
      <Subsection index="4.1" title="协议分层模型">
        <MermaidRaw
          title="通信协议分层"
          chart={`flowchart LR
    subgraph PC["PC 端"]
        APP["业务层 (app_gui)"]
        PROT["协议层 (serial_protocol.py)"]
        PHY_PC["物理层 (pyserial)"]
    end

    subgraph STM32["STM32 端"]
        MAIN["业务层 (main.c)"]
        USART["协议层 (usart.c ISR)"]
        PHY_STM["物理层 (USART1)"]
    end

    APP -->|"方法调用 read_temp()"| PROT
    PROT -->|"8字节帧 0x55 CMD DATA[5] 0xBB"| PHY_PC
    PHY_PC <==>|"UART 115200 8N1"| PHY_STM
    PHY_STM -->|"中断接收 Frame_Ready 标志"| USART
    USART -->|"switch(cmd) 执行+printf响应"| MAIN`}
        />
      </Subsection>

      {/* ── 下行帧格式 ── */}
      <Subsection index="4.2" title="下行帧格式 (PC → STM32)">
        <p>
          固定 8 字节二进制帧，首字节 <code>0x55</code> 为帧头，末字节 <code>0xBB</code>
          为帧尾，中间 6 字节为命令码 + 5 字节数据区。
        </p>

        <CodeBlock language="text" title="8字节帧结构" code={`┌──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┐
│ 0x55 │ CMD  │ D[0] │ D[1] │ D[2] │ D[3] │ D[4] │ 0xBB │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┴──────┘
  帧头   命令   ═══════════ 数据区 (5字节) ═══════════   帧尾`} />

        <Table
          caption="命令表"
          columns={[
            { key: "cmd", label: "命令", align: "left" as const },
            { key: "hex", label: "值", align: "left" as const },
            { key: "data", label: "数据区", align: "left" as const },
            { key: "fn", label: "功能", align: "left" as const },
            { key: "resp", label: "STM32 响应", align: "left" as const },
          ]}
          rows={[
            { cmd: "CMD_READ_TEMP", hex: "0x00", data: "任意", fn: "读取红外体温", resp: "T:36.5\\r\\n" },
            { cmd: "CMD_READ_DIST", hex: "0x01", data: "任意", fn: "读取超声波距离", resp: "D:32.0\\r\\n" },
            { cmd: "CMD_SET_RGB", hex: "0x02", data: "[R,G,B,0,0]", fn: "设置 RGB LED", resp: "RGB:OK (FF0000)\\r\\n" },
            { cmd: "CMD_SET_SERVO", hex: "0x03", data: "[angle,0,0,0,0]", fn: "舵机角度 0-90", resp: "SERVO:90\\r\\n" },
            { cmd: "CMD_RGB_OFF", hex: "0x04", data: "任意", fn: "关闭 LED", resp: "RGB:OFF\\r\\n" },
            { cmd: "CMD_TAMPER_RESET", hex: "0x06", data: "任意", fn: "复位防撬报警", resp: "TAMPER:0\\r\\n" },
            { cmd: "CMD_TAMPER_STATUS", hex: "0x07", data: "任意", fn: "查询防撬状态", resp: "TAMPER:1\\r\\n" },
          ]}
        />
      </Subsection>

      {/* ── 上行数据 ── */}
      <Subsection index="4.3" title="上行数据 (STM32 → PC)">
        <p>
          STM32 通过 <code>printf</code> 重定向到 USART1，发送 <code>\r\n</code> 结尾的 ASCII
          文本行。PC 端后台 RX 线程按 <code>\n</code> 切分后，通过正则匹配分派到对应回调函数。
          所有回调通过 <code>root.after(0, fn)</code> 安全注入 tkinter 主线程。
        </p>

        <CodeBlock language="python" title="上行数据解析核心" code={`# serial_protocol.py — _parse()
def _parse(self, line):
    patterns = [
        (r'TEMP:\\\\s*([\\\\d\\\\.\\\\-]+)', self.on_temp),
        (r'T[:\\\\s]*([\\\\d\\\\.\\\\-]+)',   self.on_temp),
        (r'D2[:\\\\s]*([\\\\d\\\\.\\\\-]+)',  self.on_distance),
        (r'D[:\\\\s]*([\\\\d\\\\.\\\\-]+)',   self.on_distance),
        (r'TAMPER:\\\\s*(\\\\d)',             self.on_tamper),
    ]
    for pat, attr in patterns:
        m = re.match(pat, line, re.IGNORECASE)
        if m:
            cb = getattr(self, attr, None)
            if cb:
                try:
                    cb(float(m.group(1)))
                except ValueError:
                    cb(m.group(1))
            break`} />
      </Subsection>

      {/* ── 完整时序示例 ── */}
      <Subsection index="4.4" title="完整通信时序示例">
        <p>以下是一次完整通行流程中的全部串口交互：</p>

        <CodeBlock language="text" title="通行完整通信时序" code={`// 人员靠近 → 距离检测 → 人脸识别通过 → 体温 → 开门
PC → STM32:  [0x55 0x01 0x00 0x00 0x00 0x00 0x00 0xBB]   // 请求距离
STM32 → PC:  D:8.5\\r\\n                                      // 8.5cm，触发
PC → STM32:  [0x55 0x00 0x00 0x00 0x00 0x00 0x00 0xBB]   // 请求体温
STM32 → PC:  T:36.3\\r\\n                                     // 体温正常
PC → STM32:  [0x55 0x02 0x00 0xFF 0x00 0x00 0x00 0xBB]   // RGB = 绿色
PC → STM32:  [0x55 0x03 0x5A 0x00 0x00 0x00 0x00 0xBB]   // 舵机 90° 开门
// ... 5 秒后 ...
PC → STM32:  [0x55 0x03 0x00 0x00 0x00 0x00 0x00 0xBB]   // 舵机 0° 关门`} />
      </Subsection>
    </Section>
  );
}
