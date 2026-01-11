from traceback import print_tb
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.nfdviewer as gl
import math
import time
import glob
import os

def print_camera_information(cam):
    print("")
    print("Resolution: {0}, {1}.".format(round(cam.get_camera_information().camera_resolution.width, 2), cam.get_camera_information().camera_resolution.height))
    print("Camera FPS: {0}.".format(cam.get_camera_information().camera_fps))
    print("Firmware: {0}.".format(cam.get_camera_information().camera_firmware_version))
    print("Serial number: {0}.\n".format(cam.get_camera_information().serial_number))

if __name__ == "__main__":
    #print("Running...")
    init = sl.InitParameters()  # 解像度、FPS、深度検知パラメータなどをカメラを開く前にのみ設定可能。デフォルト設定が含まれていることに注意。
    
    # RGBの解像度 PointCloud用に下のresも併せて変更    
    #init.camera_resolution=sl.RESOLUTION.HD1080
    #init.camera_resolution=sl.RESOLUTION.HD720
    init.camera_resolution=sl.RESOLUTION.VGA
    
    init.camera_fps=15

    init.depth_mode=sl.DEPTH_MODE.ULTRA
    init.coordinate_units=sl.UNIT.METER  # 座標単位
    init.coordinate_system=sl.COORDINATE_SYSTEM.RIGHT_HANDED_Y_UP  # 座標系の選択
    cam = sl.Camera()  # Create ZED camera object
    if not cam.is_opened():
        #print("Opening ZED Camera...\n")
        pass
    status = cam.open(init)
    if status != sl.ERROR_CODE.SUCCESS:
        print(repr(status))
        exit()

    #print('camera_disable_self_calib is ' + str(init.camera_disable_self_calib))
    #print(cam.get_camera_information().calibration_parameters)
    
    
    fx = cam.get_camera_information().calibration_parameters.left_cam.fx
    fy = cam.get_camera_information().calibration_parameters.left_cam.fy
    cx = cam.get_camera_information().calibration_parameters.left_cam.cx
    cy = cam.get_camera_information().calibration_parameters.left_cam.cy
    distortion = cam.get_camera_information().calibration_parameters.left_cam.disto
    


    '''print('fx = ' + str(fx))
    print('fy = ' + str(fy))
    print('cx = ' + str(cx))
    print('cy = ' + str(cy))
    print('distortion = ' + str(distortion))
    print('k1 = ' + str(distortion[0]))
    print('k2 = ' + str(distortion[1]))
    print('k3 = ' + str(distortion[2]))
    print('p1 = ' + str(distortion[3]))
    print('p2 = ' + str(distortion[4]))'''

    res = sl.Resolution()
    #res.width = 1920
    #res.width = 1280
    res.width = 672
    #res.height = 1080
    #res.height = 720
    res.height = 376

    fovx = 2 * math.atan(res.width / (2 * fx))
    fovy = 2 * math.atan(res.height / (2 * fy))
    #print('fovx = ' + str(fovx))
    #print('fovy = ' + str(fovy) + '\n')

    frames = []
    point_clouds = []

    for name in glob.glob('NFD_?_?_RTLX.csv'):
        print(name)
    #print('')
    
    testerid = "null"
    while type(testerid) != int:
        try:
            #testerid = input('Please enter TesterID >>> ')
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

    delay_sec = 'L2'
    delay_sec = 2.0
    while type(delay_sec) != float:
        try:
            delay_sec = input('Please enter Additional Delay [sec] >>> ')
            if delay_sec == '':
                delay_sec = 0.0
            else:
                delay_sec = float(delay_sec)
        except ValueError:
            pass

    start_time = time.time()

    camera_model = cam.get_camera_information().camera_model
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, camera_model, fx, fy, cx, cy, distortion, res, testerid, delay_sec, condition)
    point_cloud = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)

    runtime = sl.RuntimeParameters()
    mat = sl.Mat()

    #print_camera_information(cam)
    #print('[ RGB ]')
    
    while(viewer.is_available()): 
        err = cam.grab(runtime)
        if cam.grab() == sl.ERROR_CODE.SUCCESS:
            cam.retrieve_measure(point_cloud, sl.MEASURE.XYZRGBA,sl.MEM.CPU, res)
            point_cloud_temp = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)
            point_cloud_temp.clone(point_cloud)
            #viewer.updateData(point_cloud)
            point_clouds.append(point_cloud_temp)

            cam.retrieve_image(mat, sl.VIEW.LEFT)
            frame = cv2.resize(mat.get_data(),(res.width,res.height))
            frame = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB) #BGR >>> RGB
            #viewer.updateImg(frame)
            frames.append(frame)

            if time.time() - start_time > delay_sec:
                viewer.updateData(point_clouds.pop(0))
                viewer.updateImg(frames.pop(0))
