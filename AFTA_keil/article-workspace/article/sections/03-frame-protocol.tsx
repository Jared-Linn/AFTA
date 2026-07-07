import { Section, Subsection, Raw } from "reacticle";

export function SectionFrameProtocol() {
  return (
    <Section index="03" title="帧协议层：8 字节定长帧">
      <p>帧协议层定义"字节的含义"。选择 8 字节定长帧而非不定长协议（AT/JSON），让 ISR 可以零开销地判断帧是否收完。</p>

      <Subsection title="协议设计">
        <Raw title="定长帧 vs 不定长协议">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>考量</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>定长帧 (8 字节)</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>不定长 (AT/JSON)</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>ISR 判断完成</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>填满 8 字节 = 收完</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>需检测帧尾或超时</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>实时性</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>8B @115200 ≈ 0.7ms</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>逐字节拼缓冲</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>内存占用</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>仅 8 字节缓冲区</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>较大环形缓冲</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>解析开销</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>直接读固定偏移</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>状态机或 JSON 解析</td></tr>
            </tbody>
          </table>
        </Raw>
      </Subsection>

      <Subsection title="帧结构">
        <Raw title="8 字节帧结构图解">
          <svg viewBox="0 0 560 90" width="100%" style={{maxWidth:540,margin:"0.5rem auto",display:"block"}}>
            {[["0x55","帧头",60,true],["CMD","命令码",70,false],["DATA[5]","数据负载",200,false],["0xBB","帧尾",70,true]].map((s,i)=>{
              const xs = [0,64,64+74,64+74+204]; return <g key={i}>
                <rect x={xs[i]} y={4} width={Number(s[2] as number)} height={44} rx={2} fill="none" stroke={s[3]?"var(--ra-color-accent)":"var(--ra-color-fg)"} strokeWidth={s[3]?1.5:0.8}/>
                <text x={xs[i]+Number(s[2] as number)/2} y={28} textAnchor="middle" fontSize={s[0]==="DATA[5]"?10:12} fontFamily="var(--ra-font-mono,monospace)" fontWeight={s[3]?"700":"400"}>{s[0]}</text>
                <text x={xs[i]+Number(s[2] as number)/2} y={62} textAnchor="middle" fontSize={8} fill="var(--ra-color-muted)">{s[1]}</text>
              </g>
            })}
          </svg>
        </Raw>
      </Subsection>

      <Subsection title="命令表">
        <Raw title="串口命令定义">
          <table className="ra-table__table" style={{width:"100%",borderCollapse:"collapse",margin:"0.5rem 0",fontSize:"0.9rem"}}>
            <thead style={{background:"var(--ra-color-bg-accent,#f0f0f0)"}}>
              <tr><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>CMD</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>功能</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>DATA[0..4]</th><th style={{padding:"6px 10px",textAlign:"left",borderBottom:"1px solid var(--ra-color-border,#ddd)"}}>STM32 响应</th></tr>
            </thead>
            <tbody>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>0x00</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>读温度</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>忽略</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>T:25.3C\\r\\n</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>0x01</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>读光照</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>忽略</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>L:1234Lx\\r\\n</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>0x02</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>设 RGB</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>R, G, B, 0, 0</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>RGB:OK (FF0000)\\r\\n</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>0x03</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>设舵机</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>angle, 0,0,0,0</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>SERVO:45\\r\\n</td></tr>
              <tr><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>0x04</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>关 RGB</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>忽略</td><td style={{padding:"6px 10px",borderBottom:"1px solid var(--ra-color-border,#eee)"}}>RGB:OFF\\r\\n</td></tr>
            </tbody>
          </table>
        </Raw>
      </Subsection>
    </Section>
  );
}

