import os
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import multiprocessing # スレッドではなくプロセスを使う
import socket  # UDP送信のために追加

# 分類プロセス用の関数
def classification_process(input_queue, output_queue):
    # プロセスが分離してからインポートすることで干渉（No valid context等）を完全に防ぐ
    # 内部でGPUを使おうとしないように設定
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
    import tensorflow as tf
    from terrain_classifier import TerrainClassifier
    
    classifier = TerrainClassifier()
    print("AI判定プロセスが起動しました。")
    
    while True:
        if not input_queue.empty():
            frame_rgb = input_queue.get()
            if frame_rgb is None: break # 終了合図
            
            # 推論用のBGR変換と判定
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
            probs = classifier.predict(frame_bgr)
            output_queue.put(probs)
        else:
            time.sleep(0.01)

if __name__ == "__main__":
    # Windowsでmultiprocessingを使うために必要
    multiprocessing.freeze_support()

    # --- UDP送信の設定 (音声フィードバック用) ---
    # STFT.py側の設定に合わせています
    UDP_IP = "127.0.0.1"
    UDP_PORT = 5005
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # --- 1. ログ管理のための入力処理 (追加) ---
    # 被験者IDの入力
    testerid = "null"
    while not isinstance(testerid, int):
        try:
            testerid = input('被験者IDを入力してください (整数) >>> ')
            testerid = int(testerid)
        except ValueError:
            pass

    # 実験条件 (A/B/C) の入力
    print("\n--- 音声フィードバック設定 ---")
    print("条件A: 音声を映像（遅延あり）に同期させる")
    print("条件B: 音声をロボットの移動（リアルタイム）に同期させる")
    print("条件C: 音声フィードバックを使用しない")
    
    audio_cond = ""
    while audio_cond not in ['a', 'b', 'c']:
        audio_cond = input("実行する実験条件を選択してください (a/b/c) >>> ").lower()
    
    # バッファ用のリスト
    audio_probs_buffer = [] # 条件Aの時に使用
    
    # 追加機能のオンオフ設定
    show_ai_terminal = True  # ターミナル表示
    send_ai_udp = True if audio_cond in ['a', 'b'] else False



    # --- ZEDカメラの初期化設定 ---
    init = sl.InitParameters()
    
    # 帯域不足エラー（LOW USB BANDWIDTH）対策の設定
    init.camera_resolution = sl.RESOLUTION.VGA  # 最小解像度 (672x376)
    init.camera_fps = 15                         # 低いフレームレート

    # その他の標準設定
    init.depth_mode = sl.DEPTH_MODE.ULTRA
    init.coordinate_units = sl.UNIT.METER
    init.coordinate_system = sl.COORDINATE_SYSTEM.RIGHT_HANDED_Y_UP
    
    cam = sl.Camera()
    status = cam.open(init)
    if status != sl.ERROR_CODE.SUCCESS:
        print(f"ZEDカメラを開けませんでした: {status}")
        exit()

    # 最新SDK用のアクセス方法でカメラ情報を取得
    cam_info = cam.get_camera_information()
    config = cam_info.camera_configuration
    calib_params = config.calibration_parameters
    res = config.resolution

    # キューの作成（メインプロセスとAIプロセス間の通信用）
    input_q = multiprocessing.Queue(maxsize=1)
    output_q = multiprocessing.Queue(maxsize=1)

    # --- 追加機能のオンオフ設定 ---
    # プログラム上で True/False を切り替えることで、ターミナル表示を制御します
    #show_ai_terminal = True  # True: ターミナルに判定結果を表示

    # --- 実験条件の設定 ---
    testerid = 999  # 必要に応じて input() に書き換えてください
    condition = 'u' # デフォルト条件
    delay_sec = 2.0

    # Viewer初期化
    # audio_cond を第12引数の condition として渡すことでログファイル名に反映されます
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, cam_info.camera_model, 
                calib_params.left_cam.fx, calib_params.left_cam.fy, 
                calib_params.left_cam.cx, calib_params.left_cam.cy, 
                calib_params.left_cam.disto, res, testerid, delay_sec, audio_cond)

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
            # grab() の成功を確認
            if cam.grab(runtime) == sl.ERROR_CODE.SUCCESS:
                # ▼▼▼ 点群データの取得と蓄積を追加 ▼▼▼
                # ZEDから点群を取得
                cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA, sl.MEM.CPU, res)
                # 取得したデータをコピーしてリストに追加（遅延用）
                point_cloud_temp = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
                point_cloud_temp.clone(point_cloud)
                point_clouds.append(point_cloud_temp)
                # ▲▲▲ 追加ここまで ▲▲▲

                # 画像取得と蓄積 (遅延用)
                cam.retrieve_image(mat, sl.VIEW.LEFT, sl.MEM.CPU, res)
                frame_rgb = cv2.cvtColor(mat.get_data(), cv2.COLOR_BGRA2RGB)
                frames.append(frame_rgb)

                # AIプロセスへ常に最新のフレームを送る
                if input_q.empty():
                    input_q.put(frame_rgb)

                # AI判定プロセスから結果を受け取る
                if not output_q.empty():
                    probs = output_q.get()
                    
                    if audio_cond == 'b':
                        # 【条件B】: 判定結果を即座に保持
                        viewer.terrain_probs = probs
                    elif audio_cond == 'a':
                        # 【条件A】: バッファに保存
                        audio_probs_buffer.append({'time': time.time(), 'data': probs})
                    # 条件Cの場合は、保存や更新を行わない、あるいは表示用のみ更新する

                # --- 送信ロジック ---
                current_probs = None
                
                if audio_cond == 'b':
                    current_probs = viewer.terrain_probs
                elif audio_cond == 'a':
                    if audio_probs_buffer and (time.time() - audio_probs_buffer[0]['time'] >= delay_sec):
                        item = audio_probs_buffer.pop(0)
                        current_probs = item['data']
                        viewer.terrain_probs = current_probs

                # 判定結果が確定してかつ条件AかBであればUDP送信,音が鳴り始めるタイミングが遅いと感じる場合は、0.01 という閾値を 0.005 などに下げて
                if current_probs and send_ai_udp:
                    linear_vel = abs(viewer.cli.vvel[0])
                    angular_vel = abs(viewer.cli.vvel[1])
                    is_moving = linear_vel > 0.005 or angular_vel > 0.005
                    
                    if is_moving:
                        msg = ",".join(map(str, current_probs))
                    else:
                        msg = "0.0,0.0,0.0"
                    sock.sendto(msg.encode(), (UDP_IP, UDP_PORT))
                    

                # 指定した秒数(delay_sec)が経過した古いデータを描画へ送る
                if time.time() - start_time > delay_sec:
                    if point_clouds:
                        viewer.updateData(point_clouds.pop(0))
                    if frames:
                        viewer.updateImg(frames.pop(0))

            # CPU負荷軽減
            time.sleep(0.001)
            pass

    finally:
        # プロセスの終了合図を送る
        input_q.put(None)
        sock.close()  # ソケットを閉じる
        if cam.is_opened():
            cam.close()
        
        アンケート画面を表示
        # viewer.init で設定したIDと条件をそのまま引き継ぎます
        print("\n実験を終了しました。アンケートに回答してください。")
        import qaa as q
        q.question(testerid, audio_cond) # アンケート完了までここで待機します
        
        print("プログラムを完全に終了しました。")
    