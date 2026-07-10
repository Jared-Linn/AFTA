# AI能力升级设计文档（AFTA v2.0）

> Project：AFTA (AI Face Temperature Access)
>
> Version：2.0 Design Proposal
>
> Author：AI Upgrade Plan

---

# 1. 升级目标

当前系统已经具备：

* 人脸检测
* 人脸识别
* 体温检测
* 门禁控制
* 权限管理

整体流程如下：

```text
人员靠近
      │
      ▼
人脸检测
      │
      ▼
人脸识别
      │
      ▼
体温检测
      │
      ▼
门禁控制
```

虽然已经可以正常工作，但 AI 部分仍属于**传统方案**，主要存在：

* 人脸识别算法较旧
* 无活体检测
* 无质量评估
* 无身份置信度管理
* 无行为分析
* 无模型管理

因此，本次升级目标是：

> 将 AI 模块升级为完整的智能视觉分析系统。

---

# 2. 当前AI架构分析

目前：

```text
Camera

↓

FaceDetector

↓

FaceRecognition

↓

Access Decision
```

真正涉及 AI 的只有：

```
Face Detection

Face Recognition
```

其余模块全部属于业务逻辑。

因此 AI 能力比较薄。

---

# 3. 新AI总体架构

建议升级为：

```text
                Camera
                   │
                   ▼
         Frame Preprocessing
                   │
     ┌─────────────┴─────────────┐
     ▼                           ▼
 Face Detection            Motion Detection
     │
     ▼
 Face Tracking
     │
     ▼
 Face Quality Assessment
     │
     ▼
 Liveness Detection
     │
     ▼
 Face Alignment
     │
     ▼
 Face Embedding
     │
     ▼
 Face Search
     │
     ▼
 Identity Decision
     │
     ▼
 Access Decision
```

整个流程已经接近企业级门禁系统。

---

# 4. 第一阶段：升级人脸检测

## 当前方案

目前：

```
yuNet

↓

YOLOX

↓

Haar Cascade
```

虽然兼容性很好。

但是：

Haar 已经过时。

---

## 推荐方案

建议：

```
YOLOv11 Face

或者

SCRFD

或者

RetinaFace
```

推荐：

SCRFD

原因：

* 检测速度快
* 精度高
* ONNX支持
* InsightFace官方支持
* CPU速度优秀

流程：

```text
Image

↓

SCRFD

↓

Bounding Box

+

5 Landmark
```

直接输出：

```
左眼

右眼

鼻子

左嘴角

右嘴角
```

方便后续对齐。

---

# 5. 第二阶段：增加Face Alignment

目前项目：

直接截ROI。

例如：

```python
face = img[y:y+h,x:x+w]
```

这是传统方案。

建议：

增加：

```
Face Alignment
```

流程：

```
Bounding Box

↓

5 Landmark

↓

Similarity Transform

↓

112×112
```

统一：

* 人脸角度

* 旋转

* 尺寸

提升识别率。

---

# 6. 第三阶段：升级人脸识别

目前：

```
face_recognition

↓

LBPH

↓

Template Matching
```

其中：

LBPH

Template

已经属于十年前方案。

建议：

全部替换。

---

推荐：

InsightFace

内部：

```
SCRFD

+

ArcFace
```

输出：

```
512维Embedding
```

例如：

```
[-0.31,

0.52,

...

0.19]
```

之后：

计算：

```
Cosine Similarity
```

而不是：

Template Matching。

整个流程：

```text
Aligned Face

↓

ArcFace

↓

512D Feature

↓

Feature Database

↓

Cosine Similarity

↓

Identity
```

优点：

* 光照鲁棒

* 遮挡鲁棒

* 姿态鲁棒

* 可扩展万人库

---

# 7. 第四阶段：增加Face Quality Assessment

目前：

只要检测到：

直接识别。

容易：

```
模糊

背光

侧脸

低分辨率
```

导致误识别。

建议增加：

质量检测。

例如：

```
Blur

Brightness

Yaw

Pitch

Roll

Occlusion
```

只有：

```text
Quality > Threshold
```

才进入识别。

否则：

提示：

```
请正视摄像头
```

或者：

```
请靠近一点
```

---

# 8. 第五阶段：增加活体检测（重点）

这是目前最大的漏洞。

目前：

照片：

```
√

通过
```

视频：

```
√

通过
```

必须升级。

推荐：

## 第一层

眨眼检测

```
EAR

Eye Aspect Ratio
```

要求：

连续眨眼。

---

第二层：

嘴部动作

例如：

```
请张嘴
```

---

第三层：

ONNX 活体模型

例如：

SilentFace

MiniFASNet

FaceAntiSpoofing

输出：

```
Real

Fake
```

只有：

```
Real
```

才能继续。

整个流程：

```text
Face

↓

Liveness

↓

Real ?

↓

YES

↓

Recognition
```

---

# 9. 第六阶段：增加Face Tracking

目前：

每帧：

重新检测。

实际上：

应该：

```
Detection

↓

Tracking

↓

Recognition
```

推荐：

ByteTrack

或者：

DeepSORT

作用：

减少：

```
重复识别

重复计算

FPS下降
```

例如：

```text
Frame1

↓

ID=3

↓

Frame2

↓

ID=3

↓

Frame3

↓

ID=3
```

无需重新识别。

---

# 10. 第七阶段：增加Mask Detection

目前：

HSV颜色。

建议：

改：

```
YOLOv11

Mask Class
```

或者：

MobileNet

ONNX。

输出：

```
Mask

NoMask
```

准确率提升很多。

---

# 11. 第八阶段：增加行为分析

可以增加：

## 多人尾随

目前：

```
人数>1
```

其实比较简单。

可以：

Tracking。

例如：

```
ID1

ID2

ID3
```

分析：

轨迹。

是否：

连续进入。

---

还可以：

异常：

```
停留过久

来回徘徊

多人聚集
```

全部可以实现。

---

# 12. 第九阶段：增加异常检测

例如：

检测：

```
陌生人

高温

活体失败

尾随

非法时间

摄像头遮挡

频繁刷脸

多次失败
```

统一：

```
Risk Score
```

例如：

```text
Face Unknown

+

High Temp

+

Night Access

↓

Risk=87

↓

Alarm
```

以后：

还可以：

接入：

短信。

微信。

邮件。

---

# 13. 第十阶段：模型管理

建议：

新增：

```
ModelManager
```

负责：

```
加载

卸载

热更新

版本管理

GPU选择
```

例如：

```text
model/

face/

mask/

liveness/

tracking/
```

统一：

接口。

例如：

```python
model.predict()

model.load()

model.release()
```

以后：

替换：

YOLO

几乎不用改业务代码。

---

# 14. 推荐目录结构

```text
ai/

├── detector/
│      scrfd.py
│      yolov11.py
│
├── recognizer/
│      arcface.py
│
├── alignment/
│      face_align.py
│
├── liveness/
│      silentface.py
│
├── tracker/
│      bytetrack.py
│
├── quality/
│      quality.py
│
├── mask/
│      mask.py
│
├── manager.py
│
└── utils/
```

整个 AI 完全模块化。

---

# 15. 最终AI流程（AFTA v2.0）

```text
Camera
   │
   ▼
Frame Preprocessing
   │
   ▼
SCRFD Face Detection
   │
   ▼
Face Tracking
   │
   ▼
Face Quality Assessment
   │
   ▼
Face Alignment
   │
   ▼
Liveness Detection
   │
   ▼
ArcFace Embedding
   │
   ▼
Face Database Search
   │
   ▼
Identity Verification
   │
   ▼
Temperature Verification
   │
   ▼
Risk Analysis
   │
   ▼
Access Decision
   │
   ▼
Open Door / Alarm / Log
```

---

# 16. 升级路线图

| 阶段      | 升级内容                                     | 难度    | 预期收益                    |
| ------- | ---------------------------------------- | ----- | ----------------------- |
| Phase 1 | SCRFD + ArcFace（InsightFace）替换现有检测/识别    | ★★☆☆☆ | 显著提升识别精度与速度，现代化 AI 基础   |
| Phase 2 | Face Alignment + Face Quality Assessment | ★★☆☆☆ | 降低姿态、模糊、背光等导致的误识别       |
| Phase 3 | Liveness Detection（眨眼 + ONNX 活体模型）       | ★★★★☆ | 大幅提升安全性，防止照片/视频欺骗       |
| Phase 4 | ByteTrack / DeepSORT 人脸跟踪                | ★★★☆☆ | 提升实时性，减少重复识别和计算开销       |
| Phase 5 | YOLOv11 口罩检测与行为分析                        | ★★★☆☆ | 丰富业务能力，支持尾随、聚集、异常停留等场景  |
| Phase 6 | Risk Engine + ModelManager + 模型热更新       | ★★★★☆ | 构建可扩展 AI 平台，便于长期维护和新增模型 |

---

## 最终目标

AFTA v2.0 的 AI 部分不再只是“人脸识别 + 测温”的组合，而是升级为一个**多模型协同、可扩展、具备安全防护能力的智能视觉门禁平台**。系统采用检测、跟踪、质量评估、活体检测、特征提取、风险分析等模块化流水线设计，能够适应企业门禁、实验室出入控制、园区管理等更复杂的实际应用场景，同时为后续接入更多视觉 AI 能力（如行为识别、异常检测、多摄像头协同）提供统一的技术基础。
