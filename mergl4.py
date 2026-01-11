#from http import server
#import imp
#import socketserver
from email import message
from traceback import print_tb
import cv2
import pyzed.sl as sl
import sys
import ogl_viewer.viewer2 as gl
import math
import time

import socket
from msvcrt import kbhit, getch

class _Getch:
    """Gets a single character from standard input.  Does not echo to the
screen."""
    def __init__(self):
        try:
            self.impl = _GetchWindows()
        except ImportError:
            self.impl = _GetchUnix()

    def __call__(self): return self.impl()


class _GetchUnix:
    def __init__(self):
        import tty, sys

    def __call__(self):
        import sys, tty, termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch


class _GetchWindows:
    def __init__(self):
        import msvcrt

    def __call__(self):
        import msvcrt
        return msvcrt.getch()

class BaseClient:
    def __init__(self, timeout:int=10, buffer:int=1024):
        self.__socket = None
        self.__address = None
        self.__timeout = timeout
        self.__buffer = buffer

    def connect(self, address, family:int, typ:int, proto:int):
        self.__address = address
        self.__socket = socket.socket(family, typ, proto)
        self.__socket.settimeout(self.__timeout)
        self.__socket.connect(self.__address)

    def send(self, message:str="") -> None:
        getch = _Getch()
        if message == "":
            message_send = getch()
            message_send.decode()
        else:
            message_send=message
            flag = True
        #self.__socket.send(message_send.encode('utf-8'))
        self.__socket.send(message_send)
        #print(message_send)
        if message_send == b'w':
            self.wheelPosition = self.wheelPosition + 1
            print(self.wheelPosition)
        elif message_send == b's':
            self.wheelPosition = self.wheelPosition - 1
            print(self.wheelPosition)
        #message_recv = self.__socket.recv(self.__buffer).decode('utf-8')
        message_recv = self.__socket.recv(self.__buffer)
        self.received(message_recv + message_send)

    def close(self, message:str="") -> None:
        try:
            self.__socket.shutdown(socket.SHUT_RDWR)
            self.__socket.close()
        except:
            pass

    def received(self, message:str):
        print(message)

class InetClient(BaseClient):
    def __init__(self, host:str="192.168.11.3", port:int=8080) -> None:

        self.wheelPosition = viewer.wheelPosition
        
        self.server=(host,port)
        super().__init__(timeout=60, buffer=1024)
        super().connect(self.server, socket.AF_INET, socket.SOCK_STREAM, 0)


def print_camera_information(cam):
    print("Resolution: {0}, {1}.".format(round(cam.get_camera_information().camera_resolution.width, 2), cam.get_camera_information().camera_resolution.height))
    print("Camera FPS: {0}.".format(cam.get_camera_information().camera_fps))
    print("Firmware: {0}.".format(cam.get_camera_information().camera_firmware_version))
    print("Serial number: {0}.\n".format(cam.get_camera_information().serial_number))


if __name__ == "__main__":
    serversocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serversocket.setblocking(False)

    print("Running...")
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
        print("Opening ZED Camera...\n")
    status = cam.open(init)
    if status != sl.ERROR_CODE.SUCCESS:
        print(repr(status))
        exit()

    #init.camera_disable_self_calib = True
    print('camera_disable_self_calib is ' + str(init.camera_disable_self_calib) + '\n')
    print(cam.get_camera_information().calibration_parameters)
    fx = cam.get_camera_information().calibration_parameters.left_cam.fx
    fy = cam.get_camera_information().calibration_parameters.left_cam.fy
    cx = cam.get_camera_information().calibration_parameters.left_cam.cx
    cy = cam.get_camera_information().calibration_parameters.left_cam.cy
    distortion = cam.get_camera_information().calibration_parameters.left_cam.disto
    print('fx = ' + str(fx))
    print('fy = ' + str(fy))
    print('cx = ' + str(cx))
    print('cy = ' + str(cy))
    print('distortion = ' + str(distortion))
    print('k1 = ' + str(distortion[0]))
    print('k2 = ' + str(distortion[1]))
    print('k3 = ' + str(distortion[2]))
    print('p1 = ' + str(distortion[3]))
    print('p2 = ' + str(distortion[4]) + '\n')

    res = sl.Resolution()
    #res.width = 1920
    #res.width = 1280
    res.width = 672
    #res.height = 1080
    #res.height = 720
    res.height = 376

    fovx = 2 * math.atan(res.width / (2 * fx))
    fovy = 2 * math.atan(res.height / (2 * fy))
    print('fovx = ' + str(fovx))
    print('fovy = ' + str(fovy) + '\n')

    camera_model = cam.get_camera_information().camera_model
    viewer = gl.GLViewer()
    viewer.init(len(sys.argv), sys.argv, camera_model, fx, fy, cx, cy, distortion, res)
    point_cloud = sl.Mat(res.width, res.height, sl.MAT_TYPE.F32_C4, sl.MEM.CPU)

    runtime = sl.RuntimeParameters()
    mat = sl.Mat()

    print_camera_information(cam)
    print('RGB')

    start_time = time.time()
    frames = []
    point_clouds = []
    DELAY_SECONDS = 0

    cli = InetClient()
    #cli.send()
    flag = False
    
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

            if time.time() - start_time > DELAY_SECONDS:
                viewer.updateData(point_clouds.pop(0))
                viewer.updateImg(frames.pop(0))
        
        if kbhit() == True:
            #getch()
            cli.send()
        if flag:
            break
    cli.close()