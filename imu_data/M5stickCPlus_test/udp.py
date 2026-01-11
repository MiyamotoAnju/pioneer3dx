import socket
import struct
import threading
from collections import deque
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# --- UDP設定 ---
HOST = '0.0.0.0'
PORT = 1234
# M5StickCは9つのfloat(36バイト)を送信するが、使用するのは最初の3つ
EXPECTED_BYTES = 36 

# --- グラフ設定 ---
# ★★★ M5StickC側のコードに合わせてサンプリング周波数を変更 ★★★
SAMPLING_FREQUENCY = 2000  # M5StickCのサンプリング周波数 (Hz)
DISPLAY_SECONDS = 5      # グラフに表示したい秒数
# サンプリング周波数 x 表示したい秒数
MAX_DATA_POINTS = SAMPLING_FREQUENCY * DISPLAY_SECONDS

# --- 共有データ ---
# 3つのデータストリーム（AccX, Y, Z）用のdeque
data_deques = [deque(maxlen=MAX_DATA_POINTS) for _ in range(3)]
# スレッド間でデータを安全にやり取りするためのロック
data_lock = threading.Lock()
# UDPリスナースレッドを制御するためのフラグ
stop_thread = False

def udp_listener():
    """UDPデータを受信し、共有データ（deque）を更新する関数（スレッドで実行）"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))
    print(f"UDP listener started on port {PORT}...")

    while not stop_thread:
        try:
            data, addr = sock.recvfrom(1024)
            if len(data) == EXPECTED_BYTES:
                # データを9つのfloatとしてアンパック
                unpacked_data = struct.unpack('<9f', data)
                
                # 最初の3つのデータ（加速度）のみを使用
                acc_x = unpacked_data[0] * 9.80665 # G から m/s^2 に変換
                acc_y = unpacked_data[1] * 9.80665
                acc_z = unpacked_data[2] * 9.80665
                
                acc_data = [acc_x, acc_y, acc_z]

                with data_lock:
                    for i in range(3):
                        data_deques[i].append(acc_data[i])
        except Exception as e:
            print(f"Error in UDP listener: {e}")
            break
    
    sock.close()
    print("UDP listener stopped.")

# --- グラフの初期設定 ---
fig, ax1 = plt.subplots(1, 1, figsize=(12, 6))
fig.suptitle('Real-time Accelerometer Data from M5StickC Plus')

# 線の色とラベルを定義
colors = ['#E74C3C', '#2ECC71', '#3498DB'] # Red, Green, Blue
labels = ['AccX', 'AccY', 'AccZ']

# プロットの線を作成（色を指定）
lines = [ax1.plot([], [], label=label, color=color)[0] for label, color in zip(labels, colors)]

# プロットの設定
ax1.set_title('Accelerometer')
ax1.legend(loc='upper left')
ax1.grid(True)
ax1.set_xlabel('Time (s)')
ax1.set_ylabel('Acceleration (m/s^2)')

# Y軸の範囲を固定
ax1.set_ylim(-20, 20)
# X軸の範囲を0秒から指定した秒数に固定
ax1.set_xlim(0, DISPLAY_SECONDS)

def update_plot(frame):
    """グラフを更新する関数"""
    with data_lock:
        num_points = len(data_deques[0])
        # X軸データを実際の時間（秒）に変換
        x_data = [i / SAMPLING_FREQUENCY for i in range(num_points)]
        
        # 各線のY軸データを更新
        for i, line in enumerate(lines):
            line.set_data(x_data, list(data_deques[i]))
            
    return lines

# --- メイン処理 ---
if __name__ == '__main__':
    # UDPリスナースレッドを開始
    listener_thread = threading.Thread(target=udp_listener)
    listener_thread.daemon = True
    listener_thread.start()

    # Matplotlibのアニメーションを開始
    ani = animation.FuncAnimation(fig, update_plot, blit=True, interval=50)

    try:
        plt.tight_layout(rect=[0, 0.03, 1, 0.95])
        plt.show()
    finally:
        # プロットウィンドウが閉じられたらスレッドを停止
        stop_thread = True
        listener_thread.join(timeout=1) # スレッドが終了するのを待つ
        print("Application finished.")

