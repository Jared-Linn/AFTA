import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app_gui import AccessControlGUI
from yolo_detector import FaceDetector


def main():
    mode = "demo"
    if "--yolox" in sys.argv:
        mode = "yolox_torch"
        print("[Main] YOLOX Torch mode")
    elif "--onnx" in sys.argv:
        mode = "onnx"
        print("[Main] ONNX Runtime mode")
    
    gui = AccessControlGUI()
    gui.detector = FaceDetector(mode=mode)
    
    print("[Main] Starting AI Face Recognition Access Control System")
    print("[Main] Detection mode:", mode)
    print("[Main] Authorized:", gui.face_db.get_names())
    
    gui.run()


if __name__ == "__main__":
    main()
