import { Section, Subsection, Table, Raw, CodeBlock } from "reacticle";

import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionArchitecture() {
  return (
    <Section index="02" title="系统总体架构">
      <p>
        系统采用<strong>异构双端协同</strong>设计，上位机 (PC/Python) 负责 AI 推理与业务逻辑，
        下位机 (STM32F103) 负责实时传感器采集与执行器控制，双方通过 UART 串行链路松耦合通信。
      </p>

      {/* ── 2.1 整体架构 ── */}
      <Subsection index="2.1" title="整体架构图">
        <MermaidRaw
          title="系统架构"
          chart={`flowchart TB
    subgraph PC["🖥️ 上位机 (PC / Python)"]
        GUI["app_gui.py · tkinter 状态机"]
        YOLO["yolo_detector.py · 人脸引擎"]
        DB["face_db.py · JSON 人员库"]
        LOG["record_log.py · CSV 记录"]
        SERIAL["serial_protocol.py · pyserial"]
        MASK["mask_detector.py · 口罩检测"]
        GUI <--> YOLO
        GUI <--> DB
        GUI <--> LOG
        GUI <--> SERIAL
        GUI <--> MASK
    end

    subgraph STM32["🔌 下位机 (STM32F103C8)"]
        MAIN["main.c · 主循环"]
        SENSORS["传感器驱动"]
        ACTUATORS["执行器驱动"]
        MAIN --- SENSORS
        MAIN --- ACTUATORS
    end

    subgraph HW["📡 外设硬件"]
        MLX["MLX90614 · 测温"]
        HCSR["HC-SR04 · 测距"]
        SG90["SG90 · 舵机"]
        LED["WS2812 · RGB"]
        OLED["OLED · 显示"]
        BUZZER["蜂鸣器+防撬"]
        CAM["USB 摄像头"]
    end

    SERIAL <==>|"UART 115200 8N1"| MAIN
    SENSORS --- MLX
    SENSORS --- HCSR
    ACTUATORS --- SG90
    ACTUATORS --- LED
    ACTUATORS --- OLED
    ACTUATORS --- BUZZER
    CAM --- GUI`}
        />
      </Subsection>

      {/* ── 2.2 PC 端模块 ── */}
      <Subsection index="2.2" title="PC 端模块职责">
        <Table
          caption="上位机模块一览"
          columns={[
            { key: "mod", label: "模块", align: "left" as const },
            { key: "file", label: "文件", align: "left" as const },
            { key: "role", label: "核心职责", align: "left" as const },
          ]}
          rows={[
            { mod: "主控 & GUI", file: "app_gui.py", role: "tkinter 界面、状态机调度、业务流程编排" },
            { mod: "人脸引擎", file: "yolo_detector.py", role: "4 级检测后端自动降级 + 3 级识别策略" },
            { mod: "串口协议", file: "serial_protocol.py", role: "8 字节帧封装、后台 RX 线程、正则解析" },
            { mod: "人员数据库", file: "face_db.py", role: "JSON 持久化、CRUD、时段权限判断" },
            { mod: "通行记录", file: "record_log.py", role: "CSV 追加写入、循环覆盖、导出" },
            { mod: "口罩检测", file: "mask_detector.py", role: "ONNX / HSV 颜色启发式双模检测" },
          ]}
        />
      </Subsection>

      {/* ── 2.3 GUI 状态机 ── */}
      <Subsection index="2.3" title="GUI 状态机">
        <p>
          通行流程由 tkinter <code>root.after(50)</code> 驱动的状态机管理，具有明确的
          状态转移、超时保护和自动复位机制。
        </p>

        <MermaidRaw
          title="GUI 状态机"
          chart={`stateDiagram-v2
    [*] --> idle: 系统启动
    idle --> detecting: 超声波距离 < 10cm
    detecting --> detecting: 持续检测人脸
    detecting --> verifying: 检测到人脸 (置信度 > 0.5)
    detecting --> idle: 人员离开 (≥ 10cm，立即复位)
    verifying --> granted: 身份+时段+体温 通过
    verifying --> denied: 身份未知/时段外/体温异常
    verifying --> idle: 体温请求超时 (5s)
    granted --> idle: 5s后自动关门
    denied --> idle: 3s红灯闪烁后复位`}
        />

        <Table
          caption="关键时序参数"
          columns={[
            { key: "param", label: "参数", align: "left" as const },
            { key: "val", label: "值", align: "left" as const },
            { key: "note", label: "说明", align: "left" as const },
          ]}
          rows={[
            { param: "帧处理周期", val: "50 ms", note: "root.after(50, _update_timer)" },
            { param: "人脸匹配频率", val: "每 5 帧", note: "降低 CPU 占用" },
            { param: "距离轮询间隔", val: "500 ms", note: "串口请求 HC-SR04" },
            { param: "体温请求超时", val: "5 s", note: "无响应自动复位" },
            { param: "开门保持", val: "5 s", note: "舵机 90° → 延时 → 0°" },
            { param: "拒绝报警", val: "3 s", note: "RGB 红灯 300ms 交替闪烁" },
          ]}
        />
      </Subsection>

      {/* ── 2.4 口罩检测 ── */}
      <Subsection index="2.4" title="口罩检测">
        <p>
          在身份核验阶段，可选的口罩检测模块对被检测人脸进行口罩佩戴判断。
          未佩戴口罩时直接拒绝通行。系统采用<strong>双模策略</strong>：
          ONNX MobileNetV2 二分类优先（128×128 输入），
          HSV 颜色启发式回退（截取人脸下半部分 55%~95% 高度区域，
          检测蓝/浅蓝/白/绿/黑/灰六类口罩典型色，覆盖率阈值 12%）。
        </p>

        <CodeBlock
          language="python"
          title="口罩检测调用"
          code={`# app_gui.py — _process_frame() 中调用
if self.mask_detector is not None and best_det is not None:
    x, y, w, h = best_det.bbox
    face_roi = frame[y:y+h, x:x+w]
    ok, conf = self.mask_detector.predict(face_roi)
    self._mask_ok = ok
    if not ok:
        self._access_denied("未佩戴口罩", "mask_reject",
                           f"口罩置信度: {conf:.2f}")
        return`}
        />
      </Subsection>

      {/* ── 2.5 远程开门 ── */}
      <Subsection index="2.5" title="远程开门">
        <p>
          上位机提供独立于自动门禁流程的<strong>管理员远程控制</strong>功能。
          GUI 控制面板提供专用的远程开门/关门按钮，
          底层复用 <code>CMD_READ_DIST</code> 命令帧直接控制舵机角度，
          操作日志标注 <code>[远程]</code> 前缀。
          不经过人脸识别和体温检测流程，直接完成门锁控制。
        </p>

        <CodeBlock
          language="python"
          title="远程开门控制"
          code={`def _on_remote_door_open(self):
    self.serial_proto.door_open()         # CMD 0x03, angle=90
    self._log_status("[远程] 管理员远程开门")

def _on_remote_door_close(self):
    self.serial_proto.door_close()        # CMD 0x03, angle=0
    self._log_status("[远程] 管理员远程关门")`}
        />
      </Subsection>
    </Section>
  );
}
