# get_movie_with_imu.py (提案する新しいファイル名)

from traceback import print_tb
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import glob
import os
import threading  # ★マルチスレッディングのために追加
import socket     # ★データ受信のために追加
import csv        # ★CSV保存のために追加
import struct     # ★バイナリデータ解釈のために追加
from datetime import datetime # ★タイムスタンプのために追加

# ▼▼▼▼▼ ここからが修正後のIMUデータ収集関数 ▼▼▼▼▼
def collect_imu_data(stop_event, tester_id, condition):
    """
    M5stickCplusからUDPで送信される36バイトのバイナリIMUデータを受信し、
    9つのfloat値に解釈してCSVファイルにタイムスタンプと共に保存する。
    stop_eventがセットされるまで実行を続ける。
    """
    UDP_PORT = 1234
    SAVE_DIR = "imu_data" # IMUデータ保存用ディレクトリ
    if not os.path.exists(SAVE_DIR):
        os.makedirs(SAVE_DIR)

    timestamp_file = datetime.now().strftime('%Y%m%d_%H%M%S')
    SAVE_FILE = os.path.join(SAVE_DIR, f"NFD_IMU_{tester_id}_{condition}_{timestamp_file}.csv")

    # --- バイナリデータ解釈のための設定 ---
    # M5StickC側で送信されるデータ形式 (9つのfloat値) に対応
    # 9 * 4バイト = 36バイト
    EXPECTED_PACKET_SIZE = 36
    # < はリトルエンディアン(多くのマイコンで標準), f はfloat型。9つ連続していることを示す。
    STRUCT_FORMAT = '<fffffffff'

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # タイムアウトを設定し、stop_eventを定期的にチェックできるようにする
    sock.settimeout(1.0)
    sock.bind(("", UDP_PORT))
    print(f"IMUデータの待受を開始しました (Port: {UDP_PORT})")
    print(f"IMUデータを {SAVE_FILE} に保存します。")

    try:
        with open(SAVE_FILE, mode='w', newline='') as file:
            writer = csv.writer(file)
            # 新しいデータ形式に合わせたヘッダーを書き込む
            header = [
                "Timestamp",
                "AccX", "AccY", "AccZ",
                "GyroX", "GyroY", "GyroZ",
                "Pitch", "Roll", "Yaw"
            ]
            writer.writerow(header)

            # メインスレッドから停止信号が来るまでループ
            while not stop_event.is_set():
                try:
                    data, _ = sock.recvfrom(1024) # バッファサイズは余裕をもって

                    # 受信したデータのサイズが期待通り(36バイト)か確認
                    if len(data) == EXPECTED_PACKET_SIZE:
                        # 高精度なタイムスタンプを取得
                        timestamp_data = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')

                        # struct.unpackを使い、バイナリデータを9つのfloat値に変換
                        unpacked_data = struct.unpack(STRUCT_FORMAT, data)
                        
                        # タイムスタンプと9軸データをリストにまとめ、CSVに書き込む
                        writer.writerow([timestamp_data] + list(unpacked_data))
                    else:
                        print(f"期待しないサイズのデータを受信しました: {len(data)} bytes")

                except socket.timeout:
                    # タイムアウトはエラーではない。ループを継続して停止信号を再チェック
                    continue
                except Exception as e:
                    print(f"IMUデータ受信中にエラーが発生しました: {e}")
                    break
    finally:
        sock.close()
        print("IMUデータの収集を停止しました。")

# ▲▲▲▲▲ ここまでが修正後のIMUデータ収集関数 ▲▲▲▲▲


##修正箇所##
def print_camera_information(cam):
    info = cam.get_camera_information()
    config = info.camera_configuration
    print("")
    print("Resolution: {0}, {1}.".format(round(config.resolution.width, 2), config.resolution.height))
    print("Camera FPS: {0}.".format(config.fps))
    print("Firmware: {0}.".format(config.firmware_version))
    print("Serial number: {0}.\n".format(info.serial_number))
##ここまで#######

if __name__ == "__main__":
    init = sl.InitParameters()
    init.camera_resolution=sl.RESOLUTION.VGA
    init.camera_fps=15
    init.depth_mode=sl.DEPTH_MODE.ULTRA
    init.coordinate_units=sl.UNIT.METER
    init.coordinate_system=sl.COORDINATE_SYSTEM.RIGHT_HANDED_Y_UP

    cam = sl.Camera()
    if not cam.is_opened():
        pass
    status = cam.open(init)
    if status != sl.ERROR_CODE.SUCCESS:
        print(repr(status))
        exit()

    calib_params = cam.get_camera_information().camera_configuration.calibration_parameters
    fx, fy, cx, cy = calib_params.left_cam.fx, calib_params.left_cam.fy, calib_params.left_cam.cx, calib_params.left_cam.cy
    distortion = calib_params.left_cam.disto
    res = cam.get_camera_information().camera_configuration.resolution

    fovx = 2 * math.atan(res.width / (2 * fx))
    fovy = 2 * math.atan(res.height / (2 * fy))

    frames = []
    point_clouds = []

    for name in glob.glob('NFD_?_?_RTLX.csv'):
        print(name)

    testerid = "null"
    while type(testerid) != int:
        try:
            testerid = input('被験者IDを入力してください >>> ')
            testerid = int(testerid)
        except ValueError:
            pass

    condition = "A"
    while True:
        condition = input('実験条件を入力してください >>> ')
        condition = str(condition).lower()
        if condition in ['r', 'p', 'u']:
            if not os.path.exists(f'NFD_{testerid}_{condition}_KEY.csv'):
                break
            else:
                print('既にデータが存在します')

    delay_sec = 0.0
    while type(delay_sec) != float:
        try:
            delay_sec_input = input('Please enter Additional Delay [sec] (default: 0.0) >>> ')
            delay_sec = 0.0 if delay_sec_input == '' else float(delay_sec_input)
        except ValueError:
            pass
            
    # ★★★★★ IMUデータ収集スレッドの準備と開始 ★★★★★
    stop_imu_event = threading.Event()
    imu_thread = threading.Thread(
        target=collect_imu_data,
        args=(stop_imu_event, testerid, condition) # 引数として停止イベント、ID、条件を渡す
    )
    imu_thread.start() # スレッドを開始

    video_dir = "recorded_videos"
    if not os.path.exists(video_dir):
        os.makedirs(video_dir, exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    video_filename = os.path.join(video_dir, f"NFD_RGB_{testerid}_{condition}_{timestamp}.avi")
    
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out_video = cv2.VideoWriter(video_filename, fourcc, init.camera_fps, (res.width, res.height))
    
    if not out_video.isOpened():
        print(f"エラー: 動画ファイル {video_filename} を開けませんでした。")
    else:
        print(f"RGB映像を {video_filename} に保存します。")

    start_time = time.time()
    camera_model = cam.get_camera_information().camera_model
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, camera_model, fx, fy, cx, cy, distortion, res, testerid, delay_sec, condition)
    point_cloud = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
    runtime = sl.RuntimeParameters()
    mat = sl.Mat()

    try:
        while(viewer.is_available()):
            err = cam.grab(runtime)
            if err == sl.ERROR_CODE.SUCCESS:
                cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA, sl.MEM.CPU, res)
                point_cloud_temp = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
                point_cloud_temp.clone(point_cloud)
                point_clouds.append(point_cloud_temp)

                cam.retrieve_image(mat, sl.VIEW.LEFT, sl.MEM.CPU, res)
                
                if out_video.isOpened():
                    frame_bgra = mat.get_data()
                    frame_bgr_for_video = cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2BGR)
                    out_video.write(frame_bgr_for_video)

                frame_for_display_data = mat.get_data()
                frame_for_display_resized = cv2.resize(frame_for_display_data, (res.width, res.height))
                frame_for_display_rgb = cv2.cvtColor(frame_for_display_resized, cv2.COLOR_BGRA2RGB)
                frames.append(frame_for_display_rgb)

                if time.time() - start_time > delay_sec:
                    if point_clouds:
                        viewer.updateData(point_clouds.pop(0))
                    if frames:
                        viewer.updateImg(frames.pop(0))

    finally:
        # ★★★★★ 終了処理: スレッドの停止を待つ ★★★★★
        print("プログラムを終了します。各処理を停止中...")
        stop_imu_event.set()  # IMU収集スレッドに停止信号を送信
        imu_thread.join()     # IMU収集スレッドが完全に終了するのを待つ

        if 'out_video' in locals() and out_video.isOpened():
            out_video.release()
            print(f"動画ファイル {video_filename} の保存を完了しました。")
        
        if cam.is_opened():
            cam.close()
        
        print("すべての処理が完了しました。")