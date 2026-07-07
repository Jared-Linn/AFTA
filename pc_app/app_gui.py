import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
import threading
import time
import os

from serial_protocol import SerialProtocol
from face_db import FaceDatabase
from record_log import RecordLog, PassRecord
from yolo_detector import FaceDetector, Detection


class AccessControlGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI\u4eba\u8138\u6838\u9a8c\u6d4b\u6e29\u95e8\u7981\u7cfb\u7edf - \u6ec7\u6c60\u5b66\u9662")
        self.root.geometry("1000x720")
        self.root.minsize(800, 600)
        
        self.serial = SerialProtocol()
        self.face_db = FaceDatabase()
        self.record_log = RecordLog()
        self.detector = FaceDetector(mode="demo")
        self.camera = None
        self.camera_running = False
        
        self.current_temp = 0.0
        self.current_distance = 0.0
        self.door_state = "closed"
        self.access_status = "idle"
        self.last_detected_name = ""
        
        self.serial.on_temp = self._on_temp
        self.serial.on_distance = self._on_distance
        self.serial.on_door = self._on_door
        self.serial.on_line = self._on_serial_line
        
        self._build_ui()
        self._update_timer()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _build_ui(self):
        top = ttk.Frame(self.root, padding=5)
        top.pack(fill=tk.X)
        
        ttk.Label(top, text="\u4e32\u53e3:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(top, textvariable=self.port_var,
                                        width=20, state="readonly")
        self.port_combo.pack(side=tk.LEFT, padx=2)
        self._refresh_ports()
        
        self.btn_refresh = ttk.Button(top, text="\u21bb", width=3,
                                       command=self._refresh_ports)
        self.btn_refresh.pack(side=tk.LEFT, padx=2)
        
        self.btn_connect = ttk.Button(top, text="\u8fde\u63a5",
                                       command=self._toggle_serial)
        self.btn_connect.pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(top, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        self.lbl_serial_status = ttk.Label(top, text="\u25cf \u672a\u8fde\u63a5",
                                            foreground="gray")
        self.lbl_serial_status.pack(side=tk.LEFT, padx=5)
        
        self.lbl_temp = ttk.Label(top, text="\ud83c\udf21 --.\u00b0C", font=("", 11, "bold"))
        self.lbl_temp.pack(side=tk.LEFT, padx=10)
        
        self.lbl_dist = ttk.Label(top, text="\ud83d\udccf --cm", font=("", 11))
        self.lbl_dist.pack(side=tk.LEFT, padx=10)
        
        self.lbl_door = ttk.Label(top, text="\ud83d\udeaa \u5173\u95ed", font=("", 11, "bold"),
                                   foreground="#555")
        self.lbl_door.pack(side=tk.LEFT, padx=10)
        
        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        
        cam_frame = ttk.LabelFrame(main, text="\u6444\u50cf\u5934", padding=2)
        cam_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.cam_label = ttk.Label(cam_frame)
        self.cam_label.pack(fill=tk.BOTH, expand=True)
        placeholder = Image.new('RGB', (640, 480), (30, 30, 30))
        self._cam_tk_img = ImageTk.PhotoImage(placeholder)
        self.cam_label.configure(image=self._cam_tk_img)
        
        right = ttk.Frame(main, width=280)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right.pack_propagate(False)
        
        sf = ttk.LabelFrame(right, text="\u901a\u884c\u72b6\u6001", padding=8)
        sf.pack(fill=tk.X, pady=(0, 5))
        
        self.lbl_access_icon = ttk.Label(sf, text="\u25cf",
                                          font=("", 36), foreground="#999")
        self.lbl_access_icon.pack()
        
        self.lbl_access_text = ttk.Label(sf, text="\u7b49\u5f85\u4e2d...",
                                          font=("", 12))
        self.lbl_access_text.pack()
        
        self.lbl_person = ttk.Label(sf, text="", font=("", 10))
        self.lbl_person.pack()
        
        cf = ttk.LabelFrame(right, text="\u63a7\u5236", padding=5)
        cf.pack(fill=tk.X, pady=(0, 5))
        
        bf = ttk.Frame(cf)
        bf.pack()
        
        self.btn_door_open = ttk.Button(bf, text="\ud83d\udeaa \u5f00\u95e8",
                                          command=self._on_door_open)
        self.btn_door_open.pack(side=tk.LEFT, padx=2)
        
        self.btn_door_close = ttk.Button(bf, text="\ud83d\udd12 \u5173\u95e8",
                                           command=self._on_door_close)
        self.btn_door_close.pack(side=tk.LEFT, padx=2)
        
        self.btn_export = ttk.Button(bf, text="\ud83d\udce5 \u5bfc\u51fa",
                                       command=self._on_export)
        self.btn_export.pack(side=tk.LEFT, padx=2)
        
        bottom = ttk.LabelFrame(self.root, text="\u901a\u884c\u8bb0\u5f55", padding=2)
        bottom.pack(fill=tk.BOTH, pady=(0, 5), padx=5)
        
        columns = ('time', 'name', 'temp', 'result', 'detail')
        self.tree = ttk.Treeview(bottom, columns=columns, show='headings', height=6)
        self.tree.heading('time', text='\u65f6\u95f4')
        self.tree.heading('name', text='\u59d3\u540d')
        self.tree.heading('temp', text='\u4f53\u6e29(\u00b0C)')
        self.tree.heading('result', text='\u7ed3\u679c')
        self.tree.heading('detail', text='\u8be6\u60c5')
        self.tree.column('time', width=150)
        self.tree.column('name', width=80)
        self.tree.column('temp', width=80)
        self.tree.column('result', width=100)
        self.tree.column('detail', width=150)
        
        sb = ttk.Scrollbar(bottom, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _refresh_ports(self):
        ports = SerialProtocol.list_ports()
        self.port_combo['values'] = [p.device + ' - ' + p.description for p in ports]
        if not self.port_var.get() and ports:
            self.port_combo.current(0)
    
    def _toggle_serial(self):
        if self.serial.is_connected:
            self.serial.disconnect()
            self.btn_connect.configure(text="\u8fde\u63a5")
            self.lbl_serial_status.configure(text="\u25cf \u672a\u8fde\u63a5", foreground="gray")
        else:
            pt = self.port_var.get()
            if not pt:
                messagebox.showwarning("\u63d0\u793a", "\u8bf7\u9009\u62e9\u4e32\u53e3")
                return
            try:
                self.serial.connect(pt.split(" - ")[0])
                self.btn_connect.configure(text="\u65ad\u5f00")
                self.lbl_serial_status.configure(text="\u25cf \u5df2\u8fde\u63a5", foreground="#2a2")
            except Exception as e:
                messagebox.showerror("\u8fde\u63a5\u5931\u8d25", str(e))
    
    def start_camera(self):
        if self.camera_running:
            return
        try:
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                self.camera = None
                print("[Camera] Cannot open camera")
                return
            self.camera_running = True
            print("[Camera] Started")
        except Exception as e:
            print("[Camera] Error:", str(e))
    
    def stop_camera(self):
        self.camera_running = False
        if self.camera:
            self.camera.release()
            self.camera = None
    
    def _process_frame(self):
        if not self.camera_running or self.camera is None:
            return
        try:
            ret, frame = self.camera.read()
            if not ret:
                return
            detections = self.detector.detect(frame)
            best = self.detector.get_best_detection(detections)
            if best and best.confidence > 0.5:
                self.last_detected_name = best.person_name
                if best.person_name != "Unknown":
                    self._try_access(best.person_name)
            frame = self.detector.draw_detections(frame, detections)
            self._draw_overlay(frame)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            max_w = 640
            if w > max_w:
                r = max_w / w
                frame_rgb = cv2.resize(frame_rgb, (max_w, int(h * r)))
            self._cam_tk_img = ImageTk.PhotoImage(Image.fromarray(frame_rgb))
            self.cam_label.configure(image=self._cam_tk_img)
        except Exception as e:
            print("[Camera] Frame error:", str(e))
    
    def _draw_overlay(self, frame):
        lines = [
            "Temp: {:.1f}C".format(self.current_temp) if self.current_temp > 0 else "Temp: --.-C",
            "Dist: {:.0f}cm".format(self.current_distance) if self.current_distance > 0 else "Dist: --cm",
            "Door: " + self.door_state.upper(),
        ]
        for i, line in enumerate(lines):
            cv2.putText(frame, line, (10, 25 + i * 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    def _try_access(self, person_name):
        if self.access_status == "verifying":
            return
        self.access_status = "verifying"
        person = self.face_db.get_by_name(person_name)
        if person is None:
            self._access_denied(person_name, "face_reject", "\u672a\u6388\u6743\u4eba\u5458")
            return
        if not person.is_allowed_now():
            self._access_denied(person_name, "face_reject",
                                "\u975e\u901a\u884c\u65f6\u6bb5({}-{})".format(
                                    person.allow_start, person.allow_end))
            return
        if self.current_temp > 0 and self.current_temp >= 37.3:
            self._access_denied(person_name, "temp_reject",
                                "\u4f53\u6e29\u5f02\u5e38: {:.1f}C".format(self.current_temp))
            return
        self._access_granted(person.name, person.role)
    
    def _access_granted(self, name, role):
        self.access_status = "granted"
        self.lbl_access_icon.configure(text="\u2705", foreground="#2a2")
        self.lbl_access_text.configure(text="\u2705 \u901a\u884c\u901a\u8fc7")
        self.lbl_person.configure(text=name + " (" + role + ")")
        self.serial.send_access_result(0, self.current_temp)
        self.serial.set_rgb(0, 255, 0)
        rec = self.record_log.add(name, "", self.current_temp, "pass")
        self._add_record_to_tree(rec)
        self.current_temp = 0.0
        self.last_detected_name = ""
        self.root.after(3000, self._reset_access_status)
    
    def _access_denied(self, name, reason, detail):
        self.access_status = "denied"
        self.lbl_access_icon.configure(text="\u274c", foreground="#d22")
        if reason == "temp_reject":
            self.lbl_access_text.configure(text="\u274c \u4f53\u6e29\u5f02\u5e38")
            self.serial.send_access_result(2, self.current_temp)
            self.serial.set_rgb(255, 0, 0)
        else:
            self.lbl_access_text.configure(text="\u274c \u4eba\u8138\u4e0d\u5339\u914d")
            self.serial.send_access_result(1)
            self.serial.set_rgb(255, 165, 0)
        self.lbl_person.configure(text=detail)
        rec = self.record_log.add(name or "Unknown", "", self.current_temp, reason, detail)
        self._add_record_to_tree(rec)
        self.root.after(3000, self._reset_access_status)
    
    def _reset_access_status(self):
        self.access_status = "idle"
        self.lbl_access_icon.configure(text="\u25cf", foreground="#999")
        self.lbl_access_text.configure(text="\u7b49\u5f85\u4e2d...")
        self.lbl_person.configure(text="")
    
    def _add_record_to_tree(self, rec):
        self.tree.insert('', 0, values=(
            rec.timestamp, rec.person_name,
            "{:.1f}".format(rec.temperature) if rec.temperature > 0 else "--",
            rec.result_text(), rec.detail))
    
    def _on_temp(self, temp):
        self.current_temp = temp
        self.lbl_temp.configure(text="\ud83c\udf21 {:.1f}C".format(temp))
    
    def _on_distance(self, dist):
        self.current_distance = dist
        self.lbl_dist.configure(text="\ud83d\udccf {:.0f}cm".format(dist))
        if dist < 50 and dist > 0:
            self.lbl_access_icon.configure(text="\ud83d\udcf7", foreground="#fa0")
            self.lbl_access_text.configure(text="\u4eba\u5458\u9760\u8fd1\uff0c\u8bc6\u522b\u4e2d...")
    
    def _on_door(self, state):
        self.door_state = state.lower()
        text = "\ud83d\udeaa \u5f00\u542f" if "open" in state.lower() else "\ud83d\udd12 \u5173\u95ed"
        fg = "#2a2" if "open" in state.lower() else "#555"
        self.lbl_door.configure(text=text, foreground=fg)
    
    def _on_serial_line(self, line):
        print("[STM32]", line)
    
    def _on_door_open(self):
        self.serial.door_open()
    
    def _on_door_close(self):
        self.serial.door_close()
    
    def _on_export(self):
        path = self.record_log.export_csv()
        if path:
            messagebox.showinfo("\u5bfc\u51fa\u6210\u529f",
                                "\u8bb0\u5f55\u5df2\u5bfc\u51fa\u81f3:\n" + os.path.abspath(path))
    
    def _update_timer(self):
        self._process_frame()
        self.root.after(50, self._update_timer)
    
    def _on_close(self):
        self.stop_camera()
        self.serial.disconnect()
        self.root.destroy()
    
    def run(self):
        self.start_camera()
        self.root.mainloop()
