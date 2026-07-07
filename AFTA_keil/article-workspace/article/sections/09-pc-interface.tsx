import { Section, Subsection, CodeBlock } from "reacticle";

export function SectionPCInterface() {
  return (
    <Section index="09" title="PC 端交互工具">
      <p>test.py 基于 my_uart 串口库实现交互式控制台。</p>
      <Subsection title="运行示例">
        <CodeBlock code={`> t
TX: 55 00 00 00 00 00 00 BB   << T:25.3C
> l
TX: 55 01 00 00 00 00 00 BB   << L:1234Lx
> r 255 0 0
TX: 55 02 FF 00 00 00 00 BB   << RGB:OK (FF0000)
> s 45
TX: 55 03 2D 00 00 00 00 BB   << SERVO:45
> off
TX: 55 04 00 00 00 00 00 BB   << RGB:OFF
> auto
TX: 55 00 ...                  << T:25.3C
TX: 55 01 ...                  << L:1234Lx`} language="text"/>
      </Subsection>
    </Section>
  );
}
