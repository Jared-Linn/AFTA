import { Raw } from "reacticle";

/**
 * MermaidRaw — shared component for rendering Mermaid diagrams via CDN.
 *
 * Uses mermaid.render() (async, in-memory layout) instead of mermaid.run()
 * (sync, DOM-layout-dependent) to avoid race conditions with browser layout.
 *
 * Features:
 *   - Lazy CDN load (mermaid@10, single shared script)
 *   - Click-to-zoom: opens diagram in fullscreen overlay
 *   - ESC / backdrop click to close
 *   - All styles use --ra-* design tokens
 */

/** Unique counter for stable mermaid render IDs (avoids Math.random collisions). */
let _renderSeq = 0;

export function MermaidRaw({ title, chart }: { title: string; chart: string }) {
  return (
    <Raw title={title}>
      <div
        className="mermaid-wrapper"
        style={{
          position: "relative",
          cursor: "zoom-in",
        }}
        title="点击放大"
        ref={(el) => {
          if (!el || el.dataset.rendered === "1") return;
          el.dataset.rendered = "1";

          const rid = "mermaid-" + (++_renderSeq).toString(36);
          const container = document.createElement("div");
          container.id = rid;
          el.appendChild(container);

          const win = window as any;

          // ── Render helper: use async mermaid.render() ──
          const doRender = () => {
            win.mermaid
              .render(rid + "-svg", chart)
              .then((result: { svg: string }) => {
                container.innerHTML = result.svg;
              })
              .catch((err: any) => {
                container.innerHTML =
                  '<pre style="color:red;font-size:11px">' +
                  "Mermaid render error:\n" +
                  (err?.message || String(err)) +
                  "\n\nChart:\n" +
                  chart +
                  "</pre>";
              });
          };

          // ── CDN ready: render immediately ──
          if (win._mermaidReady) {
            doRender();
            return;
          }

          // ── CDN not started: load mermaid from CDN ──
          if (!win._mermaidLoading) {
            win._mermaidLoading = true;
            win._mermaidPending = [];
            const script = document.createElement("script");
            script.src =
              "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js";
            script.onload = () => {
              win.mermaid.initialize({
                startOnLoad: false,
                theme: "base",
                securityLevel: "loose",
                fontFamily: "var(--ra-font-mono, monospace)",
                themeVariables: {
                  primaryColor: "#2a2a2a",
                  primaryTextColor: "#e0e0d8",
                  primaryBorderColor: "#f0a030",
                  lineColor: "#909090",
                  secondaryColor: "#1e1e1e",
                  tertiaryColor: "#252525",
                  background: "#121212",
                  mainBkg: "#252525",
                  nodeBorder: "#909090",
                  clusterBkg: "#1a1a1a",
                  clusterBorder: "#45423a",
                  titleColor: "#e0e0d8",
                  edgeLabelBackground: "#1e1e1a",
                  nodeTextColor: "#e0e0d8",
                },
              });
              win._mermaidReady = true;

              // Render all pending diagrams
              const pending: Array<() => void> = win._mermaidPending;
              win._mermaidPending = null;
              pending.forEach((fn: () => void) => fn());
            };
            document.head.appendChild(script);
          }

          // ── CDN loading: queue this render for later ──
          win._mermaidPending.push(doRender);

          // ── Click-to-zoom handler ──
          el.addEventListener("click", (e) => {
            const svg = el.querySelector("svg");
            if (!svg) return;

            // Build overlay
            const overlay = document.createElement("div");
            overlay.className = "mermaid-overlay";
            overlay.setAttribute("role", "dialog");
            overlay.setAttribute("aria-label", "图表放大");
            overlay.style.cssText = [
              "position: fixed",
              "top: 0; left: 0; right: 0; bottom: 0",
              "z-index: 9999",
              "background: rgba(0,0,0,0.82)",
              "display: flex",
              "align-items: center",
              "justify-content: center",
              "padding: 2rem",
              "cursor: zoom-out",
            ].join(";");

            // Clone SVG at larger size
            const clone = svg.cloneNode(true) as SVGElement;
            clone.style.maxWidth = "95vw";
            clone.style.maxHeight = "90vh";
            clone.style.width = "auto";
            clone.style.height = "auto";

            // Close button
            const closeBtn = document.createElement("button");
            closeBtn.textContent = "✕";
            closeBtn.setAttribute("aria-label", "关闭");
            closeBtn.style.cssText = [
              "position: absolute",
              "top: 1rem; right: 1.5rem",
              "background: var(--ra-color-surface, #1e1e1a)",
              "color: var(--ra-color-fg, #f0f0e8)",
              "border: 1px solid var(--ra-color-border, #45423a)",
              "border-radius: var(--ra-radius-sm, 4px)",
              "font-size: 1.5rem",
              "width: 2.5rem; height: 2.5rem",
              "cursor: pointer",
              "display: flex",
              "align-items: center",
              "justify-content: center",
              "line-height: 1",
            ].join(";");
            closeBtn.addEventListener(
              "mouseenter",
              () => {
                closeBtn.style.background =
                  "var(--ra-color-accent, #f0a030)";
                closeBtn.style.color = "var(--ra-color-bg, #121212)";
              }
            );
            closeBtn.addEventListener(
              "mouseleave",
              () => {
                closeBtn.style.background =
                  "var(--ra-color-surface, #1e1e1a)";
                closeBtn.style.color = "var(--ra-color-fg, #f0f0e8)";
              }
            );

            const close = () => {
              overlay.removeEventListener("click", onBackdrop);
              document.removeEventListener("keydown", onKey);
              overlay.remove();
            };
            const onKey = (ev: KeyboardEvent) => {
              if (ev.key === "Escape") close();
            };
            const onBackdrop = (ev: MouseEvent) => {
              if (ev.target === overlay) close();
            };

            closeBtn.addEventListener("click", close);
            overlay.addEventListener("click", onBackdrop);
            document.addEventListener("keydown", onKey);

            overlay.appendChild(closeBtn);
            overlay.appendChild(clone);
            document.body.appendChild(overlay);

            e.stopPropagation();
          });
        }}
      />
    </Raw>
  );
}
