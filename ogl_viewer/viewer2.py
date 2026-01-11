from contextvars import copy_context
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

import cv2
import pyautogui

#sys.path.append('../')
#import py37env2.mergl4 as me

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
        self.TIME = 30  # TIME / 10 sec (point -> RGB)

    def init(self, _argc, _argv, camera_model, fx, fy, cx, cy, distortion, res): # _params = sl.CameraParameters
        self._argc = _argc
        self._argv = _argv
        self.camera_model = camera_model
        self.fx = fx
        self.fy = fy
        self.cx = cx
        self.cy = cy
        self.distortion = distortion
        self.res = res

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
        glutCreateWindow("ZED Depth Sensing")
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
        glutCloseFunc(self.close_func)  # 登録した関数をプログラム終了時に呼び出す
        glutMouseFunc(self.on_mouse)
        glutMotionFunc(self.on_mousemove)  # マウスのドラッグを検出
        glutReshapeFunc(self.on_resize)  # 登録した関数をウィンドウ変形時に呼び出す
        
        self.available = True

    def is_available(self):
        if self.available:
            glutMainLoopEvent()
        return self.available

    def updateData(self, pc):
        #self.wheelPosition = me.wheelPosition
        self.mutex.acquire()
        self.point_cloud.setPoints(pc)
        self.mutex.release()
        #print(self.camera.position_.get())

    def updateImg(self, img):
        self.frame = img

    def idle(self):
        if self.available:
            glutPostRedisplay()  # レンダリング情報の変更をウィンドウに表示されている画像に反映

    def timer(self, t):
        self.alpha += 0.02
        glutPostRedisplay()
        if self.alpha > 1.0:
            #pyautogui.press('r')
            self.wheelPosition = 0
            print('RGB')
            glutDisplayFunc(self.drawrgb_callback)
            self.camera = CameraGL()
            self.camera.init(self.fx, self.fy, self.cx, self.cy, self.distortion, self.res)
        else:
            glutTimerFunc(self.TIME, self.timer, 0)
    
    def timer2(self, t):
        self.alpha -= 0.02
        glutPostRedisplay()
        if self.alpha < 0.0:
            #pyautogui.press('p')
            print('PointCloud')
            glutDisplayFunc(self.drawpoint_callback)
        else:
            glutTimerFunc(self.TIME, self.timer2, 0)
    
    def exit(self):
        
        if self.available:
            self.available = False

    def close_func(self):
        if self.available:
            self.available = False

    def keyPressedCallback(self, key, x, y):
        #print(ord(key))
        if ord(key) == 27 or ord(key) == 113:  # 'ESC'or'q'
            #print('Quit')
            self.close_func()
        if ord(key) == 112:  # 'p'
            print('PointCloud')
            glutDisplayFunc(self.drawpoint_callback)
            #self.flag = False
        if ord(key) == 114:  # 'r'
            self.wheelPosition = 0
            print('RGB')
            glutDisplayFunc(self.drawrgb_callback)
            #print(self.fx, self.fy, self.cx, self.cy, self.distortion, self.res)
            self.camera = CameraGL()
            self.camera.init(self.fx, self.fy, self.cx, self.cy, self.distortion, self.res)
            #self.flag = True
        if ord(key) == 111:  # 'o'
            print(' ↓')
            self.alpha = 0.0
            glutDisplayFunc(self.drawboth_callback)
            glutTimerFunc(self.TIME, self.timer, 0)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        if ord(key) == 116:  # 't'
            print(' ↓')
            self.alpha = 1.0
            glutDisplayFunc(self.drawboth_callback)
            glutTimerFunc(self.TIME, self.timer2, 0)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    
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

    def set_drawpoint_callback(self):
        glutDisplayFunc(self.drawpoint_callback)
    
    def set_drawrgb_callback(self):
        glutDisplayFunc(self.drawrgb_callback)

    def display_callback(self):
        if self.flag == True:
            self.drawrgb_callback()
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
            glutSwapBuffers()  # ダブルバッファリングを使うときに2つの画面の入れ換え
            glutPostRedisplay()

    def drawboth_callback(self):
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

    def update(self):
        if(self.mouse_button[0]):  # 左クリックによる視点回転
            r = sl.Rotation()
            vert=self.camera.vertical_
            tmp = vert.get()
            vert.init_vector(tmp[0] * 1.,tmp[1] * 1., tmp[2] * 1.)
            r.init_angle_translation(self.mouseMotion[0] * 0.002, vert)
            self.camera.rotate(r)

            r.init_angle_translation(self.mouseMotion[1] * 0.002, self.camera.right_)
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
        vpMatrix = self.camera.getViewProjectionMatrix()
        glUseProgram(self.shader_image.get_program_id())  # 指定したプログラムオブジェクトを描画に使用
        glUniformMatrix4fv(self.shader_image_MVP, 1, GL_TRUE,  (GLfloat * len(vpMatrix))(*vpMatrix))    
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        #self.zedModel.draw()  # ZED2の3Dモデルを表示
        glUseProgram(0)
        
        glUseProgram(self.shader_pc.get_program_id())
        glUniformMatrix4fv(self.shader_pc_MVP, 1, GL_TRUE,  (GLfloat * len(vpMatrix))(*vpMatrix))  # 行列を GPU へアップロード
        glPointSize(3.)  # 点群の大きさ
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
