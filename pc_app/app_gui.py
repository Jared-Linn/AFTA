import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
import threading
import time
import os
import datetime

from serial_protocol import SerialProtocol
from face_db import FaceDatabase
from record_log import RecordLog, PassRecord
from yolo_detector import FaceDetector, Detection

from mask_detector import MaskDetector

class AccessControlGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI人脸核验测温门禁系统 - 滇池学院")
        self.root.geometry("1200x760")
        self.root.minsize(800, 600)

        self.serial = SerialProtocol()
        self.face_db = FaceDatabase()
        self.record_log = RecordLog()
        self.detector = FaceDetector(mode="demo")
        self.camera = None
        self.camera_running = False
        self.mask_detector = MaskDetector()
        self.tamper_alarm = False

        self.current_temp = 0.0
        self.current_distance = 0.0
        self.door_state = "closed"
        self.access_status = "idle"
        self.last_detected_name = ""
        self._verifying_name = ""

        self._flash_id = None
        self._close_id = None
        self.tailgating_detected = False
        self._poll_id = None
        self._verifying_timeout_id = None
        self._temp_requested = False

        # Mask detection caching
        self._mask_ok = True
        self._mask_conf = 0.0
        self._mask_enabled = True

        # Face match throttling: only match every N frames
        self._match_frame_counter = 0
        self._cached_name = "Unknown"

        # Anti-tailgating with debounce
        self._tailgating_frame_count = 0
        self._tailgating_cooldown_id = None

        # Log throttling: suppress duplicate rejections
        self._last_reject_time = {}  # {person_name: timestamp}

        # Camera health
        self._cam_fail_count = 0
        self._cam_reconnecting = False

        # Timer reentrancy guards
        self._processing_frame = False
        self._polling = False

        self.serial.on_temp = self._on_temp
        self.serial.on_distance = self._on_distance
        self.serial.on_line = self._on_serial_line
        self.serial.on_tamper = self._on_tamper

        self._build_ui()
        self._start_distance_polling()
        self._update_timer()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=5)
        top.pack(fill=tk.X)

        ttk.Label(top, text="串口:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(top, textvariable=self.port_var, width=20, state="readonly")
        self.port_combo.pack(side=tk.LEFT, padx=2)
        self._refresh_ports()

        self.btn_refresh = ttk.Button(top, text="↻", width=3, command=self._refresh_ports)
        self.btn_refresh.pack(side=tk.LEFT, padx=2)

        self.btn_connect = ttk.Button(top, text="连接", command=self._toggle_serial)
        self.btn_connect.pack(side=tk.LEFT, padx=5)

        ttk.Separator(top, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)

        self.lbl_serial_status = ttk.Label(top, text="● 未连接", foreground="gray")
        self.lbl_serial_status.pack(side=tk.LEFT, padx=5)

        self.lbl_temp = ttk.Label(top, text="🌡 --.°C", font=("", 11, "bold"))
        self.lbl_temp.pack(side=tk.LEFT, padx=10)

        self.lbl_dist = ttk.Label(top, text="📏 --cm", font=("", 11))
        self.lbl_dist.pack(side=tk.LEFT, padx=10)

        self.lbl_door = ttk.Label(top, text="🚪 关闭", font=("", 11, "bold"), foreground="#555")
        self.lbl_door.pack(side=tk.LEFT, padx=10)
        self.lbl_tamper = ttk.Label(top, text="🔓 正常", font=("", 11), foreground="#2a2")
        self.lbl_tamper.pack(side=tk.LEFT, padx=10)

        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)

        cam_frame = ttk.LabelFrame(main, text="摄像头", padding=2)
        cam_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.cam_label = ttk.Label(cam_frame)
        self.cam_label.pack(fill=tk.BOTH, expand=True)
        placeholder = Image.new('RGB', (640, 480), (30, 30, 30))
        self._cam_tk_img = ImageTk.PhotoImage(placeholder)
        self.cam_label.configure(image=self._cam_tk_img)

        right = ttk.Frame(main, width=300)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right.pack_propagate(False)

        sf = ttk.LabelFrame(right, text="通行状态", padding=8)
        sf.pack(fill=tk.X, pady=(0, 5))
        self.lbl_access_icon = ttk.Label(sf, text="●", font=("", 36), foreground="#999")
        self.lbl_access_icon.pack()
        self.lbl_access_text = ttk.Label(sf, text="等待中...", font=("", 12))
        self.lbl_access_text.pack()
        self.lbl_person = ttk.Label(sf, text="", font=("", 10))
        self.lbl_person.pack()

        cf = ttk.LabelFrame(right, text="控制", padding=5)
        cf.pack(fill=tk.X, pady=(0, 5))
        ctrl_inner = ttk.Frame(cf)
        ctrl_inner.pack(fill=tk.X)

        row1 = ttk.Frame(ctrl_inner)
        row1.pack(fill=tk.X, pady=1)
        self.btn_door_open = ttk.Button(row1, text="🚪 开门", command=self._on_door_open)
        self.btn_door_open.pack(side=tk.LEFT, padx=2)
        self.btn_door_close = ttk.Button(row1, text="🔒 关门", command=self._on_door_close)
        self.btn_door_close.pack(side=tk.LEFT, padx=2)
        self.btn_export = ttk.Button(row1, text="📥 导出", command=self._on_export)
        self.btn_export.pack(side=tk.LEFT, padx=2)

        row2 = ttk.Frame(ctrl_inner)
        row2.pack(fill=tk.X, pady=1)
        self.btn_read_temp = ttk.Button(row2, text="🌡 读温度", command=lambda: self.serial.read_temp())
        self.btn_read_temp.pack(side=tk.LEFT, padx=2)
        self.btn_read_dist = ttk.Button(row2, text="📏 读距离", command=lambda: self.serial.read_distance())
        self.btn_read_dist.pack(side=tk.LEFT, padx=2)

        row3 = ttk.Frame(ctrl_inner)
        row3.pack(fill=tk.X, pady=1)
        self.btn_sim_pass = ttk.Button(row3, text="✅ 模拟通过", command=lambda: self._simulate_access(True))
        self.btn_sim_pass.pack(side=tk.LEFT, padx=2)
        self.btn_sim_reject = ttk.Button(row3, text="❌ 模拟拒绝", command=lambda: self._simulate_access(False))

        row4 = ttk.Frame(ctrl_inner)
        row4.pack(fill=tk.X, pady=1)
        self.btn_manage = ttk.Button(row4, text="👥 人员管理", command=self._open_user_manager)
        self.btn_manage.pack(side=tk.LEFT, padx=2)
        self.btn_enroll = ttk.Button(row4, text="📷 录入人脸", command=self._launch_enroll)
        self.btn_enroll.pack(side=tk.LEFT, padx=2)
        self.btn_sim_reject.pack(side=tk.LEFT, padx=2)

        # Remote control + alarm
        row5 = ttk.Frame(ctrl_inner)
        row5.pack(fill=tk.X, pady=1)
        self.btn_remote_open = ttk.Button(row5, text="🔑 远程开门", command=self._on_remote_door_open)
        self.btn_remote_open.pack(side=tk.LEFT, padx=2)
        self.btn_remote_close = ttk.Button(row5, text="🔑 远程关门", command=self._on_remote_door_close)
        self.btn_remote_close.pack(side=tk.LEFT, padx=2)
        self.btn_alarm_reset = ttk.Button(row5, text="🔕 复位报警", command=self._on_alarm_reset)
        self.btn_alarm_reset.pack(side=tk.LEFT, padx=2)

        # Mask detection toggle
        row6 = ttk.Frame(ctrl_inner)
        row6.pack(fill=tk.X, pady=1)
        self.var_mask_enable = tk.BooleanVar(value=True)
        self.chk_mask = ttk.Checkbutton(row6, text="😷 口罩检测", variable=self.var_mask_enable, command=self._on_mask_toggle)
        self.chk_mask.pack(side=tk.LEFT, padx=2)

        # Bottom: records + log side by side
        bottom_frame = ttk.Frame(self.root)
        bottom_frame.pack(fill=tk.BOTH, pady=(0, 5), padx=5)

        record_frame = ttk.LabelFrame(bottom_frame, text="通行记录", padding=2)
        record_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        columns = ('time', 'name', 'temp', 'result', 'detail')
        self.tree = ttk.Treeview(record_frame, columns=columns, show='headings', height=6)
        self.tree.heading('time', text='时间')
        self.tree.heading('name', text='姓名')
        self.tree.heading('temp', text='体温(°C)')
        self.tree.heading('result', text='结果')
        self.tree.heading('detail', text='详情')
        self.tree.column('time', width=150)
        self.tree.column('name', width=80)
        self.tree.column('temp', width=80)
        self.tree.column('result', width=100)
        self.tree.column('detail', width=150)
        tree_sb = ttk.Scrollbar(record_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_sb.pack(side=tk.RIGHT, fill=tk.Y)

        log_frame = ttk.LabelFrame(bottom_frame, text="状态日志", padding=2)
        log_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(5, 0))
        log_frame.pack_propagate(False)
        log_frame.configure(width=300)
        self.log_text = tk.Text(log_frame, height=6, width=30, state=tk.DISABLED,
                                 font=("Consolas", 9), wrap=tk.WORD)
        log_sb = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_sb.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_sb.pack(side=tk.RIGHT, fill=tk.Y)

    def _refresh_ports(self):
        ports = SerialProtocol.list_ports()
        self.port_combo['values'] = [p.device + ' - ' + p.description for p in ports]
        if not self.port_var.get() and ports:
            self.port_combo.current(0)

    def _toggle_serial(self):
        if self.serial.is_connected:
            self.serial.disconnect()
            self.btn_connect.configure(text="连接")
            self.lbl_serial_status.configure(text="● 未连接", foreground="gray")
        else:
            pt = self.port_var.get()
            if not pt:
                messagebox.showwarning("提示", "请选择串口")
                return
            try:
                self.serial.connect(pt.split(" - ")[0])
                self.btn_connect.configure(text="断开")
                self.lbl_serial_status.configure(text="● 已连接", foreground="#2a2")
            except Exception as e:
                messagebox.showerror("连接失败", str(e))

    def start_camera(self):
        if self.camera_running:
            return
        try:
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                self.camera = None
                self._log("[摄像头] 无法打开摄像头")
                return
            self.camera_running = True
            self._log("[摄像头] 已启动")
        except Exception as e:
            self._log("[摄像头] 错误: " + str(e))

    def stop_camera(self):
        self.camera_running = False
        if self.camera:
            self.camera.release()
            self.camera = None

    def _reconnect_camera(self):
        """Attempt to reconnect the camera after failure."""
        if self._cam_reconnecting:
            return
        self._cam_reconnecting = True
        self._cam_fail_count = 0
        self.stop_camera()
        self._log("[摄像头] 正在重连...")
        self.root.after(1000, self._do_reconnect)

    def _do_reconnect(self):
        try:
            self.camera = cv2.VideoCapture(0)
            if self.camera.isOpened():
                self.camera_running = True
                self._cam_reconnecting = False
                self._log("[摄像头] 重连成功")
            else:
                self.camera = None
                self._cam_reconnecting = False
                self._log("[摄像头] 重连失败，3秒后重试...")
                self.root.after(3000, self._reconnect_camera)
        except Exception as e:
            self._cam_reconnecting = False
            self._log("[摄像头] 重连异常: {}".format(e))

    def _process_frame(self):
        if not self.camera_running or self.camera is None:
            return
        if self._cam_reconnecting:
            return
        try:
            ret, frame = self.camera.read()
            if not ret:
                self._cam_fail_count += 1
                if self._cam_fail_count >= 5:
                    self._log("[摄像头] 连续读取失败，尝试重连...")
                    self._reconnect_camera()
                return
            self._cam_fail_count = 0
            detections = self.detector.detect(frame)

            # Face matching throttling: only run full match every 5 frames
            self._match_frame_counter += 1
            do_match = (self._match_frame_counter % 5 == 0)
            if do_match and detections:
                best = self.detector.get_best_detection(detections)
                if best:
                    self._cached_name = best.person_name
            best_name = self._cached_name

            # Mask detection: check the best detected face for mask
            self._mask_ok = True
            self._mask_conf = 0.0
            if detections:
                best_det = self.detector.get_best_detection(detections)
                if best_det:
                    x, y, fw, fh = best_det.bbox
                    face_roi = frame[y:y+fh, x:x+fw]
                    if face_roi.size > 0:
                        self._mask_ok, self._mask_conf = self.mask_detector.predict(face_roi)

            # Anti-tailgating with debounce: require N consecutive multi-face frames
            face_cnt = len([d for d in detections if d.confidence > 0.3])
            if face_cnt > 1:
                self._tailgating_frame_count += 1
            else:
                self._tailgating_frame_count = max(0, self._tailgating_frame_count - 1)

            # Trigger tailgating after 3 consecutive multi-face frames
            if self._tailgating_frame_count >= 3 and not self.tailgating_detected:
                self.tailgating_detected = True
                self.root.after(0, self._on_tailgating_detected)
                # Start 5s cooldown to prevent repeated triggers
                if self._tailgating_cooldown_id:
                    self.root.after_cancel(self._tailgating_cooldown_id)
                self._tailgating_cooldown_id = self.root.after(
                    5000, self._clear_tailgating_cooldown)
            # Clear tailgating after 2s of single-face (debounce exit)
            elif face_cnt <= 1 and self.tailgating_detected:
                if self._tailgating_frame_count <= 0:
                    self.root.after(2000, self._clear_tailgating)

            if best_name != "Unknown" and self.access_status == "detecting":
                self._start_access(best_name)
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
        except cv2.error as e:
            self._log("[OpenCV] 错误: {}".format(e))
            self._cam_fail_count += 1
            if self._cam_fail_count >= 5:
                self._log("[摄像头] OpenCV错误连续发生，尝试重连...")
                self._reconnect_camera()
        except Exception as e:
            self._log("[摄像头] 异常: {}".format(e))
            import traceback
            self._log(traceback.format_exc())

    def _draw_overlay(self, frame):
        lines = [
            "Temp: {:.1f}C".format(self.current_temp) if self.current_temp > 0 else "Temp: --.-C",
            "Dist: {:.0f}cm".format(self.current_distance) if self.current_distance > 0 else "Dist: --cm",
            "Door: " + self.door_state.upper(),
            "Status: " + self.access_status.upper(),
            "Mask: {} ({:.0f}%)".format("Yes" if self._mask_ok else "No", self._mask_conf * 100),
            "Mask Detect: " + ("ON" if self._mask_enabled else "OFF"),
        ]
        for i, line in enumerate(lines):
            cv2.putText(frame, line, (10, 25 + i * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

    def _start_distance_polling(self):
        self._poll_distance()

    def _poll_distance(self):
        if self._polling:
            return
        self._polling = True
        try:
            if not self.serial.is_connected:
                self._poll_id = self.root.after(500, self._poll_distance)
                return
            self.serial.read_distance()
            self._poll_id = self.root.after(500, self._poll_distance)
        finally:
            self._polling = False

    def _start_access(self, person_name):
        if self.access_status not in ("idle", "detecting"):
            return
        person = self.face_db.get_by_name(person_name)
        if person is None:
            self._access_denied(person_name, "face_reject", "未授权人员")
            return
        if self.tailgating_detected:
            self._access_denied(person_name, "face_reject", "防尾随触发")
            return
        if self._mask_enabled and not self._mask_ok:
            self._access_denied(person_name, "face_reject", "未佩戴口罩")
            return
        if person.role != "admin" and not person.is_allowed_now():
            self._access_denied(person_name, "face_reject",
                                "非通行时段({}-{})".format(person.allow_start, person.allow_end))
            return
        self._log("核验中: " + person_name)
        self.access_status = "verifying"
        self._verifying_name = person_name
        self.last_detected_name = person_name
        self.lbl_access_icon.configure(text="⏳", foreground="#fa0")
        self.lbl_access_text.configure(text="核验中...")
        self.lbl_person.configure(text=person_name)
        self.current_temp = 0.0
        # Only send read_temp once per verification cycle
        if not self._temp_requested:
            self._temp_requested = True
            self.serial.read_temp()
        # Timeout: if no temp response in 5 seconds, reset to idle
        if self._verifying_timeout_id:
            self.root.after_cancel(self._verifying_timeout_id)
        self._verifying_timeout_id = self.root.after(5000, self._on_verify_timeout)

    def _on_verify_timeout(self):
        """Temperature sensor timeout — reset to idle."""
        self._verifying_timeout_id = None
        if self.access_status == "verifying":
            self._log("[超时] 温度传感器无响应，重置")
            self._reset_access_status()

    def _clear_tailgating(self):
        """Clear tailgating flag on delayed exit."""
        if self.tailgating_detected:
            self.tailgating_detected = False
            self._tailgating_frame_count = 0
            self.serial.rgb_off()

    def _clear_tailgating_cooldown(self):
        """Clear tailgating cooldown timer."""
        self._tailgating_cooldown_id = None

    def _try_access(self, person_name):
        """Simulated access — sets a fake temp then goes through normal flow."""
        if self.access_status == "verifying":
            return
        if self.current_temp <= 0:
            self.current_temp = 36.5
        self._start_access(person_name)

    def _access_granted(self, name, role):
        self.access_status = "granted"
        self.lbl_access_icon.configure(text="✅", foreground="#2a2")
        self.lbl_access_text.configure(text="✅ 通行通过")
        self.lbl_person.configure(text=name + " (" + role + ")")
        self.serial.set_servo(90)
        self.serial.set_rgb(0, 255, 0)
        self.door_state = "open"
        self.lbl_door.configure(text="🚪 开启", foreground="#2a2")
        rec = self.record_log.add(name, "", self.current_temp, "pass")
        self._add_record_to_tree(rec)
        self._log("✅ 通行通过: {} 体温{:.1f}C".format(name, self.current_temp))
        self.current_temp = 0.0
        self.last_detected_name = ""
        self._close_id = self.root.after(5000, self._on_close_door_delayed)
        self.root.after(5000, self._reset_access_status)

    def _access_denied(self, name, reason, detail):
        # Log throttling: don't log the same person rejection within 10s
        # Also skip "visitor" noise from motion detection
        if name == "visitor" or name == "Unknown":
            return
        now = time.time()
        last = self._last_reject_time.get(name, 0)
        if now - last < 10:
            return  # Suppress duplicate rejection within 10 seconds
        self._last_reject_time[name] = now

        self.access_status = "denied"
        if reason == "temp_reject":
            self.lbl_access_icon.configure(text="❌", foreground="#d22")
            self.lbl_access_text.configure(text="❌ 体温异常")
            self.lbl_person.configure(text=detail)
            self.serial.set_servo(0)
            self._start_rgb_flash()
        else:
            self.lbl_access_icon.configure(text="❌", foreground="#d22")
            self.lbl_access_text.configure(text="❌ 人脸不匹配")
            self.lbl_person.configure(text=detail)
            self.serial.set_servo(0)
            self._start_rgb_flash()
        self._log("❌ 拒绝: {} - {}".format(name, detail))
        rec = self.record_log.add(name or "Unknown", "", self.current_temp, reason, detail)
        self._add_record_to_tree(rec)
        self.root.after(3000, self._reset_access_status)

    def _reset_access_status(self):
        self.access_status = "idle"
        self._verifying_name = ""
        self._temp_requested = False
        if self._verifying_timeout_id:
            self.root.after_cancel(self._verifying_timeout_id)
            self._verifying_timeout_id = None
        self.lbl_access_icon.configure(text="●", foreground="#999")
        self.lbl_access_text.configure(text="等待中...")
        self.lbl_person.configure(text="")
        if self._flash_id:
            self.root.after_cancel(self._flash_id)
            self._flash_id = None
        self.serial.rgb_off()

    def _on_close_door_delayed(self):
        if self.access_status == "granted":
            self.serial.set_servo(0)
            self.door_state = "closed"
            self.lbl_door.configure(text="🚪 关闭", foreground="#555")
            self._log("🚪 自动关门")
            self.serial.rgb_off()
        self._close_id = None
        self.tailgating_detected = False

    def _start_rgb_flash(self):
        if self._flash_id:
            self.root.after_cancel(self._flash_id)
        self._flash_state = 0
        self._rgb_flash_tick()

    def _rgb_flash_tick(self):
        if self.access_status != "denied":
            self._flash_id = None
            return
        if self._flash_state % 2 == 0:
            self.serial.set_rgb(255, 0, 0)
        else:
            self.serial.rgb_off()
        self._flash_state += 1
        self._flash_id = self.root.after(300, self._rgb_flash_tick)

    def _on_temp(self, temp):
        self.root.after(0, self._on_temp_gui, temp)

    def _on_temp_gui(self, temp):
        self.current_temp = temp
        self.lbl_temp.configure(text="🌡 {:.1f}C".format(temp))
        self._log("体温: {:.1f}C".format(temp))
        if self.access_status == "verifying" and self._verifying_name:
            # Cancel timeout since we got a response
            if self._verifying_timeout_id:
                self.root.after_cancel(self._verifying_timeout_id)
                self._verifying_timeout_id = None
            person = self.face_db.get_by_name(self._verifying_name)
            if temp >= 37.3:
                self._access_denied(self._verifying_name, "temp_reject", "体温异常: {:.1f}C".format(temp))
            elif person:
                self._access_granted(person.name, person.role)
            else:
                self._reset_access_status()

    def _on_distance(self, dist):
        self.root.after(0, self._on_distance_gui, dist)

    def _on_distance_gui(self, dist):
        self.current_distance = dist
        self.lbl_dist.configure(text="📏 {:.0f}cm".format(dist))
        if 0 < dist < 10:
            if self.access_status == "idle":
                self.access_status = "detecting"
                self.lbl_access_icon.configure(text="📷", foreground="#fa0")
                self.lbl_access_text.configure(text="人员靠近，检测中...")
                self._log("距离: {:.0f}cm - 人员靠近，触发检测".format(dist))
        else:
            if self.access_status == "detecting":
                self.access_status = "idle"
                self.lbl_access_icon.configure(text="●", foreground="#999")
                self.lbl_access_text.configure(text="等待中...")

    def _on_tailgating_detected(self):
        """防尾随检测触发"""
        if self.tailgating_detected:
            self._log("[防尾随] 检测到多人靠近，禁止通行")
            self.lbl_access_icon.configure(text="\U0001f6ab", foreground="#d22")
            self.lbl_access_text.configure(text="\u26a0\ufe0f 防尾随警告")
            self.serial.set_rgb(255, 165, 0)


    def _open_user_manager(self):
        """Open user management dialog"""
        from tkinter import ttk, messagebox
        import tkinter as tk
        
        dlg = tk.Toplevel(self.root)
        dlg.title("\u4eba\u5458\u7ba1\u7406")
        dlg.geometry("720x480")
        dlg.transient(self.root)
        dlg.grab_set()
        self.face_db.load()
        
        cols = ("id","name","role","time","photo")
        tree = ttk.Treeview(dlg, columns=cols, show="headings", height=10)
        tree.heading("id", text="ID")
        tree.heading("name", text="\u59d3\u540d")
        tree.heading("role", text="\u89d2\u8272")
        tree.heading("time", text="\u901a\u884c\u65f6\u6bb5")
        tree.heading("photo", text="\u7167\u7247")
        tree.column("id", width=50)
        tree.column("name", width=100)
        tree.column("role", width=80)
        tree.column("time", width=130)
        tree.column("photo", width=60)
        vsb = ttk.Scrollbar(dlg, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=(5,0))
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        def refresh():
            tree.delete(*tree.get_children())
            for p in self.face_db.get_all():
                fp = p.image_path if os.path.exists(p.image_path) else os.path.join(base_dir, "faces", p.name+".jpg")
                ok = os.path.exists(fp)
                pm = chr(10003) if ok else chr(10007)
                rc = "\u7ba1\u7406\u5458" if p.role == "admin" else "\u666e\u901a\u7528\u6237"
                tree.insert("","end", values=(p.person_id, p.name, rc, p.allow_start+"-"+p.allow_end, pm))
        
        refresh()
        
        bf = ttk.Frame(dlg); bf.pack(fill=tk.X, padx=5, pady=5)
        
        def on_add():
            w = tk.Toplevel(dlg); w.title("\u6dfb\u52a0"); w.geometry("300x260"); w.transient(dlg); w.grab_set()
            ttk.Label(w, text="\u59d3\u540d:").grid(row=0,column=0,padx=8,pady=6,sticky="w")
            en = ttk.Entry(w, width=18); en.grid(row=0,column=1,padx=8)
            ttk.Label(w, text="\u89d2\u8272:").grid(row=1,column=0,padx=8,pady=6,sticky="w")
            rv = tk.StringVar(value="user")
            ttk.Radiobutton(w, text="\u666e\u901a\u7528\u6237", variable=rv, value="user").grid(row=1,column=1,sticky="w")
            ttk.Radiobutton(w, text="\u7ba1\u7406\u5458", variable=rv, value="admin").grid(row=2,column=1,sticky="w")
            ttk.Label(w, text="\u8d77\u59cb:").grid(row=3,column=0,padx=8,pady=6,sticky="w")
            es = ttk.Entry(w, width=10); es.insert(0,"00:00"); es.grid(row=3,column=1,sticky="w",padx=8)
            ttk.Label(w, text="\u622a\u6b62:").grid(row=4,column=0,padx=8,pady=6,sticky="w")
            ee = ttk.Entry(w, width=10); ee.insert(0,"23:59"); ee.grid(row=4,column=1,sticky="w",padx=8)
            def do():
                nn = en.get().strip()
                if not nn: messagebox.showwarning("\u63d0\u793a","\u59d3\u540d\u4e0d\u80fd\u4e3a\u7a7a"); return
                if self.face_db.get_by_name(nn): messagebox.showwarning("\u63d0\u793a","\u5df2\u5b58\u5728"); return
                nr = rv.get(); ns = es.get().strip() or "00:00"; ne = ee.get().strip() or "23:59"
                from face_db import PersonInfo
                # Use empty placeholder ID; add_person generates the correct one
                np_ = PersonInfo("000", nn, nr, os.path.join(base_dir,"faces",nn+".jpg"), ns, ne)
                self.face_db.add_person(np_); refresh(); w.destroy()
                self._log("\u6dfb\u52a0: {} ({}) {}-{}".format(nn,nr,ns,ne))
            ttk.Button(w, text="\u786e\u5b9a", command=do).grid(row=5,column=0,pady=10)
            ttk.Button(w, text="\u53d6\u6d88", command=w.destroy).grid(row=5,column=1)
        
        def on_edit():
            sel = tree.selection()
            if not sel: messagebox.showwarning("\u63d0\u793a","\u8bf7\u9009\u62e9"); return
            it = tree.item(sel[0]); vals = it["values"]
            p = self.face_db.get_person(vals[0])
            if not p: return
            w = tk.Toplevel(dlg); w.title("\u7f16\u8f91"); w.geometry("300x260"); w.transient(dlg); w.grab_set()
            ttk.Label(w, text="\u59d3\u540d:").grid(row=0,column=0,padx=8,pady=6,sticky="w")
            en = ttk.Entry(w, width=18); en.insert(0,p.name); en.grid(row=0,column=1,padx=8)
            ttk.Label(w, text="\u89d2\u8272:").grid(row=1,column=0,padx=8,pady=6,sticky="w")
            rv = tk.StringVar(value=p.role)
            ttk.Radiobutton(w, text="\u666e\u901a\u7528\u6237", variable=rv, value="user").grid(row=1,column=1,sticky="w")
            ttk.Radiobutton(w, text="\u7ba1\u7406\u5458", variable=rv, value="admin").grid(row=2,column=1,sticky="w")
            ttk.Label(w, text="\u8d77\u59cb:").grid(row=3,column=0,padx=8,pady=6,sticky="w")
            es = ttk.Entry(w, width=10); es.insert(0,p.allow_start); es.grid(row=3,column=1,sticky="w",padx=8)
            ttk.Label(w, text="\u622a\u6b62:").grid(row=4,column=0,padx=8,pady=6,sticky="w")
            ee = ttk.Entry(w, width=10); ee.insert(0,p.allow_end); ee.grid(row=4,column=1,sticky="w",padx=8)
            def do():
                nn = en.get().strip()
                if not nn: messagebox.showwarning("\u63d0\u793a","\u59d3\u540d\u4e0d\u80fd\u4e3a\u7a7a"); return
                self.face_db.update_person(p.person_id, name=nn, role=rv.get(),
                    allow_start=es.get().strip() or "00:00",
                    allow_end=ee.get().strip() or "23:59")
                refresh(); w.destroy()
                self._log("\u7f16\u8f91: {}->{} {} {}-{}".format(p.name,nn,rv.get(),
                    es.get() or "00:00", ee.get() or "23:59"))
            ttk.Button(w, text="\u786e\u5b9a", command=do).grid(row=5,column=0,pady=10)
            ttk.Button(w, text="\u53d6\u6d88", command=w.destroy).grid(row=5,column=1)
        
        def on_del():
            sel = tree.selection()
            if not sel: messagebox.showwarning("\u63d0\u793a","\u8bf7\u9009\u62e9"); return
            it = tree.item(sel[0]); vals = it["values"]
            if messagebox.askyesno("\u786e\u8ba4","\u786e\u5b9a\u5220\u9664 {} (ID:{})?".format(vals[1],vals[0])):
                self.face_db.remove_person(vals[0]); refresh()
                self._log("\u5220\u9664: {}".format(vals[1]))
        
        ttk.Button(bf, text="\u2795 \u6dfb\u52a0", command=on_add, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="\u270f \u7f16\u8f91", command=on_edit, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="\u274c \u5220\u9664", command=on_del, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="\u5173\u95ed", command=dlg.destroy).pack(side=tk.RIGHT, padx=2)

    def _launch_enroll(self):
        """Launch face_enroll.py as subprocess"""
        import subprocess
        script_dir = os.path.dirname(os.path.abspath(__file__))
        ep = os.path.join(script_dir, "face_enroll.py")
        self._log("[人脸录入] 启动录入工具...")
        try:
            subprocess.Popen([sys.executable or "python", ep], cwd=script_dir)
        except Exception as ex:
            self._log("[人脸录入] 启动失败: {}".format(ex))

    def _on_serial_line(self, line):
        self.root.after(0, self._on_serial_line_gui, line)

    def _on_serial_line_gui(self, line):
        self._log("STM32: " + line)

    def _on_tamper(self, state):
        self.root.after(0, self._on_tamper_gui, state)

    def _on_tamper_gui(self, state):
        if state == 1:
            self.tamper_alarm = True
            self.lbl_tamper.configure(text="🚨 防拆报警!", foreground="#d22")
            self._log("[防拆] 设备被拆卸! 持续报警中")
        else:
            self.tamper_alarm = False
            self.lbl_tamper.configure(text="🔓 正常", foreground="#2a2")
            self._log("[防拆] 报警已解除")

    def _on_alarm_reset(self):
        self.serial.alarm_reset()
        self._log("[防拆] 发送解除报警指令")

    def _on_mask_toggle(self):
        self._mask_enabled = self.var_mask_enable.get()
        state = "开启" if self._mask_enabled else "关闭"
        self._log("[口罩检测] 已{}".format(state))

    def _on_remote_door_open(self):
        self.serial.door_open()
        self.door_state = "open"
        self.lbl_door.configure(text="🚪 远程开启", foreground="#2a2")
        self._log("[远程] 管理员远程开门")

    def _on_remote_door_close(self):
        self.serial.door_close()
        self.door_state = "closed"
        self.lbl_door.configure(text="🚪 关闭", foreground="#555")
        self._log("[远程] 管理员远程关门")

    def _on_door_open(self):
        self.serial.door_open()
        self.door_state = "open"
        self.lbl_door.configure(text="🚪 开启", foreground="#2a2")
        self._log("手动开门")

    def _on_door_close(self):
        self.serial.door_close()
        self.door_state = "closed"
        self.lbl_door.configure(text="🚪 关闭", foreground="#555")
        self._log("手动关门")

    def _on_export(self):
        path = self.record_log.export_csv()
        if path:
            messagebox.showinfo("导出成功", "记录已导出至:\n" + os.path.abspath(path))

    def _simulate_access(self, passed):
        self._log('模拟: %s' % ('通过' if passed else '拒绝'))
        if passed:
            if self.current_temp <= 0:
                self.current_temp = 36.5
            first_person = self.face_db.get_all()[0].name if self.face_db.get_all() else 'Unknown'
            self._try_access(first_person)
        else:
            self._access_denied('访客', 'face_reject', '模拟拒绝')

    def _add_record_to_tree(self, rec):
        self.tree.insert('', 0, values=(
            rec.timestamp, rec.person_name,
            "{:.1f}".format(rec.temperature) if rec.temperature > 0 else "--",
            rec.result_text(), rec.detail))

    def _log(self, msg):
        if self.log_text is None:
            print('[LOG]', msg)
            return
        try:
            self.log_text.configure(state=tk.NORMAL)
            ts = datetime.datetime.now().strftime('%H:%M:%S')
            self.log_text.insert(tk.END, '[{}] {}\n'.format(ts, msg))
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)
        except Exception:
            pass

    def _update_timer(self):
        if self._processing_frame:
            self.root.after(50, self._update_timer)
            return
        self._processing_frame = True
        try:
            self._process_frame()
        finally:
            self._processing_frame = False
        self.root.after(50, self._update_timer)

    def _on_close(self):
        if self._flash_id:
            self.root.after_cancel(self._flash_id)
        if self._close_id:
            self.root.after_cancel(self._close_id)
        if self._poll_id:
            self.root.after_cancel(self._poll_id)
        self.stop_camera()
        self.serial.disconnect()
        self.root.destroy()

    def run(self):
        self.start_camera()
        self.root.mainloop()
