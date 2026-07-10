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
        self._ref_encodings = {}
        self._use_face_recognition = False
        self._yunet = None
        # Try yuNet first (preferred — uses OpenCV's FaceDetectorYN)
        yunet_ok = self._init_yunet_ort()
        if yunet_ok:
            self._load_ref_faces()
            ref_names = list(self._ref_encodings.keys()) or list(self._ref_faces.keys())
            self.class_names = ref_names or ['Unknown']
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
        ref_names = list(self._ref_encodings.keys()) or list(self._ref_faces.keys())
        self.class_names = ref_names or ['Unknown']
        print('[Demo] Cascade:', 'OK' if self.face_cascade else 'NONE (OpenCV 5)')
        print('[Demo] Faces:', ref_names)
        if not self.face_cascade and not self._ref_faces:
            print('[Demo] Using motion detection + template matching')

    def _load_ref_faces(self):
        """Load reference face images and pre-compute face encodings.

        Uses face_recognition library (dlib-based) for accurate face matching.
        Falls back to improved multi-metric comparison if not available.

        Strategy:
          1. Always load every reference image (no silent skip).
          2. When face_recognition fails on a reference, keep its grayscale
             fallback so that person can still be matched via LBPH.
          3. Use cv2.imdecode (not cv2.imread) to avoid CJK filename issues
             on Windows GBK locale.
        """
        d = os.path.join(os.path.dirname(__file__), 'faces')
        if not os.path.exists(d):
            return

        # Collect all image files
        img_files = [f for f in os.listdir(d) if f.lower().endswith(('.jpg', '.png'))]
        if not img_files:
            return

        # ---- Step 1: try face_recognition (128-d embedding) ----
        try:
            import face_recognition  # noqa: F811
            self._use_face_recognition = True
            self._ref_encodings = {}

            failed_names = []  # track which images dlib can't extract a face from
            for f in img_files:
                name = os.path.splitext(f)[0]
                img_path = os.path.join(d, f)
                try:
                    img = face_recognition.load_image_file(img_path)
                    encodings = face_recognition.face_encodings(img)
                    if encodings:
                        self._ref_encodings[name] = encodings[0]
                        print('[FaceDB] Encoding OK: {}'.format(name))
                    else:
                        print('[FaceDB] WARNING: face_recognition found NO face in {} '
                              '— will use fallback LBPH for this person'.format(f))
                        failed_names.append(name)
                except Exception as ex:
                    print('[FaceDB] WARNING: load failed for {}: {}'.format(f, ex))
                    failed_names.append(name)

            if self._ref_encodings:
                n_ok = len(self._ref_encodings)
                n_total = len(img_files)
                print('[FaceDB] Using face_recognition: {}/{} persons loaded as encoding'.format(
                    n_ok, n_total))

                # If everyone worked, we're done
                if not failed_names:
                    return
                # Otherwise, also load grayscale fallbacks for the failures
                # so matching still works for them via LBPH
                self._ref_faces = {}
                self._ref_faces_eq = {}
                for f in img_files:
                    name = os.path.splitext(f)[0]
                    if name in self._ref_encodings:
                        continue  # already have a good encoding
                    img_path = os.path.join(d, f)
                    with open(img_path, "rb") as _fb:
                        _img_data = _fb.read()
                    img = cv2.imdecode(np.frombuffer(_img_data, dtype=np.uint8),
                                       cv2.IMREAD_GRAYSCALE)
                    if img is not None:
                        img = cv2.resize(img, (100, 100))
                        self._ref_faces[name] = img
                        self._ref_faces_eq[name] = cv2.equalizeHist(img)
                        print('[FaceDB] Grayscale fallback for: {}'.format(name))
                if self._ref_faces:
                    print('[FaceDB] Added {} grayscale fallbacks'.format(len(self._ref_faces)))
                return
        except ImportError:
            print('[FaceDB] face_recognition not installed, using fallback')

        # ---- Step 2: full grayscale fallback ----
        self._use_face_recognition = False
        self._ref_faces = {}
        self._ref_faces_eq = {}  # Pre-equalized for faster matching
        for f in img_files:
            name = os.path.splitext(f)[0]
            img_path = os.path.join(d, f)
            with open(img_path, "rb") as _fb:
                _img_data = _fb.read()
            img = cv2.imdecode(np.frombuffer(_img_data, dtype=np.uint8),
                               cv2.IMREAD_GRAYSCALE)
            if img is not None:
                img = cv2.resize(img, (100, 100))
                self._ref_faces[name] = img
                self._ref_faces_eq[name] = cv2.equalizeHist(img)
        print('[FaceDB] Fallback: {} grayscale references loaded'.format(
            len(self._ref_faces)))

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
        if self._yunet is not None:
            return self._detect_yunet_ort(frame)
        if self.mode == self.MODE_DEMO:
            return self._detect_demo(frame)
        elif self.mode == self.MODE_YOLOX:
            return self._detect_yolox(frame)
        elif self.mode == self.MODE_ONNX:
            return self._detect_onnx(frame)
        return []

    def _init_yunet_ort(self):
        """Initialize yuNet face detector via OpenCV FaceDetectorYN.

        On Windows with CJK paths, cv2.FaceDetectorYN.create() can fail because
        the ONNX C++ backend uses narrow-char (ANSI) file APIs that cannot
        handle Unicode paths.  We work around this by:
          1. Trying the original path first.
          2. On failure, copying the model bytes to a pure‑ASCII location
             (drive root, e.g. D:/_yunet_afta.onnx) and loading from there.
        """
        try:
            import shutil
            model = _os.path.join(_os.path.dirname(__file__),
                                  'face_detection_yunet_2023mar.onnx')
            if not _os.path.exists(model):
                print('[yuNet] Model not found:', model)
                return False

            model_to_load = model
            temp_model = None

            # Heuristic: does the path contain non-ASCII characters?
            try:
                # Force use of ASCII-safe location when path has non-ASCII chars
                model.encode('ascii')
            except UnicodeEncodeError:
                # Read model bytes and write to a pure-ASCII-safe location.
                # We try D:/ then C:/ — drive roots are the most reliable
                # ASCII-only writable directories on CJK Windows installs.
                with open(model, 'rb') as f:
                    model_bytes = f.read()
                for drive in ['D:/', 'C:/']:
                    candidate = drive + '_yunet_afta.onnx'
                    try:
                        with open(candidate, 'wb') as f:
                            f.write(model_bytes)
                        temp_model = candidate
                        model_to_load = temp_model
                        print('[yuNet] Copied model to ' + candidate)
                        break
                    except (OSError, IOError, PermissionError):
                        continue
                if temp_model is None:
                    # Last resort: try original path anyway
                    print('[yuNet] WARNING: could not find ASCII-safe temp '
                          'location, trying original path')

            self._yunet = cv2.FaceDetectorYN.create(
                model_to_load, "", (320, 320),
                score_threshold=0.5,
                nms_threshold=0.3,
                top_k=5000
            )
            print('[yuNet] FaceDetectorYN created')
            return True
        except Exception as e:
            print('[yuNet] Init failed:', str(e)[:80])
            self._yunet = None
            return False
        finally:
            # Clean up the temp copy if we created one
            if 'temp_model' in dir() and temp_model and _os.path.exists(temp_model):
                try:
                    _os.remove(temp_model)
                except Exception:
                    pass

    def _detect_yunet_ort(self, frame):
        """Run yuNet face detection via cv2.FaceDetectorYN.

        Returns:
            List of Detection objects with matched person names.
        """
        h, w = frame.shape[:2]
        self._yunet.setInputSize((w, h))
        _, faces = self._yunet.detect(frame)

        detections = []
        if faces is not None:
            # faces shape: (N, 15) — [x, y, w, h, x_re, y_re, x_le, y_le,
            #   x_nt, y_nt, x_rcm, y_rcm, x_lcm, y_lcm, confidence]
            for face in faces:
                x, y, fw, fh = int(face[0]), int(face[1]), int(face[2]), int(face[3])
                conf = float(face[14]) if face.shape[0] > 14 else float(np.max(face[4:14]))
                # Clamp to frame bounds
                x = max(0, x); y = max(0, y)
                fw = min(fw, w - x); fh = min(fh, h - y)
                if fw <= 0 or fh <= 0:
                    continue
                detections.append(Detection((x, y, fw, fh), conf, 0, 'Unknown'))

        # Match faces against reference images
        if self._ref_encodings or self._ref_faces:
            for det in detections:
                x_d, y_d, fw_d, fh_d = det.bbox
                face_roi = frame[y_d:y_d+fh_d, x_d:x_d+fw_d]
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
                if self._ref_encodings or self._ref_faces:
                    name = self._match_face(frame[y:y+fh, x:x+fw])  # BGR for better recognition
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
                if self._ref_encodings or self._ref_faces:
                    face_h = max(bh // 2, 40)
                    face_roi = frame[by:min(by+face_h, by+bh), bx:bx+bw]  # BGR
                    if face_roi.size > 0:
                        matched = self._match_face(face_roi)
                        if matched != 'Unknown':
                            name = matched
                detections.append(Detection((bx, by, bw, bh), 0.7, 0, name))
        if self._prev_gray is None or not detections:
            self._prev_gray = gray
        return detections

    def _match_face(self, face_img):
        """Match detected face against reference faces.

        Strategy:
          1. Try face_recognition embedding match first (if available).
          2. If that returns Unknown AND grayscale fallbacks exist, also try
             LBPH — this covers people whose reference photo dlib can't parse.
        """
        if self._use_face_recognition and self._ref_encodings:
            name = self._match_face_encoding(face_img)
            if name != 'Unknown':
                return name
            # Encoding path didn't match; try grayscale fallback if we have any
            if self._ref_faces:
                return self._match_face_fallback(face_img)
            return 'Unknown'
        elif self._ref_faces:
            return self._match_face_fallback(face_img)
        return 'Unknown'

    def _match_face_encoding(self, face_bgr):
        """Match using face_recognition 128-d embeddings + Euclidean distance.

        The face ROI is already cropped by yuNet, so we know it contains a
        face.  Passing known_face_locations=[(0, w, h, 0)] tells dlib to
        extract the encoding from the whole image rather than re-running the
        HOG face-detection pass — which can miss faces on tight crops.
        """
        import face_recognition

        if not self._ref_encodings:
            return 'Unknown'

        try:
            # face_recognition expects RGB
            if len(face_bgr.shape) == 2:
                rgb = cv2.cvtColor(face_bgr, cv2.COLOR_GRAY2RGB)
            else:
                rgb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)

            h, w = rgb.shape[:2]
            # Tell dlib the face fills the whole image (avoids re-detection)
            encodings = face_recognition.face_encodings(
                rgb, known_face_locations=[(0, w, h, 0)])

            if not encodings:
                return 'Unknown'

            face_encoding = encodings[0]
            best_name = 'Unknown'
            best_distance = 0.6  # standard face_recognition threshold

            for name, ref_encoding in self._ref_encodings.items():
                distance = np.linalg.norm(face_encoding - ref_encoding)
                if distance < best_distance:
                    best_distance = distance
                    best_name = name

            return best_name
        except Exception as e:
            print('[FaceRec] Encoding error: {}'.format(e))
            return 'Unknown'

    # ── Grid dimensions for regional LBPH ──
    LBPH_GRID_X = 8
    LBPH_GRID_Y = 8

    def _match_face_fallback(self, face_img):
        """Fallback: Regional LBPH (Local Binary Patterns Histogram).

        Standard face-recognition approach used by OpenCV's LBPHFaceRecognizer:
          1. Histogram equalization for lighting invariance
          2. Divide face into N×M grid regions
          3. Compute uniform LBP histogram per region → spatial feature vector
          4. Compare two feature vectors via chi-square distance
          5. Convert distance to confidence using exponential kernel
        """
        if not self._ref_faces:
            return 'Unknown'
        try:
            # ── Preprocessing ──
            if len(face_img.shape) == 3:
                face_gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
            else:
                face_gray = face_img

            face_gray = cv2.equalizeHist(face_gray)
            face_gray = cv2.resize(face_gray, (100, 100))

            # Extract regional LBPH feature vector
            query_vec = self._extract_region_lbph(face_gray)

            best_name = 'Unknown'
            best_confidence = 0.0
            # Threshold: similarity must exceed 0.55 to count as a match
            MIN_CONFIDENCE = 0.55

            for name, ref_eq in self._ref_faces_eq.items():
                ref_vec = self._extract_region_lbph(ref_eq)

                # Chi-square distance between feature vectors
                chi2_dist = cv2.compareHist(query_vec, ref_vec, cv2.HISTCMP_CHISQR)

                # Convert distance to confidence (exponential kernel)
                # Typical chi2 distances: same person ~0.3-0.9, different ~1.2+
                confidence = np.exp(-chi2_dist / 0.8)

                if confidence > best_confidence and confidence >= MIN_CONFIDENCE:
                    best_confidence = confidence
                    best_name = name

            return best_name
        except Exception:
            return 'Unknown'

    def _extract_region_lbph(self, gray_img):
        """Extract regional LBPH feature vector from a 100×100 face image.

        Divides the image into GRID_X × GRID_Y cells, computes a 59-bin
        uniform LBP histogram per cell, and concatenates them into a single
        spatially-aware feature vector.

        Uniform LBP (8,1): only patterns with ≤2 bitwise transitions (58 codes
        + 1 non-uniform bin = 59 bins) — captures edges, corners, spots.
        """
        h, w = gray_img.shape
        cell_h = max(1, h // self.LBPH_GRID_Y)
        cell_w = max(1, w // self.LBPH_GRID_X)

        all_hists = []
        for row in range(self.LBPH_GRID_Y):
            y1 = row * cell_h
            y2 = y1 + cell_h if row < self.LBPH_GRID_Y - 1 else h
            for col in range(self.LBPH_GRID_X):
                x1 = col * cell_w
                x2 = x1 + cell_w if col < self.LBPH_GRID_X - 1 else w
                cell = gray_img[y1:y2, x1:x2]
                hist = self._uniform_lbp_hist(cell)
                all_hists.append(hist)

        # Concatenate into one long feature vector
        feature_vec = np.concatenate(all_hists).astype(np.float32)
        # Normalize to [0, 1]
        total = feature_vec.sum()
        if total > 0:
            feature_vec /= total
        return feature_vec

    @staticmethod
    def _uniform_lbp_hist(cell):
        """Compute 59-bin uniform LBP histogram for a single image cell.

        Uses LBP(8,1): 8 sampling points on a circle of radius 1.
        A pattern is "uniform" if it has ≤2 bitwise 0↔1 transitions.
        Of 256 possible 8-bit patterns, 58 are uniform + 1 bin for all
        non-uniform patterns = 59 bins.
        """
        h, w = cell.shape
        if h < 3 or w < 3:
            return np.zeros(59, dtype=np.float32)

        # 8 neighbours at radius 1
        offsets = [(-1,-1), (-1,0), (-1,1), (0,1), (1,1), (1,0), (1,-1), (0,-1)]

        # Pad cell to handle borders (replicate edge)
        padded = np.pad(cell, 1, mode='edge')
        center = padded[1:-1, 1:-1]

        # Build LBP codes: bit k is 1 if neighbour ≥ center
        lbp = np.zeros_like(center, dtype=np.uint8)
        for k, (dy, dx) in enumerate(offsets):
            neighbour = padded[1+dy:1+dy+h, 1+dx:1+dx+w]
            lbp |= ((neighbour >= center).astype(np.uint8) << k)

        # Map 256 LBP codes → 59 uniform bins
        # Precomputed lookup table for uniform patterns
        uniform59 = FaceDetector._get_uniform_lbp_table()
        mapped = uniform59[lbp]

        hist = cv2.calcHist([mapped.astype(np.uint8)], [0], None, [59], [0, 59])
        cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
        return hist.flatten().astype(np.float32)

    _UNIFORM_LBP_TABLE = None

    @staticmethod
    def _get_uniform_lbp_table():
        """Build 256→59 uniform-LBP lookup table (cached)."""
        if FaceDetector._UNIFORM_LBP_TABLE is not None:
            return FaceDetector._UNIFORM_LBP_TABLE

        table = np.zeros(256, dtype=np.uint8)
        next_bin = 0
        for i in range(256):
            # Count bitwise transitions in circular 8-bit pattern
            transitions = 0
            for bit in range(8):
                a = (i >> bit) & 1
                b = (i >> ((bit + 1) % 8)) & 1
                if a != b:
                    transitions += 1
            if transitions <= 2:
                # Uniform pattern → assign next available bin
                table[i] = next_bin
                next_bin += 1
            else:
                # Non-uniform → bin 58 (last bin)
                table[i] = 58

        FaceDetector._UNIFORM_LBP_TABLE = table
        return table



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
        # Filter out motion-noise detections and low-confidence junk
        valid = [d for d in detections
                 if d.person_name != 'visitor' and d.confidence > 0.5]
        if not valid:
            return None
        return max(valid, key=lambda d: d.confidence)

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








