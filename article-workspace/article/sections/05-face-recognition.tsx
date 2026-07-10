import { Section, Subsection, Table, Raw, CodeBlock, Aside } from "reacticle";
import { MermaidRaw } from "../raw-blocks/MermaidRaw";

export function SectionFaceRecognition() {
  return (
    <Section index="05" title="人脸检测与识别">
      <Aside tone="principle" label="⭐ 核心亮点">
        四级检测后端自动降级 × 两级识别策略递进 — 组合出 4×2 种运行路径，
        保证从完整深度学习环境到零外部依赖的纯 OpenCV 环境均可运行。
      </Aside>

      <p>
        <strong>概念区分</strong>：<em>检测</em>（Detection）回答"人脸在哪"——定位图像中的
        人脸区域；<em>识别</em>（Recognition）回答"这是谁"——将人脸 ROI 匹配到具体身份。
        两者各有多层后备，上层业务代码对底层切换完全无感知。
      </p>

      {/* ── 5.1 四级检测降级 ── */}
      <Subsection index="5.1" title="检测后端：四级自动降级">
        <p>
          <code>FaceDetector.__init__</code> 按优先级自动选择检测引擎。每一级失败后自动
          尝试下一级，最终保证零外部依赖的 Haar + 运动检测模式始终可用。
        </p>

        <MermaidRaw
          title="四级检测后端降级"
          chart={`flowchart TD
    START["FaceDetector.__init__()"] --> YUNET["① yuNet ONNX\\nOpenCV FaceDetectorYN"]
    YUNET -->|"✅ 加载成功"| USE_YUNET["使用 yuNet\\n320×320 → N×15 矩阵"]
    YUNET -->|"❌ 失败"| YOLOX["② YOLOX PyTorch\\nyolox_s.pth"]
    YOLOX -->|"✅ 加载成功"| USE_YOLOX["使用 YOLOX\\nletterbox 640×640"]
    YOLOX -->|"❌ 失败"| ONNX["③ YOLOX ONNX\\nonnxruntime 推理"]
    ONNX -->|"✅ 加载成功"| USE_ONNX["使用 ONNX Runtime"]
    ONNX -->|"❌ 失败"| DEMO["④ Demo 模式\\nHaar Cascade + 运动检测"]
    DEMO --> USE_DEMO["零外部依赖\\n所有环境可用"]`}
        />
      </Subsection>

      {/* ── 5.2 两级识别递进 ── */}
      <Subsection index="5.2" title="识别策略：两级递进匹配">
        <p>
          检测到人脸 ROI 后，<code>_match_face()</code> 按精度从高到低尝试两种匹配方案。
          第一级（dlib 128-d embedding）未命中时自动降级到第二级 LBPH，
          两级均不可用时返回 Unknown。
        </p>

        <MermaidRaw
          title="两级识别递进"
          chart={`flowchart TD
    ROI["检测到人脸 ROI"] --> TIER1{"① dlib embedding?"}
    TIER1 -->|"✅ 可用"| EMB["128-d 特征向量"]
    EMB --> EUC{"欧氏距离 < 0.6?"}
    EUC -->|是| MATCH1["✅ 返回姓名"]
    EUC -->|否| FALLBACK
    TIER1 -->|"❌ 不可用"| FALLBACK["② 区域 LBPH\\n8×8 网格"]
    FALLBACK --> LBPH["每 cell LBP 直方图\\n→ 3776 维特征向量"]
    LBPH --> CHI2{"卡方→置信度 > 0.55?"}
    CHI2 -->|是| MATCH2["✅ 返回姓名"]
    CHI2 -->|否| UNKNOWN["❌ Unknown"]`}
        />

        <Table
          caption="两级识别策略对比"
          columns={[
            { key: "tier", label: "级别", align: "left" as const },
            { key: "method", label: "方法", align: "left" as const },
            { key: "dim", label: "特征维度", align: "left" as const },
            { key: "thresh", label: "阈值", align: "left" as const },
            { key: "dep", label: "依赖", align: "left" as const },
          ]}
          rows={[
            { tier: "第一级", method: "dlib 128-d embedding", dim: "128 维", thresh: "欧氏距离 < 0.6", dep: "face_recognition + dlib" },
            { tier: "第二级", method: "区域 LBPH", dim: "3776 维 (8×8×59)", thresh: "置信度 > 0.55", dep: "OpenCV + numpy" },
          ]}
        />
      </Subsection>

      {/* ── 5.3 核心代码 ── */}
      <Subsection index="5.3" title="关键代码">
        <p><strong>两级匹配入口</strong>：上层调用方只需传入人脸 ROI，自动走完两级路径。</p>

        <CodeBlock language="python" title="两级匹配入口" code={`def _match_face(self, face_img):
    """匹配检测到的人脸 → 返回姓名或 'Unknown'"""
    # 第一级：dlib 128-d embedding（最高精度）
    if self._use_face_recognition and self._ref_encodings:
        name = self._match_face_encoding(face_img)
        if name != 'Unknown':
            return name
        if self._ref_faces:
            return self._match_face_fallback(face_img)
        return 'Unknown'
    # 第二级：区域 LBPH
    elif self._ref_faces:
        return self._match_face_fallback(face_img)
    return 'Unknown'`} />

        <p><strong>dlib 128-d 嵌入匹配</strong>：关键优化——通过 <code>known_face_locations=[(0, w, h, 0)]</code>
        告诉 dlib 人脸已填满整张图像，避免在已裁剪的 ROI 上重新运行 HOG 检测。</p>

        <CodeBlock language="python" title="dlib 128-d 嵌入匹配" code={`def _match_face_encoding(self, face_bgr):
    import face_recognition
    rgb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    # 关键优化：告诉 dlib 人脸填满整张图
    encodings = face_recognition.face_encodings(
        rgb, known_face_locations=[(0, w, h, 0)])
    if not encodings:
        return 'Unknown'
    face_encoding = encodings[0]
    best_name, best_dist = 'Unknown', 0.6
    for name, ref_enc in self._ref_encodings.items():
        dist = np.linalg.norm(face_encoding - ref_enc)
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name`} />

        <p><strong>区域 LBPH 特征提取</strong>：将 100×100 人脸分割为 8×8 网格，每 cell
        计算 59-bin 均匀 LBP 直方图，拼接为 3776 维特征向量。LBP(8,1) 采用 ≤2 次位跳变的
        均匀模式（58 种）+ 1 个非均匀 bin。</p>

        <CodeBlock language="python" title="均匀 LBP 直方图" code={`@staticmethod
def _uniform_lbp_hist(cell):
    offsets = [(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1)]
    padded = np.pad(cell, 1, mode='edge')
    center = padded[1:-1, 1:-1]
    lbp = np.zeros_like(center, dtype=np.uint8)
    for k, (dy, dx) in enumerate(offsets):
        neighbour = padded[1+dy:1+dy+h, 1+dx:1+dx+w]
        lbp |= ((neighbour >= center).astype(np.uint8) << k)
    mapped = UNIFORM_TABLE[lbp]  // 256→59 bins 查找表
    hist = cv2.calcHist([mapped], [0], None, [59], [0, 59])
    cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
    return hist.flatten()`} />
      </Subsection>

      {/* ── 工程技巧 ── */}
      <Subsection index="5.4" title="工程技巧">
        <Table
          caption="关键工程问题与解决方案"
          columns={[
            { key: "prob", label: "问题", align: "left" as const },
            { key: "sol", label: "解决方案", align: "left" as const },
          ]}
          rows={[
            { prob: "OpenCV 不支持中文渲染", sol: "PIL + msyh.ttc 字体 → 转回 OpenCV" },
            { prob: "中文路径 ONNX/图片加载失败", sol: "模型复到 D:/_yunet_afta.onnx 纯 ASCII 路径；imdecode 替代 imread" },
            { prob: "人脸匹配性能", sol: "每 5 帧执行一次 + ROI 裁剪到 100×100" },
            { prob: "参考人脸加载兜底", sol: "dlib 编码失败 → 自动保留灰度图做 LBPH 后备" },
          ]}
        />
      </Subsection>
    </Section>
  );
}
