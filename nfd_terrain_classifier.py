import os
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import multiprocessing 
import socket 
import ogl_viewer.qaa as qaa  # アンケート用モジュールをインポート
import csv # 冒頭に追加

# 分類プロセス用の関数
def classification_process(input_queue, output_queue):
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
    import tensorflow as tf
    from terrain_classifier import TerrainClassifier
    
    classifier = TerrainClassifier()
    print("AI判定プロセスが起動しました。")
    
    while True:
        if not input_queue.empty():
            frame_rgb = input_queue.get()
            if frame_rgb is None: break 
            
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
            probs = classifier.predict(frame_bgr)
            output_queue.put(probs)
        else:
            time.sleep(0.01)

if __name__ == "__main__":
    multiprocessing.freeze_support()

    # --- UDP送信の設定 ---
    UDP_IP = "127.0.0.1"
    UDP_PORT = 5005
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # ▼▼▼ 修正箇所：ユーザー入力と条件Cの追加 ▼▼▼
    print("========================================")
    print("   ロボット操作システム 起動ユニット")
    print("========================================")
    
    # 1. 被験者IDの入力
    testerid = input("被験者IDを入力してください (例: 001) >>> ")

    # 2. 実験条件の選択
    print("\n--- 実験条件設定 ---")
    print("条件A: 音声フィードバックあり（映像遅延に同期）")
    print("条件B: 音声フィードバックあり（リアルタイム移動に同期）")
    print("条件C: 音声フィードバックなし（点群映像のみ）")
    
    selected_cond = ""
    while selected_cond not in ['a', 'b', 'c']:
        selected_cond = input("実行する条件を選択してください (a/b/c) >>> ").lower()
    
    audio_cond = selected_cond
    # ログ出力用の実験区分（A, B, C）
    exp_condition = selected_cond.upper()

    # 条件Cの場合はUDP送信を無効化する
    send_ai_udp = True
    if audio_cond == 'c':
        send_ai_udp = False
        print(f"\n[設定完了] 被験者:{testerid} / 条件:{exp_condition} (音声なし) で開始します。")
    else:
        print(f"\n[設定完了] 被験者:{testerid} / 条件:{exp_condition} (音声あり) で開始します。")
    # ▲▲▲ 修正ここまで ▲▲▲

    # バッファ用のリスト
    audio_probs_buffer = [] 

    # ▼▼▼ 追加：反応時間計測用CSVの準備 ▼▼▼
    reaction_log_name = f"NFD_{testerid}_{exp_condition}_REACTION.csv"
    f_reaction = open(reaction_log_name, 'w', newline='')
    writer_reaction = csv.writer(f_reaction)
    # ヘッダー：経過時間, 草, 砂利, カーペット, イベント
    writer_reaction.writerow(['Elapsed_Time', 'Grass', 'Gravel', 'Carpet', 'Event'])
    # ▲▲▲ 追加ここまで ▲▲▲
    
    # ZEDカメラの初期化設定
    init = sl.InitParameters()
    init.camera_resolution = sl.RESOLUTION.VGA  
    init.camera_fps = 15                         

    init.depth_mode = sl.DEPTH_MODE.ULTRA
    init.coordinate_units = sl.UNIT.METER
    init.coordinate_system = sl.COORDINATE_SYSTEM.RIGHT_HANDED_Y_UP
    
    cam = sl.Camera()
    status = cam.open(init)
    if status != sl.ERROR_CODE.SUCCESS:
        print(f"ZEDカメラを開けませんでした: {status}")
        exit()

    cam_info = cam.get_camera_information()
    config = cam_info.camera_configuration
    calib_params = config.calibration_parameters
    res = config.resolution

    input_q = multiprocessing.Queue(maxsize=1)
    output_q = multiprocessing.Queue(maxsize=1)

    delay_sec = 4.0
    condition = 'u' # デフォルト条件


    # Viewer初期化 (入力された testerid と condition を渡す)
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, cam_info.camera_model, 
                calib_params.left_cam.fx, calib_params.left_cam.fy, 
                calib_params.left_cam.cx, calib_params.left_cam.cy, 
                calib_params.left_cam.disto, res, testerid, delay_sec, condition, exp_condition)

    # AI判定プロセス開始
    p = multiprocessing.Process(target=classification_process, args=(input_q, output_q))
    p.daemon = True
    p.start()

    frames = []
    point_clouds = []
    start_time = time.time()
    mat = sl.Mat()
    point_cloud = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
    runtime = sl.RuntimeParameters()


    try:
        while viewer.is_available():
            if cam.grab(runtime) == sl.ERROR_CODE.SUCCESS:
                # 点群データの取得と蓄積
                cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA, sl.MEM.CPU, res)
                point_cloud_temp = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
                point_cloud_temp.clone(point_cloud)
                point_clouds.append(point_cloud_temp)
                
                # 画像取得と蓄積
                cam.retrieve_image(mat, sl.VIEW.LEFT, sl.MEM.CPU, res)
                frame_rgb = cv2.cvtColor(mat.get_data(), cv2.COLOR_BGRA2RGB)
                frames.append(frame_rgb)

                if input_q.empty():
                    input_q.put(frame_rgb)

                if not output_q.empty():
                    probs = output_q.get()
                    if audio_cond == 'b':
                        viewer.terrain_probs = probs
                    else:
                        audio_probs_buffer.append({'time': time.time(), 'data': probs})

                
                # --- 送信およびログ記録用の現在の確率取得 ---
                current_probs = [0.0, 0.0, 0.0]
                if audio_cond == 'b':
                    current_probs = viewer.terrain_probs
                elif audio_cond == 'a':
                    # 条件Aの場合はバッファの最新ではなく、現在提示されている（遅延後の）値を記録
                    current_probs = viewer.terrain_probs
                else: # 条件C
                    # 条件CでもAIは裏で動いているため、最新の判定結果を取得して記録する
                    if not output_q.empty():
                         viewer.terrain_probs = output_q.get()
                    current_probs = viewer.terrain_probs
                
                # ▼▼▼ 追加：反応時間・判定結果の記録ロジック ▼▼▼
                elapsed_time = time.time() - start_time
                event_label = ""
                if viewer.enter_event_flag:
                    event_label = "ENTER_PRESSED"
                    viewer.enter_event_flag = False # フラグをリセット

                # 毎フレーム（grab成功時）、現在の経過時間とAI判定値、イベントを記録
                writer_reaction.writerow([
                    f"{elapsed_time:.4f}", 
                    f"{current_probs[0]:.4f}", 
                    f"{current_probs[1]:.4f}", 
                    f"{current_probs[2]:.4f}", 
                    event_label
                ])
                # ▲▲▲ 追加ここまで ▲▲▲


                # --- 送信ロジック ---
                current_probs = None
                
                if audio_cond == 'b':
                    current_probs = viewer.terrain_probs
                elif audio_cond == 'a':
                    if audio_probs_buffer and (time.time() - audio_probs_buffer[0]['time'] >= delay_sec):
                        item = audio_probs_buffer.pop(0)
                        current_probs = item['data']
                        viewer.terrain_probs = current_probs
                # 条件Cの場合は current_probs を更新しない（またはNoneのまま）
                

                # 判定結果に基づき送信 (send_ai_udp が True の場合のみ)
                if current_probs and send_ai_udp:
                    linear_vel = abs(viewer.cli.vvel[0])
                    angular_vel = abs(viewer.cli.vvel[1])
                    is_moving = linear_vel > 0.01 or angular_vel > 0.01
                    
                    if is_moving:
                        msg = ",".join(map(str, current_probs))
                    else:
                        msg = "0.0,0.0,0.0"
                    sock.sendto(msg.encode(), (UDP_IP, UDP_PORT))

                if time.time() - start_time > delay_sec:
                    if point_clouds:
                        viewer.updateData(point_clouds.pop(0))
                    if frames:
                        viewer.updateImg(frames.pop(0))

            time.sleep(0.001)

    finally:
        # ▼▼▼ 追加：ファイルのクローズ ▼▼▼
        f_reaction.close()
        print(f"反応時間記録を保存しました: {reaction_log_name}")
        # ▲▲▲ 追加ここまで ▲▲▲

        input_q.put(None)
        sock.close() 
        if cam.is_opened():
            cam.close()

        
        # 2. アンケート機能の呼び出しを追加
        # Viewerが終了（ESCキー押下）した後に、この行が実行されます
        print("\n計測が終了しました。アンケートに回答してください...")
        qaa.question(testerid, exp_condition) 
        
        print("システムを完全に終了しました。")