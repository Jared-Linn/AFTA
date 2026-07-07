// Cover.tsx —— 文章封面（独立于 Article，位于 TOC + 正文之上）
//
// tufte 主题 · Template C（上下分屏）
// 上半：标题区域（深色数据墨水感）
// 下半：SVG 展示 8 字节 UART 定长帧结构 [0x55 | CMD | DATA[5] | 0xBB]

export function Cover() {
  return (
    <section
      className="ra-cover"
      aria-label="文章封面"
      data-ra-cover=""
      style={{
        position: "relative",
        width: "100%",
        maxWidth: "min(100%, 48rem, calc((100vh - 8rem) * 3 / 4))",
        margin: "0 auto var(--ra-space-7, 3rem) auto",
        aspectRatio: "3 / 4",
        overflow: "hidden",
        background: "transparent",
        color: "var(--ra-color-fg, inherit)",
        borderRadius: "var(--ra-radius-md, 0)",
        border: "1px solid var(--ra-color-border, currentColor)",
        isolation: "isolate",
      }}
    >
      {/* ── 背景网格（tufte 数据墨水感） ── */}
      <svg
        viewBox="0 0 1200 1600"
        preserveAspectRatio="xMidYMid slice"
        aria-hidden="true"
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          color: "var(--ra-color-border, currentColor)",
          opacity: 0.4,
          zIndex: 0,
        }}
      >
        <defs>
          <pattern id="ra-cover-grid" width="60" height="60" patternUnits="userSpaceOnUse">
            <path
              d="M 60 0 L 0 0 0 60"
              fill="none"
              stroke="currentColor"
              strokeWidth="0.4"
            />
          </pattern>
          <pattern id="ra-cover-dot" width="12" height="12" patternUnits="userSpaceOnUse">
            <circle cx="6" cy="6" r="0.8" fill="currentColor" opacity="0.25" />
          </pattern>
        </defs>
        <rect width="1200" height="1600" fill="url(#ra-cover-grid)" />
        <rect width="1200" height="1600" fill="url(#ra-cover-dot)" />
      </svg>

      {/* ── 上分区：标题文字（~38% 高度） ── */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: "38%",
          zIndex: 1,
          display: "flex",
          flexDirection: "column",
          justifyContent: "flex-end",
          padding:
            "0 var(--ra-space-8, 4rem) var(--ra-space-5, 2rem) var(--ra-space-8, 4rem)",
        }}
      >
        {/* kicker */}
        <span
          style={{
            fontSize: "var(--ra-text-xs, 0.75rem)",
            letterSpacing: "0.2em",
            textTransform: "uppercase",
            color: "var(--ra-color-accent, inherit)",
            marginBottom: "var(--ra-space-2, 0.5rem)",
            opacity: 0.9,
          }}
        >
          STM32 · USART · 嵌入式
        </span>

        {/* 主标题 */}
        <h1
          style={{
            margin: 0,
            padding: 0,
            fontSize: "clamp(1.4rem, 4.2vw, var(--ra-text-4xl, 2.8rem))",
            lineHeight: 1.1,
            fontWeight: "var(--ra-font-weight-bold, 700)",
            color: "var(--ra-color-fg, inherit)",
            maxWidth: "85%",
          }}
        >
          基于 STM32F103VC 的
          <br />
          多传感器与执行器控制
        </h1>

        {/* 副标题 */}
        <p
          style={{
            margin: "var(--ra-space-2, 0.5rem) 0 0 0",
            fontSize: "var(--ra-text-base, 1rem)",
            color: "var(--ra-color-muted, inherit)",
            maxWidth: "80%",
            lineHeight: 1.4,
            opacity: 0.85,
          }}
        >
          PC 串口通信交互 · 帧协议 · 驱动实现 · 全链路详解
        </p>
      </div>

      {/* ── 分隔线 ── */}
      <div
        style={{
          position: "absolute",
          top: "38%",
          left: "var(--ra-space-8, 4rem)",
          right: "var(--ra-space-8, 4rem)",
          height: "1px",
          background: "var(--ra-color-border, currentColor)",
          zIndex: 1,
          opacity: 0.6,
        }}
      />

      {/* ── 下分区：帧结构 SVG 图解（~58% 高度） ── */}
      <div
        style={{
          position: "absolute",
          top: "38%",
          left: 0,
          right: 0,
          bottom: 0,
          zIndex: 1,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "var(--ra-space-5, 2rem) var(--ra-space-8, 4rem)",
        }}
      >
        <FrameStructureSVG />
      </div>
    </section>
  );
}

// ─── 8 字节帧结构 SVG（tufte 数据墨水深 —— 极细线 + 信息密） ───
function FrameStructureSVG() {
  const cellW = 78;
  const cellH = 50;
  const gap = 2;
  const totalW = cellW * 8 + gap * 9;
  const totalH = cellH + 100;

  const bytes = [
    { label: "0x55", sub: "帧头", accent: false },
    { label: "CMD", sub: "命令码", accent: true },
    { label: "D0", sub: "数据", accent: false },
    { label: "D1", sub: "数据", accent: false },
    { label: "D2", sub: "数据", accent: false },
    { label: "D3", sub: "数据", accent: false },
    { label: "D4", sub: "数据", accent: false },
    { label: "0xBB", sub: "帧尾", accent: true },
  ];

  return (
    <svg
      viewBox={`0 0 ${totalW + 40} ${totalH + 30}`}
      width="100%"
      style={{ maxHeight: "100%" }}
      aria-label="8 字节 UART 定长帧结构"
    >
      {/* 标题 */}
      <text
        x={(totalW + 40) / 2}
        y={22}
        textAnchor="middle"
        fill="var(--ra-color-muted, #666)"
        fontSize="11"
        fontFamily="var(--ra-font-mono, monospace)"
        letterSpacing="0.15em"
      >
        8-Byte Fixed-Length Frame Protocol
      </text>

      {/* 字节框 */}
      {bytes.map((b, i) => {
        const x = 20 + i * (cellW + gap);
        const y = 36;
        return (
          <g key={i}>
            {/* 框体 */}
            <rect
              x={x}
              y={y}
              width={cellW}
              height={cellH}
              fill="none"
              stroke={
                b.accent
                  ? "var(--ra-color-accent, currentColor)"
                  : "var(--ra-color-fg, currentColor)"
              }
              strokeWidth={b.accent ? 1.4 : 0.8}
              rx={1}
            />
            {/* 字节标签 */}
            <text
              x={x + cellW / 2}
              y={y + cellH / 2 + 4}
              textAnchor="middle"
              fill={
                b.accent
                  ? "var(--ra-color-accent, currentColor)"
                  : "var(--ra-color-fg, currentColor)"
              }
              fontSize={b.accent ? "15" : "13"}
              fontFamily="var(--ra-font-mono, monospace)"
              fontWeight={b.accent ? "700" : "400"}
            >
              {b.label}
            </text>
            {/* 下标说明 */}
            <text
              x={x + cellW / 2}
              y={y + cellH + 17}
              textAnchor="middle"
              fill="var(--ra-color-muted, #999)"
              fontSize="9"
              fontFamily="var(--ra-font-body, serif)"
            >
              {b.sub}
            </text>
          </g>
        );
      })}

      {/* Byte 索引标注 */}
      {bytes.map((_, i) => (
        <text
          key={`idx-${i}`}
          x={20 + i * (cellW + gap) + cellW / 2}
          y={36 + cellH + 34}
          textAnchor="middle"
          fill="var(--ra-color-border, #ccc)"
          fontSize="8"
          fontFamily="var(--ra-font-mono, monospace)"
        >
          [{i}]
        </text>
      ))}

      {/* 底部数据密度标注 */}
      <line
        x1={20}
        y1={36 + cellH + 50}
        x2={20 + 8 * (cellW + gap) - gap}
        y2={36 + cellH + 50}
        stroke="var(--ra-color-border, #ccc)"
        strokeWidth="0.5"
      />
      <text
        x={20 + 4 * (cellW + gap) - gap / 2}
        y={36 + cellH + 66}
        textAnchor="middle"
        fill="var(--ra-color-muted, #999)"
        fontSize="8"
        fontFamily="var(--ra-font-mono, monospace)"
      >
        8 bytes @ 115200 baud ≈ 0.7 ms
      </text>
    </svg>
  );
}
