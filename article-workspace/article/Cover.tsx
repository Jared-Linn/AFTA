// Cover.tsx —— AFTA 智能门禁系统封面
// 模板 C · 上下分屏：上半深色块含标题，下半 STM32 芯片拓扑图
// 主题：shannon（暗色工程证据）

export function Cover() {
  return (
    <section
      className="ra-cover"
      aria-label="文章封面 — AFTA 智能门禁系统"
      data-ra-cover=""
      style={{
        position: "relative",
        width: "100%",
        maxWidth: "min(100%, 48rem, calc((100vh - 8rem) * 3 / 4))",
        margin: "0 auto var(--ra-space-7, 3rem) auto",
        aspectRatio: "3 / 4",
        overflow: "hidden",
        background: "var(--ra-color-surface, #1a1a1a)",
        color: "var(--ra-color-fg, inherit)",
        borderRadius: "var(--ra-radius-md, 0)",
        border: "1px solid var(--ra-color-border, currentColor)",
        isolation: "isolate",
      }}
    >
      {/* ── 上半区：深底标题区（约 38%）── */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: "38%",
          background: "var(--ra-color-bg, #121212)",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: "min(8%, 3rem) min(10%, 4rem)",
          zIndex: 2,
        }}
      >
        {/* 小标签 */}
        <span
          style={{
            fontSize: "var(--ra-text-xs, 0.72rem)",
            letterSpacing: "0.24em",
            textTransform: "uppercase",
            color: "var(--ra-color-accent, #f0a030)",
            marginBottom: "var(--ra-space-3, 0.75rem)",
            fontFamily: "var(--ra-font-mono, monospace)",
          }}
        >
          技术报告 · AIoT 嵌入式系统
        </span>

        {/* 主标题 */}
        <h1
          style={{
            margin: 0,
            fontSize: "clamp(1.5rem, 5.2vw, var(--ra-text-4xl, 2.8rem))",
            lineHeight: 1.08,
            fontWeight: "var(--ra-font-weight-bold, 700)",
            color: "var(--ra-color-fg, #f0f0e8)",
            letterSpacing: "-0.01em",
          }}
        >
          AFTA
        </h1>

        {/* 副标题 */}
        <p
          style={{
            margin: 0,
            marginTop: "var(--ra-space-2, 0.5rem)",
            fontSize: "clamp(0.85rem, 2.4vw, var(--ra-text-lg, 1.2rem))",
            color: "var(--ra-color-muted, #a0a090)",
            lineHeight: 1.35,
            fontFamily: "var(--ra-font-mono, monospace)",
          }}
        >
          AI-Powered Face &amp; Temperature Access
        </p>

        {/* 分隔线 */}
        <div
          style={{
            width: "min(60%, 12rem)",
            height: "2px",
            background: "var(--ra-color-accent, #f0a030)",
            marginTop: "var(--ra-space-4, 1rem)",
            opacity: 0.7,
          }}
        />
      </div>

      {/* ── 下区：STM32 芯片辐射拓扑图（约 62%）── */}
      <div
        style={{
          position: "absolute",
          top: "38%",
          left: 0,
          right: 0,
          bottom: 0,
          background: "var(--ra-color-surface, #1e1e1a)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 1,
        }}
      >
        <svg
          viewBox="0 0 600 580"
          preserveAspectRatio="xMidYMid meet"
          aria-hidden="true"
          style={{
            width: "82%",
            height: "82%",
            color: "var(--ra-color-border, #45423a)",
          }}
        >
          {/* 背景网格 */}
          <defs>
            <pattern id="cover-chip-grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="currentColor" strokeWidth="0.4" opacity="0.35" />
            </pattern>
          </defs>
          <rect width="600" height="580" fill="url(#cover-chip-grid)" />

          {/* MCU 芯片主体 */}
          <rect x="210" y="205" rx="8" ry="8" width="180" height="170"
            fill="var(--ra-color-bg, #121212)"
            stroke="var(--ra-color-accent, #f0a030)" strokeWidth="2.4"
            opacity="0.92"
          />
          <text x="300" y="275" textAnchor="middle"
            fill="var(--ra-color-fg, #f0f0e8)"
            fontSize="16" fontFamily="monospace" fontWeight="600"
          >
            STM32
          </text>
          <text x="300" y="300" textAnchor="middle"
            fill="var(--ra-color-muted, #a0a090)"
            fontSize="11" fontFamily="monospace"
          >
            F103 · Cortex-M3
          </text>
          <text x="300" y="322" textAnchor="middle"
            fill="var(--ra-color-accent, #f0a030)"
            fontSize="10" fontFamily="monospace"
            opacity="0.85"
          >
            72 MHz
          </text>

          {/* 引脚引线 + 传感器节点 */}
          {[
            { x1: 300, y1: 205, x2: 300, y2: 62,  lx: "MLX90614", ly: "红外测温",   accent: true },
            { x1: 390, y1: 240, x2: 510, y2: 120, lx: "HC-SR04",  ly: "超声波",     accent: false },
            { x1: 390, y1: 300, x2: 518, y2: 290, lx: "SG90",     ly: "舵机",       accent: false },
            { x1: 390, y1: 340, x2: 510, y2: 430, lx: "WS2812",   ly: "RGB LED",   accent: false },
            { x1: 300, y1: 375, x2: 300, y2: 510, lx: "OLED",     ly: "SSD1306",   accent: true },
            { x1: 210, y1: 340, x2: 90,  y2: 430, lx: "防撬开关",  ly: "NC 微动",    accent: false },
            { x1: 210, y1: 260, x2: 82,  y2: 170, lx: "CH340G",   ly: "UART→PC",  accent: true },
          ].map(({ x1, y1, x2, y2, lx, ly, accent }) => (
            <g key={lx}>
              {/* 连线 */}
              <line x1={x1} y1={y1} x2={x2} y2={y2}
                stroke={accent ? "var(--ra-color-accent, #f0a030)" : "var(--ra-color-border, #45423a)"}
                strokeWidth={accent ? "1.4" : "0.9"}
                strokeDasharray={accent ? undefined : "5,3"}
                opacity={0.7}
              />
              {/* 端点圆 */}
              <circle cx={x2} cy={y2} r="5"
                fill={accent ? "var(--ra-color-accent, #f0a030)" : "var(--ra-color-muted, #a0a090)"}
                opacity="0.8"
              />
              {/* 标签 */}
              <text x={x2 + 14} y={y2 - 8} textAnchor="start"
                fill="var(--ra-color-fg, #f0f0e8)"
                fontSize="9.5" fontFamily="monospace" fontWeight="600"
              >
                {lx}
              </text>
              <text x={x2 + 14} y={y2 + 8} textAnchor="start"
                fill="var(--ra-color-muted, #a0a090)"
                fontSize="8.2" fontFamily="monospace"
              >
                {ly}
              </text>
            </g>
          ))}

          {/* 数据流箭头（PC ←→ STM32） */}
          <line x1="210" y1="290" x2="130" y2="290"
            stroke="var(--ra-color-accent, #f0a030)" strokeWidth="1.6" opacity="0.8"
          />
          <polygon points="135,285 125,290 135,295"
            fill="var(--ra-color-accent, #f0a030)" opacity="0.8"
          />
          <text x="170" y="310" textAnchor="middle"
            fill="var(--ra-color-accent, #f0a030)" fontSize="8" fontFamily="monospace" opacity="0.7"
          >
            UART 115200
          </text>
        </svg>
      </div>

      {/* ── 底部信息条 ── */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          zIndex: 3,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "var(--ra-space-2, 0.5rem) min(6%, 2rem)",
          borderTop: "1px solid var(--ra-color-border, currentColor)",
          background: "var(--ra-color-bg, #121212)",
          opacity: 0.92,
        }}
      >
        <span style={{
          fontSize: "var(--ra-text-xs, 0.7rem)",
          color: "var(--ra-color-muted, inherit)",
          fontFamily: "var(--ra-font-mono, monospace)",
        }}>
          滇池学院 · 人工智能3班1组
        </span>
        <span style={{
          fontSize: "var(--ra-text-xs, 0.7rem)",
          color: "var(--ra-color-muted, inherit)",
          fontFamily: "var(--ra-font-mono, monospace)",
        }}>
          黄芳若宇　孙仲才　余俊毅　林秋萌
        </span>
        <span style={{
          fontSize: "var(--ra-text-xs, 0.7rem)",
          color: "var(--ra-color-muted, inherit)",
          fontFamily: "var(--ra-font-mono, monospace)",
        }}>
          2026-07-10 · v1.0
        </span>
      </div>
    </section>
  );
}
