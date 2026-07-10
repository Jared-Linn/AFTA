import cv2
import numpy as np
import os
from typing import Tuple, Optional


class MaskDetector:
    """口罩检测器 — 优先使用 ONNX 模型，回退到颜色启发式。

    策略：
      1. 尝试加载 face_mask_classifier.onnx（MobileNetV2 二分类）
      2. 若不可用，使用 HSV 颜色分割判断下半脸是否有口罩覆盖
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.input_size = (128, 128)
        self._init_model(model_path)

    def _init_model(self, model_path: Optional[str] = None):
        """尝试加载 ONNX 口罩分类模型。"""
        paths_to_try = []
        if model_path:
            paths_to_try.append(model_path)
        base = os.path.dirname(__file__)
        paths_to_try.extend([
            os.path.join(base, 'models', 'face_mask_classifier.onnx'),
            os.path.join(base, 'face_mask_classifier.onnx'),
        ])
        for p in paths_to_try:
            if os.path.exists(p):
                try:
                    import onnxruntime as ort
                    self.model = ort.InferenceSession(p)
                    print(f'[MaskDetector] ONNX model loaded: {p}')
                    return
                except Exception as e:
                    print(f'[MaskDetector] ONNX load failed: {e}')
        print('[MaskDetector] No ONNX model found, using color heuristic')

    def predict(self, face_bgr: np.ndarray) -> Tuple[bool, float]:
        """检测人脸 ROI 是否佩戴口罩。

        Args:
            face_bgr: BGR 人脸区域图像（任意尺寸）

        Returns:
            (has_mask, confidence): (是否戴口罩, 置信度 0~1)
        """
        if face_bgr is None or face_bgr.size == 0:
            return False, 0.0

        if self.model is not None:
            return self._predict_onnx(face_bgr)
        return self._predict_heuristic(face_bgr)

    def _predict_onnx(self, face_bgr: np.ndarray) -> Tuple[bool, float]:
        """使用 ONNX 模型推理。"""
        try:
            img = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
            img = cv2.resize(img, self.input_size)
            img = img.astype(np.float32) / 255.0
            img = np.transpose(img, (2, 0, 1))
            img = np.expand_dims(img, 0).astype(np.float32)

            input_name = self.model.get_inputs()[0].name
            output_name = self.model.get_outputs()[0].name
            out = self.model.run([output_name], {input_name: img})[0]

            if out.shape[-1] >= 2:
                mask_prob = float(out[0][1])
                no_mask_prob = float(out[0][0])
                return mask_prob > no_mask_prob, max(mask_prob, no_mask_prob)
            else:
                prob = float(out[0][0])
                return prob > 0.5, prob
        except Exception as e:
            print(f'[MaskDetector] ONNX inference error: {e}')
            return self._predict_heuristic(face_bgr)

    def _predict_heuristic(self, face_bgr: np.ndarray) -> Tuple[bool, float]:
        """颜色启发式口罩检测。

        原理：口罩通常覆盖鼻子和嘴巴区域（脸部下半部分），
        在这些区域检测蓝色/白色/绿色/黑色等口罩典型色，
        与肤色做对比判断。
        """
        h, w = face_bgr.shape[:2]
        if h < 20 or w < 20:
            return False, 0.0

        lower_region = face_bgr[int(h * 0.55):int(h * 0.95), int(w * 0.1):int(w * 0.9)]
        if lower_region.size == 0:
            return False, 0.0

        hsv = cv2.cvtColor(lower_region, cv2.COLOR_BGR2HSV)

        mask_ranges = [
            (np.array([100, 30, 30]), np.array([130, 255, 255]), 'blue'),
            (np.array([85, 20, 150]), np.array([110, 180, 255]), 'light_blue'),
            (np.array([0, 0, 180]), np.array([180, 30, 255]), 'white'),
            (np.array([40, 30, 30]), np.array([80, 150, 200]), 'green'),
            (np.array([0, 0, 0]), np.array([180, 60, 60]), 'black'),
            (np.array([0, 0, 60]), np.array([180, 20, 150]), 'gray'),
        ]

        total_pixels = lower_region.shape[0] * lower_region.shape[1]
        mask_pixels = 0
        best_mask_ratio = 0.0

        for lower, upper, _ in mask_ranges:
            mask = cv2.inRange(hsv, lower, upper)
            ratio = cv2.countNonZero(mask) / total_pixels
            if ratio > best_mask_ratio:
                best_mask_ratio = ratio
            mask_pixels += cv2.countNonZero(mask)

        mask_ratio = mask_pixels / total_pixels

        skin_lower = np.array([0, 20, 50])
        skin_upper = np.array([25, 150, 255])
        skin_mask = cv2.inRange(hsv, skin_lower, skin_upper)

        mask_ratio = min(mask_ratio, 1.0)
        skin_ratio = cv2.countNonZero(skin_mask) / max(total_pixels, 1)

        has_mask = mask_ratio > 0.12

        if has_mask:
            confidence = min(0.5 + mask_ratio * 0.5, 0.98)
        else:
            confidence = min(0.5 + skin_ratio * 0.4, 0.85)

        return has_mask, round(confidence, 3)

    def draw_mask_label(self, frame: np.ndarray, bbox: Tuple[int, int, int, int],
                        has_mask: bool, confidence: float) -> np.ndarray:
        x, y, w_b, h_b = bbox
        label = f"{'Mask' if has_mask else 'No Mask'} ({confidence:.2f})"
        color = (0, 255, 0) if has_mask else (0, 0, 255)
        from yolo_detector import FaceDetector as fd
        frame = fd.put_cn(frame, label, (x + 2, y + h_b + 2), size=14, color=color)
        return frame
