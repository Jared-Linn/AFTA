import { Section, Subsection, Table, Raw, CodeBlock, Aside } from "reacticle";
import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionSecurity() {
  return (
    <Section index="06" title="安全机制设计">
      <Aside tone="principle" label="⭐ 核心亮点">
        物理安全层 × 逻辑安全层 × 行为安全层 — 三纵深防御，从微动开关到视觉算法全链路覆盖。
      </Aside>

      <p>
        系统的安全机制覆盖三个层次：<strong>物理安全</strong>（防撬检测 + 声光报警）、
        <strong>逻辑安全</strong>（身份核验 + 体温筛查 + 时段权限 + 角色分级）、
        <strong>行为安全</strong>（尾随检测 + 重复抑制 + 超时保护），
        形成纵深防御体系。
      </p>

      {/* ── 6.1 安全全景 ── */}
      <Subsection index="6.1" title="三纵深安全全景">
        <MermaidRaw
          title="安全机制全景"
          chart={`flowchart TB
    subgraph PHYSICAL["🛡️ 物理安全层"]
        TAMPER["防撬检测\\nPB0 NC 微动开关"]
        ALARM["蜂鸣器 + LED 报警\\nWS2812 红灯闪烁"]
    end

    subgraph ACCESS["🔐 逻辑安全层"]
        IDENTITY["身份核验\\n人脸识别 + 授权库"]
        TEMP_CHECK["体温筛查\\nMLX90614 < 37.3°C"]
        TIME_CHECK["时段权限\\nallow_start ~ allow_end"]
        ROLE_CHECK["角色分级\\nadmin 绕时段 / user 受限"]
    end

    subgraph BEHAVIOR["👁️ 行为安全层"]
        TAILGATING["尾随检测\\n连续3帧多人→禁止"]
        DUPLICATE["重复拒绝抑制\\n同人10s不重复记录"]
        TIMEOUT["超时保护\\n体温请求5s→复位"]
    end

    PHYSICAL --> ACCESS
    ACCESS --> BEHAVIOR
    BEHAVIOR --> RESULT["通行判定\\n✅ granted / ❌ denied"]`}
        />
      </Subsection>

      {/* ── 6.2 防撬报警 ── */}
      <Subsection index="6.2" title="防撬报警系统">
        <p>
          <strong>硬件原理</strong>：PB0 外接常闭 (NC, Normally Closed) 微动开关，内部上拉。
          机箱闭合时 PB0 = LOW，撬开时 PB0 = HIGH。固件每 200ms 采样一次，需连续 3 次确认
          才触发报警，有效防止机械抖动误报。报警后状态锁存于 STM32 RAM 中（掉电丢失），
          只能通过上位机 CMD 0x06 指令复位。
        </p>

        <CodeBlock language="c" title="STM32 防撬检测固件" code={`// main.c — 每 200ms 采样一次
if (PBin(0) == 1) {                    // 检测到撬开 (HIGH)
    debounce_cnt++;
    if (debounce_cnt >= 3) {           // 3次连续确认 → 防抖
        tamper_alarm = 1;
    }
} else {
    if (debounce_cnt > 0) debounce_cnt--;
}
// 报警锁存（RAM中，掉电丢失）—— 只有 CMD 0x06 可复位
if (tamper_alarm) {
    // RGB 红灯 500ms 交替闪烁
    if ((tamper_tick & 0x3F) == 0) {
        if (tamper_tick & 0x40)
            WS2812_SetRGB(255, 0, 0);  // 亮
        else
            WS2812_Off();              // 灭
    }
    PBout(1) = (tamper_tick & 0x40) ? 1 : 0; // 蜂鸣器同步
    if (!tamper_rpt) { printf("TAMPER:1\\r\\n"); tamper_rpt = 1; }
}`} />

        <p>PC 端收到 <code>TAMPER:1</code> 后自动触发 UI 警示图标 + 日志记录，
        管理员需通过 GUI 面板手动发送 CMD 0x06 复位报警。</p>
      </Subsection>

      {/* ── 6.3 尾随检测 ── */}
      <Subsection index="6.3" title="尾随检测">
        <p>
          与超声波方案不同，本系统采用<strong>视觉多目标检测</strong>区分单人与多人：
          检测到多张人脸（confidence &gt; 0.3）时开始计数，连续 3 帧触发尾随报警，
          RGB 橙色指示灯 + UI 红色警示 + 禁止通行。
        </p>

        <CodeBlock language="python" title="尾随检测" code={`# app_gui.py — 每帧处理时调用
face_cnt = len([d for d in detections if d.confidence > 0.3])

if face_cnt > 1:
    self._tailgating_frame_count += 1      # 连续计数
else:
    self._tailgating_frame_count = max(0,  # 缓慢递减
        self._tailgating_frame_count - 1)

# 连续 3 帧多人 → 触发尾随报警
if self._tailgating_frame_count >= 3 and not self.tailgating_detected:
    self.tailgating_detected = True
    # → RGB 橙色 + UI 红色警示 + 禁止通行`} />

        <Table
          caption="尾随检测防抖措施"
          columns={[
            { key: "mech", label: "机制", align: "left" as const },
            { key: "val", label: "参数", align: "left" as const },
            { key: "why", label: "目的", align: "left" as const },
          ]}
          rows={[
            { mech: "触发阈值", val: "连续 3 帧", why: "防止单帧瞬时误检" },
            { mech: "解除延迟", val: "2 秒", why: "避免帧间抖动反复触发" },
            { mech: "冷却期", val: "5 秒", why: "防止同一事件重复报警" },
            { mech: "递减机制", val: "每帧 -1", why: "偶发多人不会累积触发" },
          ]}
        />
      </Subsection>

      {/* ── 6.4 分级权限 ── */}
      <Subsection index="6.4" title="分级权限模型">
        <p>
          系统支持两种角色：<strong>管理员 (admin)</strong> 全天 24h 通行，绕过时段检查；
          <strong>普通用户 (user)</strong> 受 <code>allow_start ~ allow_end</code> 时段限制。
          时段检查算法支持跨午夜场景（如 22:00 ~ 06:00）。
        </p>

        <MermaidRaw
          title="分级权限判定流程"
          chart={`flowchart LR
    REQ["通行请求"] --> MATCH{"人脸匹配?"}
    MATCH -->|"❌ 未知"| DENY1["拒绝: unknown"]
    MATCH -->|"✅ 匹配"| ROLE{"角色检查"}
    ROLE -->|"admin"| BYPASS["绕时段限制\\n全天24h"]
    ROLE -->|"user"| TIME{"时段检查"}
    TIME -->|"时段内"| TEMP{"体温 < 37.3°C?"}
    TIME -->|"时段外"| DENY2["拒绝: time_deny"]
    BYPASS --> TEMP
    TEMP -->|"✅ 正常"| GRANT["通行授权 ✅"]
    TEMP -->|"❌ 超温"| DENY3["拒绝: temp_deny"]`}
        />

        <CodeBlock language="python" title="时段检查（支持跨午夜）" code={`def is_allowed_now(self) -> bool:
    now = datetime.datetime.now()
    current_m = now.hour * 60 + now.minute
    start_m   = start_h * 60 + start_m
    end_m     = end_h * 60 + end_m

    if end_m < start_m:           # 跨午夜 如 22:00→06:00
        end_m += 24 * 60
    if current_m < start_m:
        current_m += 24 * 60

    return start_m <= current_m <= end_m`} />
      </Subsection>
    </Section>
  );
}
