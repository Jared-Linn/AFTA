from my_uart import my_uart
import time


def send_frame(uart, cmd, data=None):
    if data is None:
        data = [0] * 5
    elif len(data) < 5:
        data = data + [0] * (5 - len(data))
    frame = [0x55, cmd] + data[:5] + [0xBB]
    uart.hex_send(frame)
    time.sleep(0.3)
    resp = uart.ser.read_all()
    if resp:
        text = resp.decode("utf-8", errors="ignore").strip()
        print(f"  << {text}")
    else:
        print("  << (no response)")


def main():
    uart = my_uart(baud=115200, timeout=3, port_index=0)

    print("STM32 Multi-Sensor Tool")
    print("=" * 50)
    print("Commands:")
    print("  t          - Read temperature")
    print("  l          - Read light")
    print("  r R G B    - Set RGB color (0-255)")
    print("  s ANG      - Set servo angle (0~90)")
    print("  off        - Turn off RGB")
    print("  auto       - Auto read temp+light every 2s")
    print("  q          - Quit")
    print("=" * 50)

    while True:
        try:
            inp = input("> ").strip().split()
        except (EOFError, KeyboardInterrupt):
            break

        if not inp:
            continue

        c = inp[0].lower()

        if c == "q":
            break

        elif c == "t":
            print("  >> Reading temperature...")
            send_frame(uart, 0x00)

        elif c == "l":
            print("  >> Reading light...")
            send_frame(uart, 0x01)

        elif c == "r" and len(inp) >= 4:
            r = max(0, min(255, int(inp[1])))
            g = max(0, min(255, int(inp[2])))
            b = max(0, min(255, int(inp[3])))
            print(f"  >> Setting RGB ({r},{g},{b})...")
            send_frame(uart, 0x02, [r, g, b])

        elif c == "s" and len(inp) >= 2:
            ang = max(0, min(90, int(inp[1])))
            print(f"  >> Setting servo {ang} deg...")
            send_frame(uart, 0x03, [ang])

        elif c == "off":
            print("  >> Turning off RGB...")
            send_frame(uart, 0x04)

        elif c == "auto":
            print("  >> Auto read (Ctrl+C to stop)...")
            try:
                while True:
                    send_frame(uart, 0x00)
                    time.sleep(0.9)
                    send_frame(uart, 0x01)
                    time.sleep(0.9)
            except KeyboardInterrupt:
                print("\n   Stopped")
                continue

        else:
            print("  Unknown. Try: t l r R G B s ANG off auto q")


if __name__ == "__main__":
    main()
