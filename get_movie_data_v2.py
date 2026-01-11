# get_movie_data_modified.py
# ZEDカメラの映像とM5StickC+の3軸加速度データを同期して記録するスクリプト

from traceback import print_tb
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import glob
import os
import threading
import socket
import csv
import struct
from datetime import datetime

def collect_accel_data(stop_event, tester_id, condition):
    """
    M5StickCPlusからUDPで送信されるIMUデータを受信し、
    3軸加速度データのみを抽出してCSVファイルにタイムスタンプと共に保存する。
    stop_eventがセットされるまで実行を続ける。
    """
    UDP_PORT = 1234
    SAVE_DIR = "imu_data"
    if not os.path.exists(SAVE_DIR):
        os.makedirs(SAVE_DIR)

    timestamp_file = datetime.now().strftime('%Y%m%d_%H%M%S')
    SAVE_FILE = os.path.join(SAVE_DIR, f"NFD_ACCEL_{tester_id}_{condition}_{timestamp_file}.csv")

    # --- データ受信設定 ---
    # ご提示のM5StickC+コードはImuDataPacket構造体(float * 9 = 36バイト)を送信します。
    EXPECTED_PACKET_SIZE = 36
    # < はリトルエンディアン, f はfloat型。9つ連続していることを示す。
    STRUCT_FORMAT = '<fffffffff'

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # タイムアウトを設定し、stop_eventを定期的にチェックできるようにする
    sock.settimeout(1.0)
    sock.bind(("", UDP_PORT))
    print(f"加速度データの待受を開始しました (Port: {UDP_PORT})")
    print(f"加速度データを {SAVE_FILE} に保存します。")

    try:
        with open(SAVE_FILE, mode='w', newline='') as file:
            writer = csv.writer(file)
            # ヘッダーを3軸加速度のみに設定
            header = ["Timestamp", "AccX", "AccY", "AccZ"]
            writer.writerow(header)

            # メインスレッドから停止信号が来るまでループ
            while not stop_event.is_set():
                try:
                    data, _ = sock.recvfrom(1024)

                    if len(data) == EXPECTED_PACKET_SIZE:
                        # 高精度なPC側タイムスタンプを取得
                        timestamp_data = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')

                        # バイナリデータを9つのfloat値に変換
                        unpacked_data = struct.unpack(STRUCT_FORMAT, data)
                        
                        # 3軸加速度データ(先頭の3つの値)のみを抽出
                        accel_values = unpacked_data[:3]
                        
                        # タイムスタンプと3軸加速度データをCSVに書き込む
                        writer.writerow([timestamp_data] + list(accel_values))
                    else:
                        print(f"警告: 期待しないサイズのデータ({len(data)} bytes)を受信しました。")

                except socket.timeout:
                    # タイムアウトは正常。ループを継続して停止信号を再チェック
                    continue
                except Exception as e:
                    print(f"加速度データ受信中にエラーが発生しました: {e}")
                    break
    finally:
        sock.close()
        print("加速度データの収集を停止しました。")

def print_camera_information(cam):
    info = cam.get_camera_information()
    config = info.camera_configuration
    print("")
    print("Resolution: {0}, {1}.".format(round(config.resolution.width, 2), config.resolution.height))
    print("Camera FPS: {0}.".format(config.fps))
    print("Firmware: {0}.".format(config.firmware_version))
    print("Serial number: {0}.\n".format(info.serial_number))

if __name__ == "__main__":
    # ZEDカメラの初期化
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

    # カメラ情報の取得
    calib_params = cam.get_camera_information().camera_configuration.calibration_parameters
    fx, fy, cx, cy = calib_params.left_cam.fx, calib_params.left_cam.fy, calib_params.left_cam.cx, calib_params.left_cam.cy
    distortion = calib_params.left_cam.disto
    res = cam.get_camera_information().camera_configuration.resolution

    # ユーザー情報の入力
    testerid = "null"
    while not isinstance(testerid, int):
        try:
            testerid_input = input('被験者IDを入力してください >>> ')
            testerid = int(testerid_input)
        except ValueError:
            print("整数を入力してください。")

    condition = "A"
    while True:
        condition_input = input('実験条件を入力してください (r/p/u) >>> ')
        condition = str(condition_input).lower()
        if condition in ['r', 'p', 'u']:
            # このチェックは元のスクリプトから流用していますが、必要に応じて変更してください
            if not os.path.exists(f'NFD_{testerid}_{condition}_KEY.csv'):
                break
            else:
                print('既にデータが存在します')
        else:
            print("r, p, u のいずれかを入力してください。")
            
    # 加速度データ収集スレッドの準備と開始
    stop_event = threading.Event()
    accel_thread = threading.Thread(
        target=collect_accel_data,
        args=(stop_event, testerid, condition)
    )
    accel_thread.start()

    # 映像保存の準備
    video_dir = "recorded_videos"
    os.makedirs(video_dir, exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    video_filename = os.path.join(video_dir, f"NFD_RGB_{testerid}_{condition}_{timestamp}.avi")
    
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out_video = cv2.VideoWriter(video_filename, fourcc, init.camera_fps, (res.width, res.height))
    
    if not out_video.isOpened():
        print(f"エラー: 動画ファイル {video_filename} を開けませんでした。")
    else:
        print(f"RGB映像を {video_filename} に保存します。")

    # ZEDビューアとデータ取得ループの準備
    camera_model = cam.get_camera_information().camera_model
    # viewerの引数からdelay_secを削除（元のスクリプトに存在しないため）
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, camera_model, fx, fy, cx, cy, distortion, res, testerid, 0.0, condition)
    point_cloud = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
    runtime = sl.RuntimeParameters()
    mat = sl.Mat()

    try:
        while(viewer.is_available()):
            if cam.grab(runtime) == sl.ERROR_CODE.SUCCESS:
                # 映像データを取得して保存
                cam.retrieve_image(mat, sl.VIEW.LEFT, sl.MEM.CPU, res)
                if out_video.isOpened():
                    frame_bgra = mat.get_data()
                    frame_bgr_for_video = cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2BGR)
                    out_video.write(frame_bgr_for_video)

                # ビューアの更新（任意）
                cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA, sl.MEM.CPU, res)
                viewer.updateData(point_cloud)

    finally:
        # 終了処理
        print("プログラムを終了します...")
        stop_event.set()  # 加速度収集スレッドに停止信号を送信
        accel_thread.join()     # スレッドが完全に終了するのを待つ

        if 'out_video' in locals() and out_video.isOpened():
            out_video.release()
            print(f"動画ファイル {video_filename} の保存を完了しました。")
        
        if cam.is_opened():
            cam.close()
        
        print("すべての処理が完了しました。")
