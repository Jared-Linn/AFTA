import { Section, Raw } from "reacticle";

export function SectionOpening() {
  return (
    <Section index="01" title="通信架构概览">
      <p>整个 PC 与 STM32 的通信链路划分为三个清晰的层次：物理层、帧协议层、应用层。这种分层设计让系统兼具模块化与可扩展性。</p>

      <Raw title="PC ↔ STM32 三层通信架构">
        <svg viewBox="0 0 720 220" width="100%" style={{maxWidth:640,margin:"1rem auto"}}>
          <rect x={10} y={10} width={200} height={200} rx={4} fill="none" stroke="var(--ra-color-border)" strokeWidth={1}/>
          <text x={110} y={40} textAnchor="middle" fill="var(--ra-color-accent)" fontSize={14} fontWeight={700}>PC 端</text>
          <text x={110} y={58} textAnchor="middle" fill="var(--ra-color-muted)" fontSize={10}>Python 3 · test.py</text>
          {[{label:"交互菜单",y:72},{label:"send_frame()",y:108},{label:"my_uart · serial",y:144}].map(p=><rect key={p.label} x={30} y={p.y} width={160} height={30} rx={3} fill="none" stroke="var(--ra-color-border)" strokeWidth={0.8}/>)}
          {[{label:"交互菜单",y:72},{label:"send_frame()",y:108},{label:"my_uart · serial",y:144}].map(p=><text key={p.label} x={110} y={p.y+19} textAnchor="middle" fill="var(--ra-color-fg)" fontSize={11}>{p.label}</text>)}

          <rect x={255} y={10} width={200} height={200} rx={4} fill="none" stroke="var(--ra-color-border)" strokeWidth={1}/>
          <text x={355} y={40} textAnchor="middle" fill="var(--ra-color-accent)" fontSize={14} fontWeight={700}>STM32F103VC</text>
          <text x={355} y={58} textAnchor="middle" fill="var(--ra-color-muted)" fontSize={10}>USART1 · IRQ · 主循环</text>
          {[{label:"switch-case 分发",y:72},{label:"ISR 帧缓冲区",y:108},{label:"USART1 外设",y:144}].map(p=><rect key={p.label} x={275} y={p.y} width={160} height={30} rx={3} fill="none" stroke="var(--ra-color-border)" strokeWidth={0.8}/>)}
          {[{label:"switch-case 分发",y:72},{label:"ISR 帧缓冲区",y:108},{label:"USART1 外设",y:144}].map(p=><text key={p.label} x={355} y={p.y+19} textAnchor="middle" fill="var(--ra-color-fg)" fontSize={11}>{p.label}</text>)}

          <rect x={475} y={10} width={235} height={200} rx={4} fill="none" stroke="var(--ra-color-border)" strokeWidth={1} strokeDasharray="4,3"/>
          <text x={592} y={40} textAnchor="middle" fill="var(--ra-color-muted)" fontSize={12}>外设模块</text>
          {["MLX90614 · 红外测温","BH1750 · 光照检测","WS2812 · RGB 彩灯","SG90 · 舵机","SSD1306 · OLED 显示"].map((l,i)=><text key={l} x={592} y={64+i*32} textAnchor="middle" fill="var(--ra-color-fg)" fontSize={10} opacity={0.8}>{l}</text>)}

          <defs><marker id="a" viewBox="0 0 10 10" refX={8} refY={5} markerWidth={6} markerHeight={6} orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ra-color-accent)"/></marker></defs>
          <line x1={210} y1={80} x2={245} y2={80} stroke="var(--ra-color-accent)" strokeWidth={1.5} markerEnd="url(#a)"/>
          <line x1={245} y1={140} x2={210} y2={140} stroke="var(--ra-color-accent)" strokeWidth={1.5} markerEnd="url(#a)"/>
          <text x={228} y={66} textAnchor="middle" fill="var(--ra-color-accent)" fontSize={11} fontWeight={600} fontFamily="var(--ra-font-mono,monospace)">TX</text>
          <text x={228} y={160} textAnchor="middle" fill="var(--ra-color-accent)" fontSize={11} fontWeight={600} fontFamily="var(--ra-font-mono,monospace)">RX</text>
          <text x={228} y={114} textAnchor="middle" fill="var(--ra-color-muted)" fontSize={9} fontFamily="var(--ra-font-mono,monospace)">USB UART 115200 8N1</text>
        </svg>
      </Raw>

      <Raw title="通信三层结构">
        <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
          <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
            <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>层次</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>PC 端实现</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>STM32 端实现</th></tr>
          </thead>
          <tbody>
            <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>物理层</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USB 转 TTL 串口线</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>USART1 (PA9 TX, PA10 RX)</td></tr>
            <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>帧协议层</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>send_frame() 构造 8 字节帧</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>ISR 逐字节接收，Frame_Ready 通知</td></tr>
            <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>应用层</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>交互菜单 → 发送 → 打印响应</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>switch-case 分发 → printf 回显</td></tr>
          </tbody>
        </table>
      </Raw>
    </Section>
  );
}
