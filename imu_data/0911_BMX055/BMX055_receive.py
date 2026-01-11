import socket
import csv
from datetime import datetime

# --- 設定 ---
UDP_IP = "192.168.11.5" # 受信するPCのIPアドレス (0.0.0.0は全てのIPアドレスから受信)
UDP_PORT = 12345      # M5StickCで設定したポート番号と同じにする

# --- ソケットの準備 ---
sock = socket.socket(socket.AF_INET, # Internet
                     socket.SOCK_DGRAM) # UDP
sock.bind((UDP_IP, UDP_PORT))
sock.settimeout(10.0) # 10秒間データが来なければタイムアウト

# --- CSVファイルの準備 ---
# 現在時刻からファイル名を生成 (例: sensor_data_20250911_162000.csv)
filename = f"sensor_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
csv_file = open(filename, 'w', newline='', encoding='utf-8')
csv_writer = csv.writer(csv_file)

# CSVヘッダーを書き込み
header = [
    'timestamp_ms',
    'accel_x_g', 'accel_y_g', 'accel_z_g',
    'gyro_x_dps', 'gyro_y_dps', 'gyro_z_dps',
    'mag_x_uT', 'mag_y_uT', 'mag_z_uT'
]
csv_writer.writerow(header)

print(f"[*] Listening for data on port {UDP_PORT}...")
print(f"[*] Saving data to {filename}")
print("[*] Press Ctrl+C to stop.")

try:
    while True:
        try:
            # データを受信 (バッファサイズ1024)
            data, addr = sock.recvfrom(1024) 
            
            # 受信したデータをデコードして文字列にする
            line = data.decode('utf-8').strip()
            
            # カンマで分割してリストにする
            values = line.split(',')
            
            # データが10個あることを確認 (タイムスタンプ + 9軸)
            if len(values) == 10:
                # ターミナルに表示 (最初の50件のみ)
                if csv_file.tell() < 5000: # Rough check for first few lines
                    print(f"Received: {line}")
                
                # CSVファイルに書き込み
                csv_writer.writerow(values)
            else:
                print(f"Warn: Received malformed packet with {len(values)} items.")

        except socket.timeout:
            print("\n[!] Socket timed out. No data received for 10 seconds.")
            print("[!] Please check M5StickC connection and Wi-Fi.")
            break
        except Exception as e:
            print(f"\n[!] An error occurred: {e}")
            break

except KeyboardInterrupt:
    print("\n[*] Measurement stopped by user.")

finally:
    # --- 終了処理 ---
    print(f"[*] Closing file and socket.")
    csv_file.close()
    sock.close()
    print(f"[*] Data saved successfully to {filename}")
