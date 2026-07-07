import serial
import serial.tools.list_ports as get_prot
import json


class my_uart():
    def __init__(self, baud, timeout, port_index=0):
        """
        baud        : 波特率
        timeout     : 超时时间
        port_index  : 第几个串口(默认第0个)
        """
        self.port = self._find_port(port_index)

        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=baud,
                timeout=timeout
            )
            print(f"串口连接成功 COM:{self.port}")
        except Exception as e:
            print("串口连接失败")
            print(e)

    def _find_port(self, index=0):
        """根据下标获取串口"""

        ports = list(get_prot.comports())

        if len(ports) == 0:
            raise Exception("未找到任何串口")

        if index < 0 or index >= len(ports):
            raise IndexError(
                f"串口下标越界，共找到{len(ports)}个串口，你选择的是{index}"
            )

        print("当前可用串口：")
        for i, port in enumerate(ports):
            print(f"[{i}] {port.device}  {port.description}")

        return ports[index].device

    # =====================================================
    # HEX读取
    # =====================================================
    def hex_read(self, size=1, print_hex=True):
        """
        读取指定长度HEX数据

        参数:
            size : 一次读取多少字节
            print_hex : 是否打印

        返回:
            bytes
        """
        data = self.ser.read(size)
        print(data)
        if data and print_hex:
            print("RX:", " ".join(f"{b:02X}" for b in data))

        return data

    # =====================================================
    # HEX发送
    # =====================================================
    def hex_send(self, data):
        """
        支持三种发送方式：

        1.
        b'\\x01\\x02'

        2.
        [0x01,0x02,0x03]

        3.
        "01 02 03 AA FF"
        """

        if isinstance(data, str):
            # 字符串HEX
            send_data = bytes.fromhex(data)

        elif isinstance(data, list):
            # HEX数组
            send_data = bytes(data)

        elif isinstance(data, bytes):
            # bytes
            send_data = data

        else:
            raise TypeError("hex_send只支持 str/list/bytes")

        self.ser.write(send_data)

        print("TX:", " ".join(f"{b:02X}" for b in send_data))

    # =====================================================
    # JSON读取
    # =====================================================
    def json_read(self):
        buff = ""
        count = 0

        while True:
            data = self.ser.read(1)

            if not data:
                continue

            text = data.decode(errors="ignore")

            for ch in text:

                if ch == "{":
                    count += 1

                if count > 0:
                    buff += ch

                if ch == "}" and count > 0:
                    count -= 1

                    if count == 0 and buff.strip():
                        try:
                            return json.loads(buff)
                        except json.JSONDecodeError:
                            pass
                        finally:
                            buff = ""

    # =====================================================
    # JSON发送
    # =====================================================
    def json_send(self, data):
        """
        JSON发送（内部调用hex_send）
        """

        json_str = json.dumps(
            data,
            ensure_ascii=False,
            separators=(",", ":")
        )

        self.hex_send(json_str.encode("utf-8"))