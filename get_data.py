import socket
import csv
from datetime import datetime

UDP_PORT = 1234
SAVE_FILE = f"imu_all_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("", UDP_PORT))
print(f"Listening on port {UDP_PORT}")
print(f"Saving to {SAVE_FILE}")

# ファイルを開いて書き込み開始
with open(SAVE_FILE, mode='w', newline='') as file:
    writer = csv.writer(file)
    writer.writerow(["Type", "Value1", "Value2", "Value3"])

    try:
        while True:
            data, _ = sock.recvfrom(1024)
            line = data.decode().strip()

            parts = line.split(",")
            if len(parts) == 4:
                writer.writerow(parts)
                print(parts)
            else:
                print("Invalid format:", line)

    except KeyboardInterrupt:
        print("Stopped.")
