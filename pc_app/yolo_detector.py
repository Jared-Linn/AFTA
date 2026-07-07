import cv2
import numpy as np
import os
from typing import List, Tuple, Optional

class Detection:
    def __init__(self, bbox, confidence=1.0, class_id=0, person_name='Unknown'):
        self.bbox = bbox
        self.confidence = confidence
        self.class_id = class_id
        self.person_name = person_name


class FaceDetector:
    MODE_YOLOX = 'yolox_torch'
    MODE_DEMO = 'demo'
    MODE_ONNX = 'onnx'

    def __init__(self, mode='demo'):
        self.mode = mode
        self.model = None
        self.class_names = []
        self.face_cascade = None
        self._prev_gray = None
        self._ref_faces = {}
        methods = {
            self.MODE_YOLOX: self._init_yolox,
            self.MODE_DEMO: self._init_demo,
            self.MODE_ONNX: self._init_onnx,
        }
        m = methods.get(mode)
        if m:
            m()
        else:
            raise ValueError('Unknown mode: ' + str(mode))

    def _init_demo(self):
        base = os.path.dirname(__file__)
        paths = [
            os.path.join(base, 'haarcascade_frontalface_default.xml'),
            os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml'),
        ]
        for p in paths:
            if os.path.exists(p):
                self.face_cascade = cv2.CascadeClassifier(p)
                break
        self._load_ref_faces()
        self.class_names = list(self._ref_faces.keys()) or ['Unknown']
        print('[Demo] Cascade:', 'OK' if self.face_cascade else 'NONE')
        print('[Demo] Faces:', list(self._ref_faces.keys()))

    def _load_ref_faces(self):
        d = os.path.join(os.path.dirname(__file__), 'faces')
        if os.path.exists(d):
            for f in os.listdir(d):
                if f.lower().endswith(('.jpg', '.png')):
                    name = os.path.splitext(f)[0]
                    img = cv2.imread(os.path.join(d, f), cv2.IMREAD_GRAYSCALE)
                    if img is not None:
                        self._ref_faces[name] = cv2.resize(img, (100, 100))

    def _init_yolox(self):
        try:
            import torch
            from yolox.exp import get_exp
            from yolox.utils import fuse_model
            mp = self._find_model('yolox_s.pth')
            if mp:
                exp = get_exp(exp_name='yolox-s')
                m = exp.get_model()
                m.load_state_dict(torch.load(mp, map_location='cpu')['model'])
                self.model = fuse_model(m)
                self.model.eval()
                print('[YOLOX] Loaded:', mp)
            else:
                print('[YOLOX] No model found, fallback demo')
                self._init_demo()
                self.mode = self.MODE_DEMO
        except Exception as e:
            print('[YOLOX] Error:', str(e), '- fallback demo')
            self._init_demo()
            self.mode = self.MODE_DEMO

    def _init_onnx(self):
        try:
            import onnxruntime as ort
            mp = self._find_model('yolox.onnx')
            if mp:
                self.model = ort.InferenceSession(mp)
                print('[ONNX] Loaded:', mp)
            else:
                print('[ONNX] No model found, fallback demo')
                self._init_demo()
                self.mode = self.MODE_DEMO
        except ImportError:
            print('[ONNX] onnxruntime not installed, fallback demo')
            self._init_demo()
            self.mode = self.MODE_DEMO

    @staticmethod
    def _find_model(name):
        b = os.path.dirname(__file__)
        for p in [os.path.join(b, 'models', name), os.path.join(b, name), name]:
            if os.path.exists(p):
                return p
        return None

    def detect(self, frame):
        if self.mode == self.MODE_DEMO:
            return self._detect_demo(frame)
        elif self.mode == self.MODE_YOLOX:
            return self._detect_yolox(frame)
        elif self.mode == self.MODE_ONNX:
            return self._detect_onnx(frame)
        return []

    def _detect_demo(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        detections = []
        h, w = frame.shape[:2]
        if self.face_cascade:
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 4, minSize=(50, 50))
            for (x, y, fw, fh) in faces:
                name = 'Unknown'
                if self._ref_faces:
                    name = self._match_face(gray[y:y+fh, x:x+fw])
                detections.append(Detection((x, y, fw, fh), 0.9, 0, name))
        if not detections and self._prev_gray is not None:
            diff = cv2.absdiff(self._prev_gray, gray)
            _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            thresh = cv2.erode(thresh, None, iterations=1)
            thresh = cv2.dilate(thresh, None, iterations=2)
            ctrs, _ = cv2.findContours(thresh, 0, 1)
            big = [(cv2.boundingRect(c), cv2.contourArea(c)) for c in ctrs if cv2.contourArea(c) > 2000]
            if big:
                (bx, by, bw, bh), _ = max(big, key=lambda s: s[1])
                cx, cy = bx + bw // 2, by + bh // 2
                sz = max(bw, bh) * 1.5
                bx = max(0, int(cx - sz // 2))
                by = max(0, int(cy - sz // 2))
                bw = min(w - bx, int(sz))
                bh = min(h - by, int(sz))
                detections.append(Detection((bx, by, bw, bh), 0.7, 0, 'visitor'))
        if self._prev_gray is None or not detections:
            self._prev_gray = gray
        return detections

    def _match_face(self, face_gray):
        if not self._ref_faces:
            return 'Unknown'
        try:
            fr = cv2.resize(face_gray, (100, 100))
            best = ('Unknown', 0.3)
            for n, rf in self._ref_faces.items():
                s = np.max(cv2.matchTemplate(fr, rf, cv2.TM_CCOEFF_NORMED))
                if s > best[1]:
                    best = (n, s)
            return best[0]
        except Exception:
            return 'Unknown'

    def _detect_yolox(self, frame):
        if self.model is None:
            return []
        try:
            import torch
            img, ratio = self._preprocess(frame, 640, 640, 'torch')
            with torch.no_grad():
                out = self.model(img)
            from yolox.utils import postprocess
            preds = postprocess(out, 3, 0.3, 0.65, num_classes=len(self.class_names))
            return self._parse_preds(preds, ratio)
        except Exception as e:
            print('[YOLOX] Infer error:', str(e))
            return []

    def _detect_onnx(self, frame):
        if self.model is None:
            return []
        try:
            img, ratio = self._preprocess(frame, 640, 640, 'numpy')
            out = self.model.run(None, {self.model.get_inputs()[0].name: img})[0]
            dets = []
            for p in out[0]:
                if p[4] < 0.3:
                    continue
                b = p[:4] / ratio
                x, y, x2, y2 = map(int, b)
                cid = int(p[5])
                n = self.class_names[cid] if cid < len(self.class_names) else ('C' + str(cid))
                dets.append(Detection((x, y, x2-x, y2-y), float(p[4]), cid, n))
            return dets
        except Exception as e:
            print('[ONNX] Infer error:', str(e))
            return []

    def _preprocess(self, frame, ih, iw, fmt='torch'):
        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = frame.shape[:2]
        r = min(ih / h, iw / w)
        nh, nw = int(h * r), int(w * r)
        img = cv2.resize(img, (nw, nh))
        p = np.full((ih, iw, 3), 114, dtype=np.uint8)
        p[:nh, :nw] = img
        p = p.astype(np.float32) / 255.0
        p = np.transpose(p, (2, 0, 1))
        if fmt == 'torch':
            import torch
            return torch.from_numpy(np.expand_dims(p, 0)), r
        return np.expand_dims(p, 0).astype(np.float32), r

    def _parse_preds(self, preds, ratio):
        dets = []
        if preds is None:
            return dets
        for p in preds[0]:
            b = p[:4].cpu().numpy() / ratio
            x, y, x2, y2 = map(int, b)
            cid = int(p[5])
            n = self.class_names[cid] if cid < len(self.class_names) else ('C' + str(cid))
            dets.append(Detection((x, y, x2-x, y2-y), float(p[4]), cid, n))
        return dets

    def get_best_detection(self, detections):
        if not detections:
            return None
        return max(detections, key=lambda d: d.confidence)

    def draw_detections(self, frame, detections):
        for det in detections:
            x, y, w, h = det.bbox
            color = (0, 255, 0) if det.person_name != 'Unknown' else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            label = det.person_name + ' (' + '{:.2f}'.format(det.confidence) + ')'
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x, y-th-6), (x+tw+4, y), (0, 0, 0), -1)
            cv2.putText(frame, label, (x+2, y-4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        return frame
    
    @staticmethod
    def create_module():
        """Create yolo_detector.py."""
        import inspect
        src = inspect.getsource(FaceDetector)
        src2 = inspect.getsource(Detection)
        out = '''import cv2
import numpy as np
import os
from typing import List, Tuple, Optional

'''
        out += src2 + '\n\n' + src
        path = os.path.join(os.path.dirname(__file__), 'yolo_detector.py')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print('Written:', path)
        print('Size:', os.path.getsize(path), 'bytes')
