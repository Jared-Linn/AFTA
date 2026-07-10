import { Section, Subsection, Table, Raw, Conclusion } from "reacticle";
import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionDemo() {
  return (
    <Section index="07" title="系统演示与总结">
      {/* ── 7.1 演示场景 ── */}
      <Subsection index="7.1" title="演示场景">
        <p>
          🎬 <strong>演示视频</strong>：[在此处嵌入演示视频链接或播放器]
        </p>

        <Table
          caption="推荐演示场景（共约 75 秒）"
          columns={[
            { key: "no", label: "#", align: "left" as const },
            { key: "scene", label: "场景", align: "left" as const },
            { key: "expected", label: "预期结果", align: "left" as const },
            { key: "dur", label: "时长", align: "left" as const },
          ]}
          rows={[
            { no: "1", scene: "授权人员 (admin) 靠近", expected: "人脸识别 → 体温正常 → 绿灯开门 → 5s 自动关闭", dur: "~20s" },
            { no: "2", scene: "用户非通行时段", expected: "人脸识别通过 → 时段检查拒绝 → 红灯闪烁", dur: "~15s" },
            { no: "3", scene: "未授权陌生人", expected: "人脸检测到但不匹配 → Unknown → 红灯报警", dur: "~15s" },
            { no: "4", scene: "尾随检测（两人）", expected: "多人检测 → 橙色 LED 警告 → 禁止通行", dur: "~15s" },
            { no: "5", scene: "防撬演示", expected: "蜂鸣器 + 红灯闪烁 + PC 报警 UI", dur: "~10s" },
          ]}
        />
      </Subsection>

      {/* ── 7.2 技术总结 ── */}
      <Subsection index="7.2" title="技术总结">
        <p>
          本系统通过<strong>异构双端架构</strong>和<strong>多层递进策略</strong>，
          实现了从硬件传感器到 AI 推理的完整闭环——感知层采集数据，计算层完成检测与识别，
          决策层综合身份 / 时段 / 体温三重判定，执行层控制门锁与状态指示。
        </p>

        <MermaidRaw
          title="四层技术架构"
          chart={`flowchart LR
    subgraph SENSE["感知层"]
        HC["HC-SR04"] & MLX["MLX90614"] & CAM["USB摄像头"]
    end
    subgraph COMPUTE["计算层"]
        DET["yuNet 检测"] --> REC["两级识别"]
        REC --> TEMP2["体温判定"]
    end
    subgraph DECIDE["决策层"]
        TEMP2 --> AUTH["身份+时段+体温\\n三重综合判定"]
    end
    subgraph ACT["执行层"]
        AUTH --> SG902["SG90 开门"]
        AUTH --> LED2["RGB LED"]
        AUTH --> LOG2["CSV 记录"]
    end

    SENSE --> COMPUTE --> DECIDE --> ACT`}
        />

        <Table
          caption="核心创新点"
          columns={[
            { key: "innovation", label: "创新点", align: "left" as const },
            { key: "technique", label: "技术手段", align: "left" as const },
            { key: "value", label: "工程价值", align: "left" as const },
          ]}
          rows={[
            { innovation: "四级检测降级", technique: "yuNet → YOLOX → ONNX → Haar/运动检测", value: "保证所有环境可用，不因缺依赖崩溃" },
            { innovation: "两级识别递进", technique: "dlib embedding → LBPH", value: "精度与鲁棒性兼顾，无 dlib 环境亦可运行" },
            { innovation: "硬件防撬 + 视觉防尾随", technique: "NC 微动开关 + 多帧视觉计数", value: "物理 + 逻辑双重防护" },
            { innovation: "协议分层设计", technique: "8 字节定长帧 + 文本行上行", value: "解析简单、调试友好、跨平台" },
            { innovation: "CJK 路径兼容", technique: "ASCII 临时拷贝 + imdecode", value: "解决 Windows 中文路径业界常见痛点" },
          ]}
        />
      </Subsection>

      {/* ── 7.3 局限与展望 ── */}
      <Subsection index="7.3" title="已知局限与未来方向">
        <Table
          caption="局限与改进方向"
          columns={[
            { key: "limit", label: "局限", align: "left" as const },
            { key: "pri", label: "优先级", align: "left" as const },
            { key: "fix", label: "改进方向", align: "left" as const },
          ]}
          rows={[
            { limit: "无活体检测（照片可欺骗）", pri: "🔴 高", fix: "集成眨眼检测或静默活体分类器" },
            { limit: "依赖 PC 端运行", pri: "🟡 中", fix: "探索树莓派/香橙派等边缘设备" },
            { limit: "LBPH/模板匹配对光照/角度敏感", pri: "🟡 中", fix: "已内置 dlib embedding 作为主方案，后备仅应急" },
            { limit: "单摄像头覆盖有限", pri: "🟢 低", fix: "双摄像头实现尾随检测全覆盖" },
            { limit: "STM32 无 RTC 断电丢时钟", pri: "🟢 低", fix: "外接 DS3231 RTC 模块" },
          ]}
        />
      </Subsection>

      <Conclusion>
        <p>
          感谢聆听！欢迎提问与交流 🙋
        </p>
        <p>
          📄 完整技术文档：<code>TECHNICAL_REPORT.md</code> (878 行) ·
          💻 源码仓库：<code>D:\stm32\work\作业\AFTA</code> ·
          🏷️ 版本 v1.0 · 2026-07-10
        </p>
      </Conclusion>
    </Section>
  );
}
