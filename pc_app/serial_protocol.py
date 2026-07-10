import serial
import serial.tools.list_ports as list_ports
import threading
import time
import re


class SerialProtocol:
    """STM32 serial protocol (same calling convention as 7-5 uarttest).
    
    PC -> STM32: 8-byte frames (0x55 CMD DATA[5] 0xBB)
    STM32 -> PC: Text lines via printf
    """
    
    FRAME_HEADER = 0x55
    FRAME_TAIL   = 0xBB
    
    CMD_READ_TEMP  = 0x00
    CMD_READ_DIST  = 0x01  # HC-SR04 (or READ_LIGHT in original FW)
    CMD_SET_RGB    = 0x02
    CMD_SET_SERVO  = 0x03
    CMD_RGB_OFF    = 0x04
    CMD_TAMPER_RESET = 0x06
    CMD_QUERY_TAMPER  = 0x07
    
    def __init__(self):
        self.ser = None
        self._rx_thread = None
        self._running = False
        self._buf = ""
        self.on_line = None
        self.on_temp = None
        self.on_distance = None
        self.on_tamper = None
   
    @staticmethod
    def list_ports():
        return list(list_ports.comports())
    
    def connect(self, port, baud=115200, timeout=0.5):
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
            self.ser.close()
        self.ser = None
    
    @property
    def is_connected(self):
        return self.ser is not None and self.ser.is_open
    
    # --- Send (matches original my_uart.hex_send) ---
    
    def send(self, cmd, data=None):
        """Send an 8-byte command frame (same format as 7-5 send_frame)."""
        if not self.is_connected:
            return
        if data is None:
            data = [0] * 5
        elif len(data) < 5:
            data = list(data) + [0] * (5 - len(data))
        frame = bytes([0x55, cmd] + data[:5] + [0xBB])
        try:
            self.ser.write(frame)
        except Exception as e:
            print(f'[Serial] send error: {e}')
    
    def read_temp(self):
        self.send(self.CMD_READ_TEMP)
    
    def read_distance(self):
        self.send(self.CMD_READ_DIST)
    
    def set_rgb(self, r, g, b):
        self.send(self.CMD_SET_RGB, [r, g, b, 0, 0])
    
    def set_servo(self, angle):
        self.send(self.CMD_SET_SERVO, [max(0, min(90, angle)), 0, 0, 0, 0])
    
    def rgb_off(self):
        self.send(self.CMD_RGB_OFF)
    
    def alarm_reset(self):
        """Reset tamper alarm on STM32."""
        self.send(self.CMD_TAMPER_RESET)
    
    def query_tamper(self):
        """Query tamper switch status."""
        self.send(self.CMD_QUERY_TAMPER)
    
    def door_open(self):
        self.set_servo(90)
    
    def door_close(self):
        self.set_servo(0)
    
    # --- Receive (background thread) ---
    
    def _rx_loop(self):
        while self._running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    data = self.ser.read(self.ser.in_waiting)
                    self._buf += data.decode('utf-8', errors='replace')
                    while '\n' in self._buf:
                        line, self._buf = self._buf.split('\n', 1)
                        line = line.strip('\r').strip()
                        if line:
                            self._parse(line)
                else:
                    time.sleep(0.01)
            except Exception as e:
                if self._running:
                    print(f'[Serial] rx: {e}')
                break
    
    _PARSERS = [
        (r'^TEMP:\s*([\d\.\-]+)', 'on_temp'),
        (r'^T[:\s]*([\d\.\-]+)',   'on_temp'),
        (r'^D2[:\s]*([\d\.\-]+)',  'on_distance'),
        (r'^D[:\s]*([\d\.\-]+)',   'on_distance'),
        (r'^TAMPER:\s*(\d)',       'on_tamper'),
    ]
    
    def _parse(self, line):
        if self.on_line:
            self.on_line(line)
        for pat, attr in self._PARSERS:
            m = re.match(pat, line, re.IGNORECASE)
            if m:
                cb = getattr(self, attr, None)
                if cb:
                    try:
                        cb(float(m.group(1)))
                    except ValueError:
                        cb(m.group(1))
                break
