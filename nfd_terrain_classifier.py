import os
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import multiprocessing # スレッドではなくプロセスを使う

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

    # --- 実験条件の設定 ---
    testerid = 999  # 必要に応じて input() に書き換えてください
    condition = 'u' # デフォルト条件
    delay_sec = 2.0

    # 先にViewerを起動してOpenGLコンテキストを確立させる
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, cam_info.camera_model, 
                calib_params.left_cam.fx, calib_params.left_cam.fy, 
                calib_params.left_cam.cx, calib_params.left_cam.cy, 
                calib_params.left_cam.disto, res, testerid, delay_sec, condition)

    # AI判定を別プロセスで開始（これによりメインのOpenGLコンテキストが守られる）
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
                # 点群データの取得
                cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA, sl.MEM.CPU, res)
                point_cloud_temp = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
                point_cloud_temp.clone(point_cloud)
                point_clouds.append(point_cloud_temp)

                # 画像の取得
                cam.retrieve_image(mat, sl.VIEW.LEFT, sl.MEM.CPU, res)
                frame_bgra = mat.get_data()
                frame_rgb = cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2RGB)
                frames.append(frame_rgb)

                # AI判定プロセスへ最新フレームを送信（キューが空の場合のみ）
                if input_q.empty():
                    input_q.put(frame_rgb)

                # AI判定プロセスから結果を受信してViewerに反映
                if not output_q.empty():
                    viewer.terrain_probs = output_q.get()

                # 指定した秒数(delay_sec)が経過した古いデータを描画へ送る
                if time.time() - start_time > delay_sec:
                    if point_clouds:
                        viewer.updateData(point_clouds.pop(0))
                    if frames:
                        viewer.updateImg(frames.pop(0))

            # CPU負荷軽減
            time.sleep(0.001)

    finally:
        # プロセスの終了合図を送る
        input_q.put(None)
        if cam.is_opened():
            cam.close()
        print("システムを終了しました。")