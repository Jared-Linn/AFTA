import serial
import serial.tools.list_ports as list_ports
import threading
import time
import re


class SerialProtocol:
    """Extended serial protocol for STM32 communication.
    
    PC → STM32: 8-byte binary frames  (0x55 CMD DATA[5] 0xBB)
    STM32 → PC: Text lines via printf  (e.g. "TEMP:36.5\r\n")
    """
    
    FRAME_HEADER = 0x55
    FRAME_TAIL   = 0xBB
    FRAME_LEN    = 8
    
    # Commands (PC → STM32)
    CMD_READ_TEMP     = 0x00
    CMD_READ_LIGHT    = 0x01
    CMD_SET_RGB       = 0x02
    CMD_SET_SERVO     = 0x03
    CMD_RGB_OFF       = 0x04
    CMD_READ_DIST     = 0x05
    CMD_ACCESS_RESULT = 0x06
    CMD_DOOR_OPEN     = 0x07
    CMD_DOOR_CLOSE    = 0x08
    CMD_REQ_RECORDS   = 0x09
    
    def __init__(self):
        self.ser = None
        self._running = False
        self._rx_thread = None
        self._text_buffer = ""
        self.on_line = None
        self.on_temp = None
        self.on_distance = None
        self.on_door = None
    
    @staticmethod
    def list_ports():
        return list(list_ports.comports())
    
    def connect(self, port, baud=115200, timeout=1):
        if self.ser and self.ser.is_open:
            self.disconnect()
        self.ser = serial.Serial(port=port, baudrate=baud, timeout=timeout)
        time.sleep(0.5)
        self.ser.reset_input_buffer()
        self._running = True
        self._rx_thread = threading.Thread(target=self._rx_loop, daemon=True)
        self._rx_thread.start()
        return True
    
    def disconnect(self):
        self._running = False
        if self._rx_thread:
            self._rx_thread.join(timeout=2)
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except:
                pass
        self.ser = None
    
    @property
    def is_connected(self):
        return self.ser is not None and self.ser.is_open
    
    def send_frame(self, cmd, data=None):
        if not self.is_connected:
            return
        if data is None:
            data = [0] * 5
        elif len(data) < 5:
            data = list(data) + [0] * (5 - len(data))
        frame = bytes([self.FRAME_HEADER, cmd] + data[:5] + [self.FRAME_TAIL])
        try:
            self.ser.write(frame)
        except Exception as e:
            print(f"[Serial] send error: {e}")
    
    def read_temp(self):
        self.send_frame(self.CMD_READ_TEMP)
    
    def read_distance(self):
        self.send_frame(self.CMD_READ_DIST)
    
    def send_access_result(self, result, temp_c=None):
        temp_raw = 0
        if temp_c is not None:
            temp_raw = max(0, min(65535, int(temp_c * 10)))
        temp_h = (temp_raw >> 8) & 0xFF
        temp_l = temp_raw & 0xFF
        self.send_frame(self.CMD_ACCESS_RESULT, [result, temp_h, temp_l, 0, 0])
    
    def door_open(self):
        self.send_frame(self.CMD_DOOR_OPEN)
    
    def door_close(self):
        self.send_frame(self.CMD_DOOR_CLOSE)
    
    def set_rgb(self, r, g, b):
        self.send_frame(self.CMD_SET_RGB, [r, g, b, 0, 0])
    
    def set_servo(self, angle):
        self.send_frame(self.CMD_SET_SERVO, [max(0, min(90, angle)), 0, 0, 0, 0])
    
    def request_records(self):
        self.send_frame(self.CMD_REQ_RECORDS)
    
    def _rx_loop(self):
        while self._running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    data = self.ser.read(self.ser.in_waiting)
                    text = data.decode('utf-8', errors='replace')
                    self._text_buffer += text
                    while '\n' in self._text_buffer:
                        line, self._text_buffer = \
                            self._text_buffer.split('\n', 1)
                        line = line.strip('\r').strip()
                        if line:
                            self._parse_line(line)
                else:
                    time.sleep(0.01)
            except Exception as e:
                if self._running:
                    print(f"[Serial] rx error: {e}")
                break
    
    _LINE_PATTERNS = [
        (r'^TEMP:\s*([\d\.\-]+)',      'on_temp'),
        (r'^T[:\s]*([\d\.\-]+)',        'on_temp'),
        (r'^TRIG:\s*([\d\.\-]+)',       'on_distance'),
        (r'^DIST:\s*([\d\.\-]+)',       'on_distance'),
        (r'^DOOR:\s*(\w+)',             'on_door'),
        (r'^SERVO:\s*(\d+)',            None),
        (r'^RGB:\s*(\w+)',              None),
        (r'^L[:\s]*(\d+)',              None),
        (r'^ERR:\s*(.+)',               None),
    ]
    
    def _parse_line(self, line):
        if self.on_line:
            self.on_line(line)
        for pattern, attr in self._LINE_PATTERNS:
            m = re.match(pattern, line, re.IGNORECASE)
            if m:
                cb = getattr(self, attr, None)
                if cb:
                    try:
                        cb(float(m.group(1)))
                    except ValueError:
                        cb(m.group(1))
                break
