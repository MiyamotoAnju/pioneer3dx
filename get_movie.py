from traceback import print_tb
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import glob
import os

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
    #print("Running...")
    init = sl.InitParameters()

    # RGBの解像度 PointCloud用に下のresも併せて変更
    #init.camera_resolution=sl.RESOLUTION.HD1080
    #init.camera_resolution=sl.RESOLUTION.HD720
    init.camera_resolution=sl.RESOLUTION.VGA

    init.camera_fps=15

    init.depth_mode=sl.DEPTH_MODE.ULTRA
    init.coordinate_units=sl.UNIT.METER
    init.coordinate_system=sl.COORDINATE_SYSTEM.RIGHT_HANDED_Y_UP
    cam = sl.Camera()
    if not cam.is_opened():
        #print("Opening ZED Camera...\n")
        pass
    status = cam.open(init)
    if status != sl.ERROR_CODE.SUCCESS:
        print(repr(status))
        exit()

    calib_params = cam.get_camera_information().camera_configuration.calibration_parameters
    fx = calib_params.left_cam.fx
    fy = calib_params.left_cam.fy
    cx = calib_params.left_cam.cx
    cy = calib_params.left_cam.cy
    distortion = calib_params.left_cam.disto

    camera_config = cam.get_camera_information().camera_configuration
    res = camera_config.resolution

    # 解像度の設定 (カメラ初期化時の解像度と一致させる)
    # res.width = 1920
    # res.width = 1280
    # res.width = 672 # VGA
    # res.height = 1080
    # res.height = 720
    # res.height = 376 # VGA
    # 上記はカメラ設定から取得されるので、下記のように取得した値を使用します。
    # VideoWriterで使用する解像度はカメラの解像度と一致させるのが基本です。
    # スクリプトでは init.camera_resolution で設定した解像度が res に反映されます。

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
        if condition == 'r' or condition == 'p' or condition == 'u':
            if os.path.exists('NFD_' + str(testerid) + '_' + str(condition) + '_KEY.csv') == False:
                break
            else:
                print('既にデータが存在します')

    delay_sec = 'L2' # この行は元のスクリプトにありましたが、次の行でfloatに上書きされています。
    delay_sec = 2.0
    while type(delay_sec) != float:
        try:
            delay_sec_input = input('Please enter Additional Delay [sec] (default: 0.0) >>> ')
            if delay_sec_input == '':
                delay_sec = 0.0
            else:
                delay_sec = float(delay_sec_input)
        except ValueError:
            pass

    # ▼▼▼▼▼ RGB映像保存のための VideoWriter 設定 ▼▼▼▼▼
    # ファイル名は被験者IDと条件、日時を含むようにします。
    video_dir = "recorded_videos" # 保存先ディレクトリ (任意)
    if not os.path.exists(video_dir):
        os.makedirs(video_dir, exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    video_filename = os.path.join(video_dir, f"NFD_RGB_{testerid}_{condition}_{timestamp}.avi")
    
    # コーデックの指定 (XVIDは一般的なAVIコーデックです)
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    # VideoWriter オブジェクトの作成
    # FPSはカメラ設定から取得 (init.camera_fps)
    # フレームサイズはカメラの解像度 (res.width, res.height)
    out_video = cv2.VideoWriter(video_filename, fourcc, init.camera_fps, (res.width, res.height))
    
    if not out_video.isOpened():
        print(f"エラー: 動画ファイル {video_filename} を開けませんでした。保存機能は無効になります。")
        # out_video を None にするなどで、後続処理で write しないようにする等の対応も可能
    else:
        print(f"RGB映像を {video_filename} に保存します。")
    # ▲▲▲▲▲ RGB映像保存のための VideoWriter 設定 ▲▲▲▲▲

    start_time = time.time()

    camera_model = cam.get_camera_information().camera_model
    # viewerの初期化パラメータに `testerid`, `delay_sec`, `condition` が渡されています。
    # これらは `nfdviewer.py` で使われる可能性があります。
    viewer = gl.GLViewer()
    exp_condition = "a"
    viewer.init(len(sys.argv), sys.argv, camera_model, fx, fy, cx, cy, distortion, res, testerid, delay_sec, condition, exp_condition)
    point_cloud = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)

    runtime = sl.RuntimeParameters()
    mat = sl.Mat() # 画像取得用の sl.Mat オブジェクト

    try:
        while(viewer.is_available()):
            err = cam.grab(runtime)
            if err == sl.ERROR_CODE.SUCCESS: # cam.grab() が成功した場合のみ処理
                # 点群データの取得と処理 (既存のコード)
                cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA,sl.MEM.CPU, res)
                point_cloud_temp = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
                point_cloud_temp.clone(point_cloud)
                point_clouds.append(point_cloud_temp)

                # RGB画像の取得
                cam.retrieve_image(mat, sl.VIEW.LEFT, sl.MEM.CPU, res) # VIEW.LEFT は左カメラの映像
                
                # ▼▼▼▼▼ 取得したRGBフレームを動画ファイルに書き込む ▼▼▼▼▼
                if out_video.isOpened():
                    # ZED SDKから取得した画像データ (mat.get_data()) は通常 BGRA フォーマットです。
                    # cv2.VideoWriter は BGR フォーマットを期待することが一般的なため、変換します。
                    frame_bgra = mat.get_data()
                    frame_bgr_for_video = cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2BGR)
                    out_video.write(frame_bgr_for_video)
                # ▲▲▲▲▲ 取得したRGBフレームを動画ファイルに書き込む ▲▲▲▲▲

                # 表示用のフレーム処理 (既存のコード)
                # mat.get_data() の内容は上で video_frame_data として取得済み
                frame_for_display_data = mat.get_data() 
                # viewer.updateImg に渡す前にリサイズと色変換
                frame_for_display_resized = cv2.resize(frame_for_display_data, (res.width, res.height))
                # ZEDのデータはBGRAなので、表示用にBGR2RGB (または BGRA2RGB)
                frame_for_display_rgb = cv2.cvtColor(frame_for_display_resized, cv2.COLOR_BGRA2RGB) 
                frames.append(frame_for_display_rgb) # viewer.updateImgで使うリストに追加

                # 遅延表示処理 (既存のコード)
                if time.time() - start_time > delay_sec:
                    if point_clouds: # リストが空でないことを確認
                        viewer.updateData(point_clouds.pop(0))
                    if frames: # リストが空でないことを確認
                        viewer.updateImg(frames.pop(0))
            # else:
                # print(f"Failed to grab frame: {err}") # 必要に応じてエラー処理

    finally:
        # ▼▼▼▼▼ プログラム終了時にVideoWriterを解放 ▼▼▼▼▼
        if 'out_video' in locals() and out_video.isOpened():
            out_video.release()
            print(f"動画ファイル {video_filename} の保存を完了しました。")
        # ▲▲▲▲▲ プログラム終了時にVideoWriterを解放 ▲▲▲▲▲
        
        # カメラを閉じる (既存の終了処理と同様の考え方)
        if cam.is_opened():
            cam.close()
        
        # viewer が ogl_viewer.nfdviewer.GLViewer のインスタンスであれば、
        # viewer の終了処理は nfdviewer.py の close_func でハンドルされる想定。
        # ここではカメラのクローズとVideoWriterの解放を確実に行う。