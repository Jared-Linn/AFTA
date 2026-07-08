import cv2
import numpy as np
import os
from typing import List, Tuple, Optional
import sys, os as _os
_lib_dir = _os.path.join(_os.path.dirname(__file__), 'lib')
if _os.path.isdir(_lib_dir) and _os.path.exists(_os.path.join(_lib_dir, 'onnxruntime')):
    sys.path.insert(0, _lib_dir)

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
        self._ort_session = None
        self._ort_inp_name = ''
        # Try yuNet first (preferred for OpenCV 5)
        yunet_ok = self._init_yunet_ort()
        if yunet_ok:
            self._load_ref_faces()
            self.class_names = list(self._ref_faces.keys()) or ['Unknown']
            self._prev_gray = None
        if not yunet_ok:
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
        # Try to load Haar cascade (OpenCV 4 only)
        self.face_cascade = None
        cascade_p = os.path.join(base, 'haarcascade_frontalface_default.xml')
        if os.path.exists(cascade_p):
            try:
                cc = getattr(cv2, 'CascadeClassifier', None)
                if cc is not None:
                    self.face_cascade = cc(cascade_p)
                    if self.face_cascade.empty():
                        self.face_cascade = None
            except Exception:
                self.face_cascade = None
        # Load reference face images
        self._load_ref_faces()
        self.class_names = list(self._ref_faces.keys()) or ['Unknown']
        print('[Demo] Cascade:', 'OK' if self.face_cascade else 'NONE (OpenCV 5)')
        print('[Demo] Faces:', list(self._ref_faces.keys()))
        if not self.face_cascade and not self._ref_faces:
            print('[Demo] Using motion detection + template matching')

    def _load_ref_faces(self):
        d = os.path.join(os.path.dirname(__file__), 'faces')
        if os.path.exists(d):
            for f in os.listdir(d):
                if f.lower().endswith(('.jpg', '.png')):
                    name = os.path.splitext(f)[0]
                    with open(os.path.join(d, f), "rb") as _fb:
                        _img_data = _fb.read()
                    img = cv2.imdecode(np.frombuffer(_img_data, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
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

    def _init_yunet_ort(self):
        """Initialize yuNet face detector via onnxruntime."""
        try:
            import onnxruntime as ort
            import numpy as np
            model = _os.path.join(_os.path.dirname(__file__), 'face_detection_yunet_2023mar.onnx')
            if not _os.path.exists(model):
                print('[yuNet] Model not found:', model)
                return False
            self._ort_session = ort.InferenceSession(model)
            self._ort_inp_name = self._ort_session.get_inputs()[0].name
            print('[yuNet] ONNX Runtime session created')
            return True
        except Exception as e:
            print('[yuNet] Init failed:', str(e)[:80])
            return False

    def _detect_yunet_ort(self, frame):
        """Run yuNet face detection via onnxruntime."""
        import numpy as np
        import cv2
        h, w = frame.shape[:2]
        # Preprocess: blob with scale 1/128 and mean 127.5
        blob = cv2.dnn.blobFromImage(frame, 1.0/128.0, (640, 640), (127.5, 127.5, 127.5), swapRB=False)
        # Run inference
        outputs = self._ort_session.run(None, {self._ort_inp_name: blob})
        # Parse outputs: cls, obj, bbox, kps for strides 8, 16, 32
        stride_names = {8: '_8', 16: '_16', 32: '_32'}
        strides = [8, 16, 32]
        all_boxes = []
        for s in strides:
            sn = stride_names[s]
            cls = 1.0 / (1.0 + np.exp(-outputs[0 + strides.index(s)]))      # cls
            obj = 1.0 / (1.0 + np.exp(-outputs[3 + strides.index(s)]))      # obj
            bbox = outputs[6 + strides.index(s)]                             # bbox
            score = np.sqrt(cls * obj)
            keep = score.squeeze(-1) > 0.5
            if not np.any(keep):
                continue
            grid_h, grid_w = 640 // s, 640 // s
            scale_x, scale_y = w / 640.0, h / 640.0
            for i in np.where(keep)[0]:
                cy = i // grid_w
                cx = i % grid_w
                bx_val, by_val, bw_val, bh_val = bbox[0, i]
                center_x = (cx + bx_val) * s
                center_y = (cy + by_val) * s
                bw_exp = np.exp(bw_val) * s
                bh_exp = np.exp(bh_val) * s
                x1 = int((center_x - bw_exp / 2) * scale_x)
                y1 = int((center_y - bh_exp / 2) * scale_y)
                x2 = int((center_x + bw_exp / 2) * scale_x)
                y2 = int((center_y + bh_exp / 2) * scale_y)
                conf = float(score[0, i, 0])
                all_boxes.append((x1, y1, x2 - x1, y2 - y1, conf))
        # NMS
        detections = []
        all_boxes.sort(key=lambda b: b[4], reverse=True)
        used = [False] * len(all_boxes)
        for i in range(len(all_boxes)):
            if used[i]:
                continue
            x1, y1, bw, bh, conf = all_boxes[i]
            used[i] = True
            detections.append(Detection((x1, y1, bw, bh), conf, 0, 'Unknown'))
            for j in range(i + 1, len(all_boxes)):
                if used[j]:
                    continue
                x2, y2, bw2, bh2, _ = all_boxes[j]
                # IoU
                xi1, yi1 = max(x1, x2), max(y1, y2)
                xi2, yi2 = min(x1+bw, x2+bw2), min(y1+bh, y2+bh2)
                inter = max(0, xi2-xi1) * max(0, yi2-yi1)
                union = bw*bh + bw2*bh2 - inter
                if union > 0 and inter / union > 0.3:
                    used[j] = True
        # Match faces against reference images
        if self._ref_faces:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            for det in detections:
                x, y, fw, fh = det.bbox
                face_roi = gray[y:y+fh, x:x+fw]
                if face_roi.size > 0:
                    name = self._match_face(face_roi)
                    if name != 'Unknown':
                        det.person_name = name
        return detections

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
                # Try face matching on upper portion of motion region
                name = 'visitor'
                if self._ref_faces:
                    face_h = max(bh // 2, 40)
                    face_roi = gray[by:min(by+face_h, by+bh), bx:bx+bw]
                    if face_roi.size > 0:
                        matched = self._match_face(face_roi)
                        if matched != 'Unknown':
                            name = matched
                detections.append(Detection((bx, by, bw, bh), 0.7, 0, name))
        if self._prev_gray is None or not detections:
            self._prev_gray = gray
        return detections

    def _match_face(self, face_gray):
        if not self._ref_faces:
            return 'Unknown'
        try:
            fr = cv2.resize(face_gray, (100, 100))
            best = ('Unknown', 0.20)  # match threshold (降低以适配模板匹配低分场景)
            for n, rf in self._ref_faces.items():
                s = np.max(cv2.matchTemplate(fr, rf, cv2.TM_CCOEFF_NORMED))
                if s > best[1]:
                    best = (n, s)
            return best[0]
        except Exception:
            return 'Unknown'



    CHINESE_FONT = 'C:/Windows/Fonts/msyh.ttc'

    @staticmethod
    def put_cn(img, text, pos, size=20, color=(0,255,0)):
        """Draw Chinese text on OpenCV image using PIL"""
        from PIL import Image, ImageDraw, ImageFont
        img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        try:
            font = ImageFont.truetype(FaceDetector.CHINESE_FONT, size)
        except Exception:
            font = ImageFont.load_default()
        draw.text(pos, text, font=font, fill=color[::-1])
        return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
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
            frame = self.put_cn(frame, label, (x+2, y-18), size=16, color=color)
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
import sys, os as _os
_lib_dir = _os.path.join(_os.path.dirname(__file__), 'lib')
if _os.path.isdir(_lib_dir) and _os.path.exists(_os.path.join(_lib_dir, 'onnxruntime')):
    sys.path.insert(0, _lib_dir)

'''
        out += src2 + '\n\n' + src
        path = os.path.join(os.path.dirname(__file__), 'yolo_detector.py')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print('Written:', path)
        print('Size:', os.path.getsize(path), 'bytes')








