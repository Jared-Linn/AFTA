import { Section, Subsection, HighlightedCode } from "reacticle";

export function SectionFAQ() {
  return (
    <Section index="11" title="常见问题与调试">
      <Subsection title="BH1750_Addr 编译错误">
        <p>头文件被重复追加，新旧两份内容并存。保留一份正确的 <HighlightedCode code="#define BH1750_Addr 0x46" language="c" />。</p>
      </Subsection>
      <Subsection title="OLED 中文不显示">
        <p>Keil ARMCC 需要 ANSI (GBK) 编码。UTF-8 的汉字是 3 字节，但 oledfont.h 的 Index[2] 是 2 字节 GBK 索引，无法匹配。</p>
      </Subsection>
      <Subsection title="WS2812 不亮">
        <p>延时函数使用了 <HighlightedCode code="volatile" language="c" />，移除 volatile 并使用 <HighlightedCode code="do{}while(--i)" language="c" /> 即可。</p>
      </Subsection>
      <Subsection title="BH1750 和 MLX90614 共用 I2C 总线">
        <p>两者地址不同（0x46 vs 0x00），每次 BH1750 操作后调用 <HighlightedCode code="BH_I2C_Restore()" language="c" /> 恢复开漏模式。</p>
      </Subsection>
    </Section>
  );
}
