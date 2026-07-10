import { Section, Subsection, Aside, Table, Raw } from "reacticle";
import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionOverview() {
  return (
    <Section index="01" title="项目概述">
      {/* ── 1.1 行业痛点 ── */}
      <Subsection index="1.1" title="行业痛点与项目定位">
        <p>
          传统门禁系统长期面临三大核心问题：<strong>身份伪造</strong>（IC
          卡可复制、密码可泄露，无法确保"人证合一"）、<strong>缺乏健康筛查</strong>
          （人工测温效率低、接触式风险高）、<strong>记录不可追溯</strong>
          （纸质登记在安全事件发生后无法准确审计）。
        </p>
        <p>
          <strong>AFTA</strong>（AI-powered Face &amp; Temperature
          Access）是一套融合人脸识别、非接触测温、分级权限管理的智能门禁系统。
          采用 STM32F103 (Cortex-M3) + PC 上位机双端联动架构，实现"人员检测
          → 身份核验 → 体温筛查 → 门禁控制 → 记录存档"的完整安全通行闭环。
        </p>

        <Aside tone="principle" label="核心设计决策">
          为什么是 STM32 + PC 双端架构？STM32 负责硬实时传感器采集与执行器控制（微秒级
          PWM / 超声波时序），PC 负责 AI 推理计算（深度学习人脸识别）。两者通过 UART
          松耦合通信，各取所长，任一端的升级不影响另一端。
        </Aside>
      </Subsection>

      {/* ── 1.2 核心指标 ── */}
      <Subsection index="1.2" title="核心指标">
        <Table
          caption="系统性能指标"
          columns={[
            { key: "metric", label: "指标", align: "left" as const },
            { key: "value", label: "数值", align: "left" as const },
          ]}
          rows={[
            { metric: "人脸检测距离", value: "≤ 50 cm（USB 摄像头，经验值）" },
            { metric: "体温检测精度", value: "±0.5°C（MLX90614）" },
            { metric: "端到端响应时间", value: "< 3 秒（触发至判定）" },
            { metric: "识别准确率", value: "≥ 95%（dlib 库基准性能）" },
            { metric: "通行记录容量", value: "1000 条（CSV 持久化）" },
          ]}
        />
      </Subsection>

      {/* ── 1.3 核心业务流程 ── */}
      <Subsection index="1.3" title="核心业务流程">
        <p>
          系统以超声波测距为触发起点，串联人脸检测、身份识别、时段检查、体温检测四道关卡，
          任一关卡不通过即拒绝通行并记录原因。
        </p>

        <MermaidRaw
          title="核心业务流程"
          chart={`flowchart TD
    A["人员靠近\\nHC-SR04 < 10cm"] --> B["启动摄像头\\n人脸检测"]
    B --> C{"检测到人脸?"}
    C -->|否| B
    C -->|是| D["人脸识别匹配\\ndlib embedding"]
    D --> E{"身份在库中?"}
    E -->|否| F["⚠ 未知人员\\n红灯, 保持关门"]
    E -->|是| G{"通行时段?"}
    G -->|否| H["⏰ 时段外\\n红灯, 保持关门"]
    G -->|是| I["MLX90614\\n红外测温"]
    I --> J{"体温 < 37.3°C?"}
    J -->|超温| K["🌡 体温异常\\n红灯, 保持关门"]
    J -->|正常| L["✅ 通行授权\\n绿灯 → SG90开门5s\\n记录CSV"]
    L --> M["自动关门\\n返回待机"]
    F --> M
    H --> M
    K --> M`}
        />

        <p>
          流程中每条拒绝路径都有明确的失败原因记录（unknown / time_deny /
          temp_reject），为事后审计提供完整 trace。
        </p>
      </Subsection>

      {/* ── 1.4 设计目标 ── */}
      <Subsection index="1.4" title="设计目标">
        <Table
          caption="三大设计目标"
          columns={[
            { key: "dim", label: "维度", align: "left" as const },
            { key: "goal", label: "目标", align: "left" as const },
            { key: "tech", label: "关键支撑技术", align: "left" as const },
          ]}
          rows={[
            {
              dim: "安全可靠",
              goal: "人脸 + 体温双重核验，防止尾随",
              tech: "dlib embedding + MLX90614 + 多目标检测",
            },
            {
              dim: "实时高效",
              goal: "触发到结果反馈 < 3 秒",
              tech: "yuNet 0.1s 检测 + 串口 115200bps",
            },
            {
              dim: "可追溯",
              goal: "完整通行记录持久化",
              tech: "CSV 1000 条 + 一键导出 + 秒级时间戳",
            },
          ]}
        />
      </Subsection>

      {/* ── 1.5 功能总览 ── */}
      <Subsection index="1.5" title="功能总览">
        <Table
          caption="系统功能矩阵"
          columns={[
            { key: "cat", label: "分类", align: "left" as const },
            { key: "funcs", label: "功能", align: "left" as const },
          ]}
          rows={[
            { cat: "身份核验", funcs: "人脸检测、人脸识别（两级降级）、口罩检测" },
            { cat: "健康筛查", funcs: "非接触红外体温测量" },
            { cat: "门禁控制", funcs: "舵机模拟开关门、RGB 状态指示、OLED 本地显示、管理员远程开门/关门" },
            { cat: "权限管理", funcs: "角色分级（管理员 / 普通用户）、分时段通行控制" },
            { cat: "安全防护", funcs: "防撬报警、尾随检测（多目标同时出现）" },
            { cat: "数据管理", funcs: "人员信息管理、通行记录查询与导出、人脸录入" },
          ]}
        />
      </Subsection>
    </Section>
  );
}
