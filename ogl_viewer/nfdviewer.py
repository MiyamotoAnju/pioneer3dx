from contextvars import copy_context
import imp
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *

import ctypes
import sys
import math
from threading import Lock
import numpy as np
import array

import ogl_viewer.zed_model as zm
import pyzed.sl as sl

import socket
import time
import csv

# ▼▼▼▼▼ 以下を追加 ▼▼▼▼▼
import math # tan関数や円周率を使うために必要
# ▲▲▲▲▲ 追加ここまで ▲▲▲▲▲

#import qaa as q

import pyautogui
import os

VERTEX_SHADER = """
# version 330 core
layout(location = 0) in vec3 in_Vertex;
layout(location = 1) in vec4 in_Color;
uniform mat4 u_mvpMatrix;
out vec4 b_color;
void main() {
    b_color = in_Color;
    gl_Position = u_mvpMatrix * vec4(in_Vertex, 1);
}
"""

FRAGMENT_SHADER = """
# version 330 core
in vec4 b_color;
layout(location = 0) out vec4 out_Color;
void main() {
   out_Color = b_color;
}
"""

POINTCLOUD_VERTEX_SHADER ="""
#version 330 core
layout(location = 0) in vec4 in_VertexRGBA;
uniform mat4 u_mvpMatrix;
out vec4 b_color;
void main() {
    uint vertexColor = floatBitsToUint(in_VertexRGBA.w);
    vec3 clr_int = vec3((vertexColor & uint(0x000000FF)), (vertexColor & uint(0x0000FF00)) >> 8, (vertexColor & uint(0x00FF0000)) >> 16);
    b_color = vec4(clr_int.r / 255.0f, clr_int.g / 255.0f, clr_int.b / 255.0f, 1.f);
    gl_Position = u_mvpMatrix * vec4(in_VertexRGBA.xyz, 1);
}
"""

POINTCLOUD_FRAGMENT_SHADER = """
#version 330 core
in vec4 b_color;
layout(location = 0) out vec4 out_Color;
void main() {
   out_Color = b_color;
}
"""

class Shader:
    def __init__(self, _vs, _fs):

        self.program_id = glCreateProgram()  # 空のプログラムオブジェクトを作成して 0 以外の値を返す
        vertex_id = self.compile(GL_VERTEX_SHADER, _vs)  # コンピューターグラフィックスのシェーダーの1つ。 立体物を構成する面の頂点の位置を計算するもの。 頂点シェーダー。
        fragment_id = self.compile(GL_FRAGMENT_SHADER, _fs)  #色を計算すること。 主に「画像からテクスチャ座標の位置にある色を持ってくる」という処理になるが、独自の色を設定する、陰の部分を暗くする、半透明にする等、さまざまな処理が行える。
        # ジオメトリシェーダー（Geometry Shader）はピクセルシェーダーに渡されるオブジェクト内の頂点の集合を加工するために使用される。 実行時に頂点数を増減させたり、プリミティブの種類を変更したりすることが可能。

        glAttachShader(self.program_id, vertex_id)  # プログラムオブジェクトに対してシェーダオブジェクトを登録
        glAttachShader(self.program_id, fragment_id)
        glBindAttribLocation( self.program_id, 0, "in_vertex")  # attribute 変数 in_vertex の index を 0 に指定する。
        glBindAttribLocation( self.program_id, 1, "in_texCoord")
        glLinkProgram(self.program_id)  # シェーダプログラムをリンク

        if glGetProgramiv(self.program_id, GL_LINK_STATUS) != GL_TRUE:  # シェーダのリンク時のログの長さを取得
            info = glGetProgramInfoLog(self.program_id)  # シェーダのリンク時のログの内容を取得
            glDeleteProgram(self.program_id)  # プログラムオブジェクトの削除
            glDeleteShader(vertex_id)  # シェーダオブジェクトの削除
            glDeleteShader(fragment_id)
            raise RuntimeError('Error linking program: %s' % (info))
        glDeleteShader(vertex_id)
        glDeleteShader(fragment_id)

    def compile(self, _type, _src):
        try:
            shader_id = glCreateShader(_type)  # バーテックスシェーダとフラグメントシェーダのシェーダオブジェクトを作成
            if shader_id == 0:
                print("ERROR: shader type {0} does not exist".format(_type))
                exit()

            glShaderSource(shader_id, _src)  # 作成したそれぞれのシェーダオブジェクトに対してソースプログラムを読み込み
            glCompileShader(shader_id)  # 読み込んだソースプログラムをコンパイル
            if glGetShaderiv(shader_id, GL_COMPILE_STATUS) != GL_TRUE:
                info = glGetShaderInfoLog(shader_id)
                glDeleteShader(shader_id)
                raise RuntimeError('Shader compilation failed: %s' % (info))
            return shader_id
        except:
            glDeleteShader(shader_id)
            raise

    def get_program_id(self):
        return self.program_id


class Simple3DObject:
    def __init__(self, _is_static, pts_size = 3, clr_size = 3):
        self.is_init = False
        self.drawing_type = GL_TRIANGLES
        self.is_static = _is_static
        self.clear()
        self.pt_type = pts_size
        self.clr_type = clr_size


    def add_pt(self, _pts):  # _pts [x,y,z]
        for pt in _pts:
            self.vertices.append(pt)

    def add_clr(self, _clrs):    # _clr [r,g,b]
        for clr in _clrs:
            self.colors.append(clr)

    def add_point_clr(self, _pt, _clr):
        self.add_pt(_pt)
        self.add_clr(_clr)
        self.indices.append(len(self.indices))

    def add_line(self, _p1, _p2, _clr):
        self.add_point_clr(_p1, _clr)
        self.add_point_clr(_p2, _clr)
            
    def addFace(self, p1, p2, p3, clr) :
        self.add_point_clr(p1, clr)
        self.add_point_clr(p2, clr)
        self.add_point_clr(p3, clr)
        
    def push_to_GPU(self):
        if(self.is_init == False):
            self.vboID = glGenBuffers(3)  # バッファオブジェクトの名前を3つ作る
            self.is_init = True

        if(self.is_static):
            type_draw = GL_STATIC_DRAW
        else:
            type_draw = GL_DYNAMIC_DRAW

        if len(self.vertices):
            glBindBuffer(GL_ARRAY_BUFFER, self.vboID[0])  # 頂点バッファオブジェクトに itemsize 頂点分のメモリ領域を確保する
            glBufferData(GL_ARRAY_BUFFER, len(self.vertices) * self.vertices.itemsize, (GLfloat * len(self.vertices))(*self.vertices), type_draw)
        
        if len(self.colors):
            glBindBuffer(GL_ARRAY_BUFFER, self.vboID[1])
            glBufferData(GL_ARRAY_BUFFER, len(self.colors) * self.colors.itemsize, (GLfloat * len(self.colors))(*self.colors), type_draw)

        if len(self.indices):
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.vboID[2])
            glBufferData(GL_ELEMENT_ARRAY_BUFFER,len(self.indices) * self.indices.itemsize,(GLuint * len(self.indices))(*self.indices), type_draw)

        self.elementbufferSize = len(self.indices)
        
    def init(self, res):
        if(self.is_init == False):
            self.vboID = glGenBuffers(3)
            self.is_init = True

        if(self.is_static):
            type_draw = GL_STATIC_DRAW
        else:
            type_draw = GL_DYNAMIC_DRAW

        self.elementbufferSize = res.width * res.height

        glBindBuffer(GL_ARRAY_BUFFER, self.vboID[0])
        glBufferData(GL_ARRAY_BUFFER, self.elementbufferSize * self.pt_type * self.vertices.itemsize, None, type_draw)
        
        if(self.clr_type):
            glBindBuffer(GL_ARRAY_BUFFER, self.vboID[1])
            glBufferData(GL_ARRAY_BUFFER, self.elementbufferSize * self.clr_type * self.colors.itemsize, None, type_draw)

        for i in range (0, self.elementbufferSize):
            self.indices.append(i+1)

        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.vboID[2])
        glBufferData(GL_ELEMENT_ARRAY_BUFFER,len(self.indices) * self.indices.itemsize,(GLuint * len(self.indices))(*self.indices), type_draw)
        
    def setPoints(self, pc):
        glBindBuffer(GL_ARRAY_BUFFER, self.vboID[0])
        '''print('elementbufferSize')
        print(self.elementbufferSize)
        print('pt_type')
        print(self.pt_type)
        print('vertices.itemsize')
        print(self.vertices.itemsize)'''
        glBufferSubData(GL_ARRAY_BUFFER, 0, self.elementbufferSize * self.pt_type * self.vertices.itemsize, ctypes.c_void_p(pc.get_pointer()))
        glBindBuffer(GL_ARRAY_BUFFER, 0)

    def clear(self):        
        self.vertices = array.array('f')
        self.colors = array.array('f')
        self.indices = array.array('I')
        self.elementbufferSize = 0

    def set_drawing_type(self, _type):
        self.drawing_type = _type

    def draw(self):
        if (self.elementbufferSize):            
            glEnableVertexAttribArray(0)  # index が 0 の attribute 変数に頂点情報を対応付ける
            glBindBuffer(GL_ARRAY_BUFFER, self.vboID[0])
            glVertexAttribPointer(0,self.pt_type,GL_FLOAT,GL_FALSE,0,None)  # 汎用頂点属性データの配列を定義

            if(self.clr_type):
                glEnableVertexAttribArray(1)
                glBindBuffer(GL_ARRAY_BUFFER, self.vboID[1])
                glVertexAttribPointer(1,self.clr_type,GL_FLOAT,GL_FALSE,0,None)
            
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.vboID[2])
            glDrawElements(self.drawing_type, self.elementbufferSize, GL_UNSIGNED_INT, None)  # 指標を介して頂点情報を指定して図形を描画      
            
            glDisableVertexAttribArray(0)  # index が 0 の attribute 変数の頂点情報との対応付けを解除
            glDisableVertexAttribArray(1)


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
        self.coordv = [0] * 3
        self.coordr = [0] * 3
        self.coord_x = []
        self.coord_y = []
        self.coord_z = []
        self.quatv = [0] * 4
        self.quatr = [0] * 4
        self.quat_x = []
        self.quat_y = []
        self.quat_z = []
        self.quat_w = []
        self.vvel = [0] * 2
        self.rvel = [0] * 2
        self.vel_l = []
        self.vel_a = []
        self.csvcount = 0

    def connect(self, address, family:int, typ:int, proto:int):
        self.__address = address
        self.__socket = socket.socket(family, typ, proto)
        self.__socket.settimeout(self.__timeout)
        self.__socket.connect(self.__address)

    def send(self, message:str="") -> None:
        if message == "":
            message_send = "-"
            message_send.decode()
        else:
            message_send=message

        self.__socket.send(message_send)
        message_recv = self.__socket.recv(self.__buffer)
        self.received(message_recv + message_send)

    def close(self, message:str="") -> None:
        try:
            self.__socket.shutdown(socket.SHUT_RDWR)
            self.__socket.close()
        except:
            pass

    def received(self, message:str):
        #print(message.decode())
        self.coordv[0] = float(str(message[13:18].decode()).replace('+', ''))
        self.coord_x.append(float(str(message[13:18].decode()).replace('+', '')))
        self.coordv[1] = float(str(message[23:28].decode()).replace('+', ''))
        self.coord_y.append(float(str(message[23:28].decode()).replace('+', '')))
        self.coordv[2] = float(str(message[33:38].decode()).replace('+', ''))
        self.coord_z.append(float(str(message[33:38].decode()).replace('+', '')))
        self.quatv[0] = float(str(message[56:61].decode()).replace('+', ''))
        self.quat_x.append(float(str(message[56:61].decode()).replace('+', '')))
        self.quatv[1] = float(str(message[66:71].decode()).replace('+', ''))
        self.quat_y.append(float(str(message[66:71].decode()).replace('+', '')))
        self.quatv[2] = float(str(message[76:81].decode()).replace('+', ''))
        self.quat_z.append(float(str(message[76:81].decode()).replace('+', '')))
        self.quatv[3] = float(str(message[86:91].decode()).replace('+', ''))
        self.quat_w.append(float(str(message[86:91].decode()).replace('+', '')))
        self.vvel[0] = float(str(message[106:111].decode()).replace('+', ''))
        self.vel_l.append(float(str(message[106:111].decode()).replace('+', '')))
        self.vvel[1] = float(str(message[122:127].decode()).replace('+', ''))
        self.vel_a.append(float(str(message[122:127].decode()).replace('+', '')))
        self.cmd = str(message[142:143].decode())

        if self.csvcount == 0:
            self.starttime = time.time()
            f1 = open('NFD_LOG.csv', 'a', newline='')
            # data = ['time', 'coord_x', 'coord_y', 'coord_z', 'quat_x', 'quat_y', 'quat_z', 'quat_w', 'vel_l', 'vel_a', 'cmd']
            data = [time.time() - self.starttime, self.coordv[0], self.coordv[1], self.coordv[2], self.quatv[0], self.quatv[1], self.quatv[2], self.quatv[3], self.vvel[0], self.vvel[1], self.cmd]
            writer = csv.writer(f1)
            writer.writerow(data)
            f1.close()
            self.csvcount = self.csvcount + 1
        else:
            f1 = open('NFD_LOG.csv', 'a', newline='')
            data = [time.time() - self.starttime, self.coordv[0], self.coordv[1], self.coordv[2], self.quatv[0], self.quatv[1], self.quatv[2], self.quatv[3], self.vvel[0], self.vvel[1], self.cmd]
            writer = csv.writer(f1)
            writer.writerow(data)
            f1.close()

class InetClient(BaseClient):
    def __init__(self, host:str="192.168.11.3", port:int=8080) -> None:
        self.server=(host,port)
        super().__init__(timeout=60, buffer=1024)
        super().connect(self.server, socket.AF_INET, socket.SOCK_STREAM, 0)


class GLViewer:
    def __init__(self):
        self.available = False
        self.mutex = Lock()
        self.camera = CameraGL()
        self.wheelPosition = 0  # 視点の初期位置
        self.mouse_button = [False, False]
        self.mouseCurrentPosition = [0., 0.]
        self.previousMouseMotion = [0., 0.]
        self.mouseMotion = [0., 0.]
        self.zedModel = Simple3DObject(True)
        self.point_cloud = Simple3DObject(False, 4)
        self.frame = np.empty((1, 1))
        self.flag = True

        self._argc = 0
        self._argv = None
        self.camera_model = None
        self.fx = 0.0
        self.fy = 0.0
        self.cx = 0.0
        self.cy = 0.0
        self.distortion = 0.0
        self.res = 0
        self.alpha = 0.0

        self.pointsize = 3
        self.sendchar = b' '

        self.start_time = time.time()

        self.keypr_w = 0
        self.keypr_q = 0
        self.keypr_e = 0
        self.keypr_s = 0
        self.keypr_a = 0
        self.keypr_d = 0
        self.keypr_x = 0
        self.keypr_z = 0
        self.keypr_c = 0

        self.keyup_w = 0
        self.keyup_q = 0
        self.keyup_e = 0
        self.keyup_s = 0
        self.keyup_a = 0
        self.keyup_d = 0
        self.keyup_x = 0
        self.keyup_z = 0
        self.keyup_c = 0

        self.lock = True
        self.checkcount = 0

        # ▼▼▼ 追加：Enterキー検知用のフラグ ▼▼▼
        self.enter_event_flag = False
        # ▲▲▲ 追加ここまで ▲▲▲
        ###追加##
        self.terrain_probs = [0.0, 0.0, 0.0] # AI判定結果
        self.terrain_labels = ['Grass', 'Gravel', 'Carpet']
        ##########


    ##追加関数#######
    # テキスト表示用の関数を追加
    def render_text(self, x, y, text):
        glColor3f(1.0, 1.0, 0.0) # 文字色：黄色
        glRasterPos2f(x, y)
        for char in text:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(char))

    # 各描画関数の末尾（glutSwapBuffersの前）で呼び出すように修正
    # 画面に情報を描画する関数を追加
    def draw_terrain_info(self):
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, self.res.width, 0, self.res.height)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        for i, (label, p) in enumerate(zip(self.terrain_labels, self.terrain_probs)):
            display_str = f"{label}: {p*100:5.1f}%"
            self.render_text(20, self.res.height - 40 - (i * 30), display_str)

        glMatrixMode(GL_PROJECTION); glPopMatrix()
        glMatrixMode(GL_MODELVIEW); glPopMatrix()
    ################

    def init(self, _argc, _argv, camera_model, fx, fy, cx, cy, distortion, res, testerid, delay_sec, condition, exp_condition): # _params = sl.CameraParameters
        self._argc = _argc
        self._argv = _argv
        self.camera_model = camera_model
        self.fx = fx
        self.fy = fy
        self.cx = cx
        self.cy = cy
        self.distortion = distortion
        self.res = res
        self.testerid = testerid
        self.condition = condition
        self.exp_condition = exp_condition  # 実験条件区分 (A, B, C)
        self.delay_sec = delay_sec
        self.display_count = 0

        glutInit(_argc, _argv)  # GLUTの初期化
        wnd_w = res.width
        wnd_h = res.height
        frame = np.zeros((wnd_h, wnd_w, 3), dtype=np.uint8)  # 0 で初期化された ndarray を生成
        self.camera.init(fx, fy, cx, cy, distortion, res)
        self.flag = True

        glutInitWindowSize(wnd_w, wnd_h)
        glutInitWindowPosition(int(wnd_w*0.05), int(wnd_h*0.05))

        glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)  # ウィンドウのカラーモデルやバッファの設定
        '''
        定数	            解説
        GLUT_RGBA	        RGBA モード GLUT_RGBA も GLUT_INDEX も記述されないときのデフォルト
        GLUT_RGB	        GLUT_RGBA と同じ
        GLUT_INDEX	        カラーインデックスモード GLUT_RGBA も記述された場合に上書きする
        GLUT_SINGLE	        シングルバッファモード GLUT_DOUBLE も GLUT_SINGLE も記述されていない場合のデフォルト
        GLUT_DOUBLE	        ダブルバッファモード GLUT_SINGLE も記述されていた場合に上書きする
        GLUT_ACCUM	        アキュムレーション バッファ
        GLUT_ALPHA	        カラーバッファにアルファ成分を加えること
        GLUT_DEPTH	        デプス(Z)バッファを加えること
        GLUT_STENCIL	    ステンシル・バッファを加えること
        GLUT_MULTISAMPLE	マルチサンプリングのサポート マルチサンプリングが利用できない場合は無視される
                            ※マルチサンプリングを可能とするためには OpenGL のクライアントとサーバーの両方が
                            GLX_SAMPLE_SGIS エクステンションをサポートしていなければならない
        GLUT_STEREO	        ステレオ・ウィンドウビットマスク
        '''
        glutCreateWindow("Not Feel Delay")
        glutFullScreen()
        glutSetCursor(GLUT_CURSOR_NONE)
        '''
        glutSetCursor(GLUT_CURSOR_INHERIT)
        glutPositionWindow(int(wnd_w*0.05), int(wnd_h*0.05))
        glutReshapeWindow(wnd_w, wnd_h)
        '''
        glViewport(0, 0, wnd_w, wnd_h)

        glutSetOption(GLUT_ACTION_ON_WINDOW_CLOSE,
                      GLUT_ACTION_CONTINUE_EXECUTION)
        '''
        GLUT_ACTION_ON_WINDOW_CLOSE
        GLUT_ACTION_EXIT（デフォルト値）
        GLUT_ACTION_GLUTMAINLOOP_RETURNS
        GLUT_ACTION_CONTINUE_EXECUTION
        '''
        glEnable(GL_DEPTH_TEST)  # さまざまな OpenGL グラフィックス機能を有効 glEnabe()
        
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)  # 新しい色と現在の色をどのように組み合わせるかを決定

        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)  # アンチエイリアス処理のクオリティを選択
        '''
        定数	                        意味
        GL_FOG_HINT	                    ファグ計算の精度を示します
        GL_LINE_SMOOTH_HINT	            アンチエイリアス処理された線のサンプリングを示します
        GL_PERSPECTIVE_CORRECTION_HINT	カラーとテクスチャ座標の補間精度を示します
        GL_POINT_SMOOTH_HINT	        アンチエイリアス処理された点のサンプリングを示します
        GL_POLYGON_SMOOTH_HINT	        アンチエイリアス処理されたポリゴンのサンプリングを示します

        定数	        意味
        GL_FASTEST	    最も効率的なオプション
        GL_NICEST	    最も正確で、最高品質のオプション
        GL_DONT_CARE	オプションを選択しない
        '''
        # Compile and create the shader for 3D objects
        self.shader_image = Shader(VERTEX_SHADER, FRAGMENT_SHADER)
        self.shader_image_MVP = glGetUniformLocation(self.shader_image.get_program_id(), "u_mvpMatrix")  # uniform 変数の location を取得
        
        self.shader_pc = Shader(POINTCLOUD_VERTEX_SHADER, POINTCLOUD_FRAGMENT_SHADER)
        self.shader_pc_MVP = glGetUniformLocation(self.shader_pc.get_program_id(), "u_mvpMatrix")
        
        self.bckgrnd_clr = np.array([123/255., 123/255., 123/255.])  # 点群の取れていない箇所の背景色

        # カメラモデルごとに表示するモデルの見た目を指定
        if(camera_model == sl.MODEL.ZED):
            for i in range(0, zm.NB_ALLUMINIUM_TRIANGLES * 3, 3):
                for j in range(3):
                    index = int(zm.alluminium_triangles[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices[index * 3], zm.vertices[index * 3 + 1], zm.vertices[index * 3 + 2]], [zm.ALLUMINIUM_COLOR.r, zm.ALLUMINIUM_COLOR.g, zm.ALLUMINIUM_COLOR.b] )

            for i in range(0, zm.NB_DARK_TRIANGLES * 3, 3):
                for j in range(3):
                    index = int(zm.dark_triangles[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices[index * 3], zm.vertices[index * 3 + 1], zm.vertices[index * 3 + 2]], [zm.DARK_COLOR.r, zm.DARK_COLOR.g, zm.DARK_COLOR.b] )
        elif(camera_model == sl.MODEL.ZED_M):
            for i in range(0, zm.NB_AL_ZEDM_TRI * 3, 3):
                for j in range(3):
                    index = int(zm.al_triangles_m[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices_m[index * 3], zm.vertices_m[index * 3 + 1], zm.vertices_m[index * 3 + 2]], [zm.ALLUMINIUM_COLOR.r, zm.ALLUMINIUM_COLOR.g, zm.ALLUMINIUM_COLOR.b] )

            for i in range(0, zm.NB_DARK_ZEDM_TRI * 3, 3):
                for j in range(3):
                    index = int(zm.dark_triangles_m[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices_m[index * 3], zm.vertices_m[index * 3 + 1], zm.vertices_m[index * 3 + 2]], [zm.DARK_COLOR.r, zm.DARK_COLOR.g, zm.DARK_COLOR.b] )

            for i in range(0, zm.NB_GRAY_ZEDM_TRI * 3, 3):
                for j in range(3):
                    index = int(zm.gray_triangles_m[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices_m[index * 3], zm.vertices_m[index * 3 + 1], zm.vertices_m[index * 3 + 2]], [zm.GRAY_COLOR.r, zm.GRAY_COLOR.g, zm.GRAY_COLOR.b] )

            for i in range(0, zm.NB_YELLOW_ZEDM_TRI * 3, 3):
                for j in range(3):
                    index = int(zm.yellow_triangles_m[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices_m[index * 3], zm.vertices_m[index * 3 + 1], zm.vertices_m[index * 3 + 2]], [zm.YELLOW_COLOR.r, zm.YELLOW_COLOR.g, zm.YELLOW_COLOR.b] )

        elif(camera_model == sl.MODEL.ZED2):
            for i in range(0, zm.NB_ALLUMINIUM_TRIANGLES * 3, 3):
                for j in range(3):
                    index = int(zm.alluminium_triangles[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices[index * 3], zm.vertices[index * 3 + 1], zm.vertices[index * 3 + 2]], [zm.DARK_COLOR.r, zm.DARK_COLOR.g, zm.DARK_COLOR.b] )

            for i in range(0, zm.NB_DARK_TRIANGLES * 3, 3):
                for j in range(3):
                    index = int(zm.dark_triangles[i + j] - 1)
                    self.zedModel.add_point_clr([zm.vertices[index * 3], zm.vertices[index * 3 + 1], zm.vertices[index * 3 + 2]], [zm.GRAY_COLOR.r, zm.GRAY_COLOR.g, zm.GRAY_COLOR.b] )
        self.zedModel.set_drawing_type(GL_TRIANGLES)
        self.zedModel.push_to_GPU()

        self.point_cloud.init(res)
        self.point_cloud.set_drawing_type(GL_POINTS)
        
        # Register GLUT callback functions
        #glutDisplayFunc(self.drawpoint_callback)
        #glutDisplayFunc(self.drawrgb_callback)
        glutDisplayFunc(self.display_callback)  # ディスプレイコールバックの登録
        glutIdleFunc(self.idle)  # 待ち時間を有効利用して計算処理等を行う
        glutKeyboardFunc(self.keyPressedCallback)
        glutKeyboardUpFunc(self.keyboardUp)
        glutCloseFunc(self.close_func)  # 登録した関数をプログラム終了時に呼び出す
        glutMouseFunc(self.on_mouse)
        glutMotionFunc(self.on_mousemove)  # マウスのドラッグを検出
        glutReshapeFunc(self.on_resize)  # 登録した関数をウィンドウ変形時に呼び出す
        
        self.available = True

        self.cli = InetClient()

        """
        # ▼▼▼▼▼ 以下を追加 ▼▼▼▼▼
        # 1. 定数を設定
        self.h = 0.26  # カメラの高さ (m)
        self.theta_rad = math.radians(30) # 視野角の半分(ラジアン)

        # 2. 遅延時間tを記録するCSVファイルを作成
        delay_filename = f'NFD_{testerid}_{condition}_DELAY.csv'
        try:
            # ファイルを書き込みモードで開く
            self.delay_file = open(delay_filename, 'w', newline='', encoding='utf-8')
            # CSV書き込み用のwriterオブジェクトを作成
            self.delay_writer = csv.writer(self.delay_file)
            # ヘッダー行を書き込む
            self.delay_writer.writerow(['timestamp', 'velocity_mps', 'delay_t_sec'])
            print(f"遅延時間の記録を開始しました: {delay_filename}")
        except IOError as e:
            print(f"エラー: CSVファイル {delay_filename} を開けませんでした: {e}")
            self.delay_file = None # ファイルが開けなかった場合はNoneにしておく
        # ▲▲▲▲▲ 追加ここまで ▲▲▲▲▲
        """
        

    def is_available(self):  # 毎回呼ばれる関数
        self.cli.send(self.sendchar)

        """
        # ▼▼▼▼▼ 以下を追加 ▼▼▼▼▼
        # ファイルが正常に開かれている場合のみ処理を行う
        if self.delay_file:
            # 1. ロボットから受信した直進速度を取得
            v = self.cli.vvel[0] # vvel[0]が直進速度

            # 2. 速度がゼロより大きい場合のみ遅延tを計算して書き込む
            #    (ゼロ除算エラーを避けるため)
            if v > 0.001: 
                try:
                    # 3. 遅延時間tの計算
                    t = self.h / (v * math.tan(self.theta_rad))
                    
                    # 4. 現在時刻、速度、計算した遅延tをCSVに書き込む
                    current_time = time.time()
                    self.delay_writer.writerow([current_time, v, t])
                except Exception as e:
                    # 計算や書き込み中に万が一エラーが起きてもプログラムが落ちないようにする
                    print(f"CSVへの書き込みエラー: {e}")
        # ▲▲▲▲▲ 追加ここまで ▲▲▲▲▲

        # ▼▼▼▼▼ この行を追加 ▼▼▼▼▼
        # 先頭の'\r'は行を上書きする制御文字で、コンソールがログで溢れるのを防ぎます。
        #print(f"\rロボット速度 -> 直進: {self.cli.vvel[0]:.2f} m/s, 回転: {self.cli.vvel[1]:.2f} rad/s", end="")
        # ▲▲▲▲▲ この行を追加 ▲▲▲▲▲
        """

        '''
        print("keypr: w = " + str(self.keypr_w).rjust(2, " ") + "   q = " + str(self.keypr_q).rjust(2, " ") + "   e = " + str(self.keypr_e).rjust(2, " ") 
        + "   s = " + str(self.keypr_s).rjust(2, " ") + "   a = " + str(self.keypr_a).rjust(2, " ") + "   d = " + str(self.keypr_d).rjust(2, " ") 
        + "   x = " + str(self.keypr_x).rjust(2, " ") + "   z = " + str(self.keypr_z).rjust(2, " ") + "   c = " + str(self.keypr_c).rjust(2, " "))
        print("keyup: w = " + str(self.keyup_w).rjust(2, " ") + "   q = " + str(self.keyup_q).rjust(2, " ") + "   e = " + str(self.keyup_e).rjust(2, " ") 
        + "   s = " + str(self.keyup_s).rjust(2, " ") + "   a = " + str(self.keyup_a).rjust(2, " ") + "   d = " + str(self.keyup_d).rjust(2, " ") 
        + "   x = " + str(self.keyup_x).rjust(2, " ") + "   z = " + str(self.keyup_z).rjust(2, " ") + "   c = " + str(self.keyup_c).rjust(2, " "))
        '''
        if self.available:
            if time.time() - self.start_time > self.delay_sec:
                self.cli.coordr[0] = self.cli.coord_x.pop(0)
                self.cli.coordr[1] = self.cli.coord_y.pop(0)
                self.cli.coordr[2] = self.cli.coord_z.pop(0)
                self.cli.quatr[0] = self.cli.quat_x.pop(0)
                self.cli.quatr[1] = self.cli.quat_y.pop(0)
                self.cli.quatr[2] = self.cli.quat_z.pop(0)
                self.cli.quatr[3] = self.cli.quat_w.pop(0)
                self.cli.rvel[0] = self.cli.vel_l.pop(0)
                self.cli.rvel[1] = self.cli.vel_a.pop(0)
            glutMainLoopEvent()
        return self.available

    def updateData(self, pc):
        self.mutex.acquire()
        self.point_cloud.setPoints(pc)
        self.mutex.release()
        #print(self.camera.position_.get())

    def updateImg(self, img):
        self.frame = img

    def idle(self):  # idleって名前の関数だけど全く呼ばれてない？
        if self.available:
            glutPostRedisplay()  # レンダリング情報の変更をウィンドウに表示されている画像に反映
    
    def exit(self):
        if self.available:
            self.available = False

    def close_func(self):
        if self.available:
            self.available = False
            self.cli.close()
            # ▼▼▼▼▼ 以下を追加 ▼▼▼▼▼
            # プログラム終了時にCSVファイルを閉じる
            if hasattr(self, 'delay_file') and self.delay_file:
                self.delay_file.close()
                print("遅延時間のCSVファイルを保存しました。")
            # ▲▲▲▲▲ 追加ここまで ▲▲▲▲▲
            #q.question(self.testerid, self.condition)
    
    def keyboardUp(self, key, x, y):
        self.sendchar = b' '
        if ord(key) == 119:  # 'w'
            self.keyup_w = self.keyup_w + 1
        elif ord(key) == 113:  # 'q'
            self.keyup_q = self.keyup_q + 1
        elif ord(key) == 101:  # 'e'
            self.keyup_e = self.keyup_e + 1
        elif ord(key) == 115:  # 's'
            self.keyup_s = self.keyup_s + 1
        elif ord(key) == 97:  # 'a'
            self.keyup_a = self.keyup_a + 1
        elif ord(key) == 100:  # 'd'
            self.keyup_d = self.keyup_d + 1
        elif ord(key) == 120:  # 'x'
            self.keyup_x = self.keyup_x + 1
        elif ord(key) == 122:  # 'z'
            self.keyup_z = self.keyup_z + 1
        elif ord(key) == 99:  # 'c'
            self.keyup_c = self.keyup_c + 1

    def keyPressedCallback(self, key, x, y):
        #print(ord(key))
        if ord(key) == 27:  # 'ESC'
            '''
            print("keypr: w = " + str(self.keypr_w).rjust(2, " ") + "   q = " + str(self.keypr_q).rjust(2, " ") + "   e = " + str(self.keypr_e).rjust(2, " ") 
            + "   s = " + str(self.keypr_s).rjust(2, " ") + "   a = " + str(self.keypr_a).rjust(2, " ") + "   d = " + str(self.keypr_d).rjust(2, " ") 
            + "   x = " + str(self.keypr_x).rjust(2, " ") + "   z = " + str(self.keypr_z).rjust(2, " ") + "   c = " + str(self.keypr_c).rjust(2, " "))
            print("keyup: w = " + str(self.keyup_w).rjust(2, " ") + "   q = " + str(self.keyup_q).rjust(2, " ") + "   e = " + str(self.keyup_e).rjust(2, " ") 
            + "   s = " + str(self.keyup_s).rjust(2, " ") + "   a = " + str(self.keyup_a).rjust(2, " ") + "   d = " + str(self.keyup_d).rjust(2, " ") 
            + "   x = " + str(self.keyup_x).rjust(2, " ") + "   z = " + str(self.keyup_z).rjust(2, " ") + "   c = " + str(self.keyup_c).rjust(2, " "))
            '''
            log_filename = 'NFD_' + str(self.testerid) + '_' + str(self.exp_condition) + '_KEY.csv'
            f2 = open(log_filename, 'a', newline='')
            #f2 = open('NFD_' + str(self.testerid) + '_' + str(self.condition) + '_KEY.csv', 'a', newline='')
            # data = [
            # 'press_w', 'press_q', 'press_e', 'press_s', 'press_a', 'press_d', 'press_x', 'press_z', 'press_c', 
            # 'up_w', 'up_q', 'up_e', 'up_s', 'up_a', 'up_d', 'up_x', 'up_z', 'up_c']
            data = [
            self.keypr_w, self.keypr_q, self.keypr_e, self.keypr_s, self.keypr_a, self.keypr_d, self.keypr_x, self.keypr_z, self.keypr_c, 
            self.keyup_w, self.keyup_q, self.keyup_e, self.keyup_s, self.keyup_a, self.keyup_d, self.keyup_x, self.keyup_z, self.keyup_c]
            writer = csv.writer(f2)
            writer.writerow(data)
            f2.close()
            print(log_filename + ' is outputed')
            final_log_name = 'NFD_' + str(self.testerid) + '_' + str(self.exp_condition) + '_LOG.csv'
            os.rename('NFD_LOG.csv', final_log_name)
            print(final_log_name + ' is outputed')
            self.close_func()
            
        # ▼▼▼ 追加：Enterキー(13)の検知 ▼▼▼
        elif ord(key) == 13: 
            self.enter_event_flag = True
            print(">>> [EVENT] Enterキーが押されました")
        # ▲▲▲ 追加ここまで ▲▲▲
        
        elif ord(key) == 112:  # 'p'
            if self.lock == False:
                self.pointsize = 3
                print('[ PointCloud ]')
                self.condition = 'P'
                self.camera = CameraGL()
                self.camera.init(self.fx, self.fy, self.cx, self.cy, self.distortion, self.res)
                glutDisplayFunc(self.drawpoint_callback)
        elif ord(key) == 114:  # 'r'
            if self.lock == False:
                self.pointsize = 3
                print('[ RGB ]')
                self.condition = 'R'
                self.camera = CameraGL()
                self.camera.init(self.fx, self.fy, self.cx, self.cy, self.distortion, self.res)
                glutDisplayFunc(self.drawrgb_callback)
        elif ord(key) == 117:  # 'u'
            if self.lock == False:
                self.alpha = 1.0
                self.pointsize = 3
                print('[ NotFeelDelay ]')
                self.condition = 'U'
                self.camera = CameraGL()
                self.camera.init(self.fx, self.fy, self.cx, self.cy, self.distortion, self.res)
                glutDisplayFunc(self.drawnfd_callback)
        elif ord(key) == 119:  # 'w'
            self.sendchar = b'w'
            self.keypr_w = self.keypr_w + 1
            if self.pointsize < 11:
                self.pointsize = 10
            else :
                self.pointsize = self.pointsize + 1
        elif ord(key) == 113:  # 'q'
            self.sendchar = b'q'
            self.keypr_q = self.keypr_q + 1
            if self.pointsize < 11:
                self.pointsize = 10
            else :
                self.pointsize = self.pointsize + 1
        elif ord(key) == 101:  # 'e'
            self.sendchar = b'e'
            self.keypr_e = self.keypr_e + 1
            if self.pointsize < 11:
                self.pointsize = 10
            else :
                self.pointsize = self.pointsize + 1
        elif ord(key) == 115:  # 's'
            self.sendchar = b's'
            self.keypr_s = self.keypr_s + 1
            if self.pointsize > 4:
                self.pointsize = self.pointsize - 1
            else :
                self.pointsize = 3
        elif ord(key) == 97:  # 'a'
            self.sendchar = b'a'
            self.keypr_a = self.keypr_a + 1
        elif ord(key) == 100:  # 'd'
            self.sendchar = b'd'
            self.keypr_d = self.keypr_d + 1
        elif ord(key) == 120:  # 'x'
            self.sendchar = b'x'
            self.keypr_x = self.keypr_x + 1
            if self.pointsize > 4:
                self.pointsize = self.pointsize - 1
            else :
                self.pointsize = 3
        elif ord(key) == 122:  # 'z'
            self.sendchar = b'z'
            self.keypr_z = self.keypr_z + 1
            if self.pointsize > 4:
                self.pointsize = self.pointsize - 1
            else :
                self.pointsize = 3
        elif ord(key) == 99:  # 'c'
            self.sendchar = b'c'
            self.keypr_c = self.keypr_c + 1
            if self.pointsize > 4:
                self.pointsize = self.pointsize - 1
            else :
                self.pointsize = 3
        elif ord(key) == 108:  # 'l'
            self.sendchar = b'l'
            if self.lock == True:
                self.lock = False
                print("[ Unlocked ]")
            else :
                self.lock = True
                print("[ Locked ]")
        elif ord(key) == 102:  # 'f'
            if self.lock == False:
                self.sendchar = b'f'
        elif ord(key) == 118:  # 'v'
            if self.lock == False:
                self.sendchar = b'v'
        elif ord(key) == 109:  # 'm'
            self.sendchar = b'm'
            self.checkcount = self.checkcount + 1
            print("[ Checked: " + str(self.checkcount) + " ]")
    
    def on_mouse(self,*args,**kwargs):
        (key,Up,x,y) = args
        if key==0:
            self.mouse_button[0] = (Up == 0)
        elif key==2 :
            self.mouse_button[1] = (Up == 0)  
        elif(key == 3):
            self.wheelPosition = self.wheelPosition + 1
        elif(key == 4):
            self.wheelPosition = self.wheelPosition - 1
        
        self.mouseCurrentPosition = [x, y]
        self.previousMouseMotion = [x, y]
        
    def on_mousemove(self,*args,**kwargs):
        (x,y) = args
        self.mouseMotion[0] = x - self.previousMouseMotion[0]
        self.mouseMotion[1] = y - self.previousMouseMotion[1]
        self.previousMouseMotion = [x, y]
        glutPostRedisplay()

    def on_resize(self,Width,Height):
        glViewport(0, 0, Width, Height)
        self.camera.setProjection(Height / Width)

    def display_callback(self):
        if self.flag == True:
            self.drawrgb_callback()
            if self.display_count < 3:
                self.display_count = self.display_count + 1
            if self.display_count == 2:
                pyautogui.click(960, 540)
                pyautogui.press("l")
                pyautogui.press(self.condition)
                pyautogui.press("l")

        else :
            self.drawpoint_callback()

    def drawpoint_callback(self):
        if self.available:
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glClearColor(self.bckgrnd_clr[0], self.bckgrnd_clr[1], self.bckgrnd_clr[2], 1.)

            self.mutex.acquire()
            self.update()

            self.drawpoint()
            self.mutex.release()  

            glutSwapBuffers()
            glutPostRedisplay()

    def drawrgb(self):
        h, w = self.frame.shape[:2]
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, w, h, 0, GL_RGB, GL_UNSIGNED_BYTE, self.frame)  # メモリ上の２次元画像をテクスチャに割り当て
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        #glColor3f(1.0, 1.0, 1.0)  # これから描画するものの色を指定

        #glDrawPixels(frame.shape[1], frame.shape[0], GL_RGB,GL_UNSIGNED_BYTE, frame)
        # Enable texture map
        glEnable(GL_TEXTURE_2D)
        # Set texture map method
        # テクスチャを拡大・縮小する方法の指定
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        # draw square
        glBegin(GL_QUADS)  # 頂点データを指定
        glTexCoord2d(0.0, 1.0)
        glVertex3d(-1.0, -1.0,  0.0)
        glTexCoord2d(1.0, 1.0)
        glVertex3d( 1.0, -1.0,  0.0)
        glTexCoord2d(1.0, 0.0)
        glVertex3d( 1.0,  1.0,  0.0)
        glTexCoord2d(0.0, 0.0)
        glVertex3d(-1.0,  1.0,  0.0)
        glEnd()  # 頂点を記述する処理を終了

    def drawrgb_callback(self):
        if self.available:
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)  # 指定したバッファを特定の色で消去
            '''
            定数	                解説
            GL_COLOR_BUFFER_BIT	    カラー バッファ
            GL_DEPTH_BUFFER_BIT	    デプス バッファ
            GL_ACCUM_BUFFER_BIT	    アキュムレーション バッファ
            GL_STENCIL_BUFFER_BIT	ステンシル バッファ
            '''
            glClearColor(self.bckgrnd_clr[0], self.bckgrnd_clr[1], self.bckgrnd_clr[2], 1.)  # バッファを初期化するカラー情報を指定

            glColor4f(1.0 , 1.0 , 1.0 , 1.0)
            self.drawrgb()

            glFlush()  # コマンドの実行を強制して一定時間内に処理を返す

            self.draw_terrain_info() # この行のみ追加

            glutSwapBuffers()  # ダブルバッファリングを使うときに2つの画面の入れ換え
            glutPostRedisplay()

    def drawnfd_callback(self):
        if self.available:
            if  (self.cli.coordr[0] == self.cli.coordv[0] and self.cli.coordr[1] == self.cli.coordv[1] 
                and self.cli.coordr[2] == self.cli.coordv[2] and self.cli.quatr[0] == self.cli.quatv[0] 
                and self.cli.quatr[1] == self.cli.quatv[1] and self.cli.quatr[2] == self.cli.quatv[2] and self.cli.quatr[3] == self.cli.quatv[3]):
                
                self.pointsize = 3

                if self.alpha < 1.0:
                    glClear(GL_COLOR_BUFFER_BIT)
                    glColor4f(1.0 , 1.0 , 1.0 , self.alpha)
                    self.drawrgb()
                    glClear(GL_DEPTH_BUFFER_BIT)
                    self.mutex.acquire()
                    self.update()
                    self.drawpoint()
                    self.mutex.release() 
                    #glFlush()
                    glutSwapBuffers()  # ダブルバッファリングを使うときに2つの画面の入れ換え
                    glutPostRedisplay()
                    #self.alpha += 0.05
                    self.alpha += 0.2
                    glutPostRedisplay()
                    glEnable(GL_BLEND)
                    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

                else:
                    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)  # 指定したバッファを特定の色で消去
                    '''
                    定数	                解説
                    GL_COLOR_BUFFER_BIT	    カラー バッファ
                    GL_DEPTH_BUFFER_BIT	    デプス バッファ
                    GL_ACCUM_BUFFER_BIT	    アキュムレーション バッファ
                    GL_STENCIL_BUFFER_BIT	ステンシル バッファ
                    '''
                    glClearColor(self.bckgrnd_clr[0], self.bckgrnd_clr[1], self.bckgrnd_clr[2], 1.)  # バッファを初期化するカラー情報を指定

                    glColor4f(1.0 , 1.0 , 1.0 , 1.0)
                    self.drawrgb()

                    glFlush()  # コマンドの実行を強制して一定時間内に処理を返す
                    glutSwapBuffers()  # ダブルバッファリングを使うときに2つの画面の入れ換え
                    glutPostRedisplay()
                
            else:
                self.alpha = 0.0
                glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
                glClearColor(self.bckgrnd_clr[0], self.bckgrnd_clr[1], self.bckgrnd_clr[2], 1.)

                self.mutex.acquire()
                self.update()

                self.drawpoint()
                self.mutex.release()  

                glutSwapBuffers()
                glutPostRedisplay()

    def update(self):
        if(self.mouse_button[0]):  # 左クリックによる視点回転
            r = sl.Rotation()
            #print('r = ' + str(r))
            vert=self.camera.vertical_
            #print('vert = ' + str(vert))
            tmp = vert.get()
            #print('tmp = ' + str(tmp))
            vert.init_vector(tmp[0] * 1.,tmp[1] * 1., tmp[2] * 1.)
            r.init_angle_translation(self.mouseMotion[0] * 0.002, vert)
            #print('self.mouseMotion[0] = ' + str(self.mouseMotion[0]))
            self.camera.rotate(r)

            r.init_angle_translation(self.mouseMotion[1] * 0.002, self.camera.right_)
            #print('self.mouseMotion[1] = ' + str(self.mouseMotion[1]))
            self.camera.rotate(r)
        
        if(self.mouse_button[1]):  # 右クリックによる視点移動
            t = sl.Translation()
            tmp = self.camera.right_.get()
            scale = self.mouseMotion[0] * 0.01
            t.init_vector(tmp[0] * scale, tmp[1] * scale, tmp[2] * scale)
            self.camera.translate(t)
            
            tmp = self.camera.up_.get()
            scale = self.mouseMotion[1] * 0.01
            t.init_vector(tmp[0] * scale, tmp[1] * scale, tmp[2] * scale)
            self.camera.translate(t)

        if (self.wheelPosition != 0):  # ホイール回転による視点移動
            t = sl.Translation()  
            tmp = self.camera.forward_.get()
            scale = self.wheelPosition * -0.1
            t.init_vector(tmp[0] * scale, tmp[1] * scale, tmp[2] * scale)
            self.camera.translate(t)

        self.camera.update()

        self.mouseMotion = [0., 0.]
        self.wheelPosition = 0

    def drawpoint(self):
        # vpMatrix = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0] 16x1
        vpMatrix = self.camera.getViewProjectionMatrix()
        glUseProgram(self.shader_image.get_program_id())  # 指定したプログラムオブジェクトを描画に使用
        glUniformMatrix4fv(self.shader_image_MVP, 1, GL_TRUE,  (GLfloat * len(vpMatrix))(*vpMatrix))    
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        #self.zedModel.draw()  # ZED2の3Dモデルを表示
        glUseProgram(0)
        
        glUseProgram(self.shader_pc.get_program_id())

        reshaped_vpMatrix = np.reshape(vpMatrix, [4,4])
        # ROS 前x0 左y1 上z2, GL 前z2 右x0 上y1

        cvx = self.cli.coordv[1]*-1
        cvy = self.cli.coordv[2]*1
        cvz = self.cli.coordv[0]*-1
        vtrans = np.matrix([
            [1,0,0,cvx],
            [0,1,0,cvy],
            [0,0,1,cvz],
            [0,0,0,1],
        ])
        qvx = self.cli.quatv[1]*-1
        qvy = self.cli.quatv[2]*1
        qvz = self.cli.quatv[0]*-1
        qvw = self.cli.quatv[3]
        vrot = np.matrix([
            [
                2*qvw**2+2*qvx**2-1, 
                2*qvx*qvy-2*qvz*qvw, 
                2*qvx*qvz+2*qvy*qvw, 
                0
            ],
            [
                2*qvx*qvy+2*qvz*qvw, 
                2*qvw**2+2*qvy**2-1, 
                2*qvy*qvz-2*qvx*qvw, 
                0
            ],
            [
                2*qvx*qvz-2*qvy*qvw, 
                2*qvy*qvz+2*qvx*qvw, 
                2*qvw**2+2*qvz**2-1, 
                0
            ],
            [
                0, 
                0, 
                0, 
                1
            ]
        ])
        view_matrix = np.linalg.inv(vtrans @ vrot)

        crx = self.cli.coordr[1]*-1
        cry = self.cli.coordr[2]*1
        crz = self.cli.coordr[0]*-1
        rtrans = np.matrix([
            [1,0,0,crx],
            [0,1,0,cry],
            [0,0,1,crz],
            [0,0,0,1],
        ])
        qrx = self.cli.quatr[1]*-1
        qry = self.cli.quatr[2]*1
        qrz = self.cli.quatr[0]*-1
        qrw = self.cli.quatr[3]
        rrot = np.matrix([
            [
                2*qrw**2+2*qrx**2-1, 
                2*qrx*qry-2*qrz*qrw, 
                2*qrx*qrz+2*qry*qrw, 
                0
            ],
            [
                2*qrx*qry+2*qrz*qrw, 
                2*qrw**2+2*qry**2-1, 
                2*qry*qrz-2*qrx*qrw, 
                0
            ],
            [
                2*qrx*qrz-2*qry*qrw, 
                2*qry*qrz+2*qrx*qrw, 
                2*qrw**2+2*qrz**2-1, 
                0
            ],
            [
                0, 
                0, 
                0, 
                1
            ]
        ])
        model_matrix = rtrans @ rrot

        final_matrix = reshaped_vpMatrix @ view_matrix @ model_matrix
        final_matrix = np.reshape(final_matrix, [16,1])

        '''
        print('final')
        print(final_matrix)
        print('\n')
        print('vpMatrix')
        print(vpMatrix)
        print('\n')
        print('reshaped')
        print(reshaped_vpMatrix)
        print('\n')
        print('rtrans')
        print(rtrans)
        print('\n')
        print('vtrans')
        print(vtrans)
        print('\n')
        print('rrot')
        print(rrot)
        print('\n')
        print('vrot')
        print(vrot)
        print('\n')
        '''

        #glUniformMatrix4fv(self.shader_pc_MVP, 1, GL_TRUE,  (GLfloat * len(vpMatrix))(*vpMatrix))  # 行列を GPU へアップロード
        glUniformMatrix4fv(self.shader_pc_MVP, 1, GL_TRUE,  (GLfloat * len(final_matrix))(*final_matrix))  # 行列を GPU へアップロード

        #glPointSize(3.)  # 点群の大きさ
        glPointSize(self.pointsize)  # 点群の大きさ
        self.point_cloud.draw()
        glUseProgram(0)  # 0 を指定することでどのプログラムオブジェクトも使用しない
        
class CameraGL:
    def __init__(self):
        self.ORIGINAL_FORWARD = sl.Translation()
        self.ORIGINAL_FORWARD.init_vector(0,0,1)
        self.ORIGINAL_UP = sl.Translation()
        self.ORIGINAL_UP.init_vector(0,1,0)
        self.ORIGINAL_RIGHT = sl.Translation()
        self.ORIGINAL_RIGHT.init_vector(1,0,0)
        self.znear = 0.3  # ZED2最短距離
        self.zfar = 40.  # ZED2最長距離
        #self.horizontalFOV = 70.  # 水平FOV
        #self.verticalFOV = self.horizontalFOV * 70 / 110  # 垂直FOV(新定義)
        self.orientation_ = sl.Orientation()
        self.position_ = sl.Translation()
        self.forward_ = sl.Translation()
        self.up_ = sl.Translation()
        self.right_ = sl.Translation()
        self.vertical_ = sl.Translation()
        self.vpMatrix_ = sl.Matrix4f()
        self.offset_ = sl.Translation()
        #self.offset_.init_vector(0,0,5)  # ZED Modelを画面内に映すオフセット
        self.offset_.init_vector(0,0,0)
        self.projection_ = sl.Matrix4f()
        self.projection_.set_identity()
        self.position_.init_vector(0., 0., 0.)
        tmp = sl.Translation()
        tmp.init_vector(0, 0, -.1)
        tmp2 = sl.Translation()
        tmp2.init_vector(0, 1, 0)
        self.setDirection(tmp, tmp2)
        #self.setProjection(1.78)
    
    def init(self, fx, fy, cx, cy, distortion, res):
        self.fovx = 0 
        self.fovy = 0
        self.fx = fx
        self.fy = fy
        self.cx = cx
        self.cy = cy
        self.distortion = distortion
        self.width = res.width
        self.height = res.height
        self.setProjection(1.78)

    def update(self): 
        dot_ = sl.Translation.dot_translation(self.vertical_, self.up_)
        if(dot_ < 0.):
            tmp = self.vertical_.get()
            self.vertical_.init_vector(tmp[0] * -1.,tmp[1] * -1., tmp[2] * -1.)
        transformation = sl.Transform()

        tmp_position = self.position_.get()
        tmp = (self.offset_ * self.orientation_).get()
        new_position = sl.Translation()
        new_position.init_vector(tmp_position[0] + tmp[0], tmp_position[1] + tmp[1], tmp_position[2] + tmp[2])
        transformation.init_orientation_translation(self.orientation_, new_position)
        transformation.inverse()
        self.vpMatrix_ = self.projection_ * transformation
        
    def setProjection(self, im_ratio):  # FOV設定
        #print('setProjection is called')
        self.fovx = 2 * math.atan(self.width / (2 * self.fx))
        self.fovy = 2 * math.atan(self.height / (2 * self.fy))
        self.projection_[(0,0)] = 1. / math.tan(self.fovx * .5)
        self.projection_[(1,1)] = 1. / math.tan(self.fovy * .5)
        self.projection_[(2,2)] = -(self.zfar + self.znear) / (self.zfar - self.znear)
        self.projection_[(3,2)] = -1.
        self.projection_[(2,3)] = -(2. * self.zfar * self.znear) / (self.zfar - self.znear)
        self.projection_[(3,3)] = 0.

        self.projection_[(0,2)] = 1 - 2 * (self.cx / self.width)
        self.projection_[(1,2)] = 2 * (self.cy / self.height) - 1
        #print(self.projection_[(0,2)])
        #print(self.projection_[(1,2)])
    
    def getViewProjectionMatrix(self):
        tmp = self.vpMatrix_.m
        vpMat = array.array('f')
        for row in tmp:
            for v in row:
                vpMat.append(v)
        return vpMat
        
    def getViewProjectionMatrixRT(self, tr):
        tmp = self.vpMatrix_
        tmp.transpose()
        tr.transpose()
        tmp =  (tr * tmp).m
        vpMat = array.array('f')
        for row in tmp:
            for v in row:
                vpMat.append(v)
        return vpMat

    def setDirection(self, dir, vert):
        dir.normalize()
        tmp = dir.get()
        dir.init_vector(tmp[0] * -1.,tmp[1] * -1., tmp[2] * -1.)
        self.orientation_.init_translation(self.ORIGINAL_FORWARD, dir)
        self.updateVectors()
        self.vertical_ = vert
        if(sl.Translation.dot_translation(self.vertical_, self.up_) < 0.):
            tmp = sl.Rotation()
            tmp.init_angle_translation(3.14, self.ORIGINAL_FORWARD)
            self.rotate(tmp)
    
    def translate(self, t):
        ref = self.position_.get()
        tmp = t.get()
        self.position_.init_vector(ref[0] + tmp[0], ref[1] + tmp[1], ref[2] + tmp[2])

    def setPosition(self, p):
        self.position_ = p

    def rotate(self, r): 
        tmp = sl.Orientation()
        tmp.init_rotation(r)
        self.orientation_ = tmp * self.orientation_
        self.updateVectors()

    def setRotation(self, r):
        self.orientation_.init_rotation(r)
        self.updateVectors()

    def updateVectors(self):
        self.forward_ = self.ORIGINAL_FORWARD * self.orientation_
        self.up_ = self.ORIGINAL_UP * self.orientation_
        right = self.ORIGINAL_RIGHT
        tmp = right.get()
        right.init_vector(tmp[0] * -1.,tmp[1] * -1., tmp[2] * -1.)
        self.right_ = right * self.orientation_
