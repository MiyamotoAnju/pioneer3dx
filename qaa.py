# -*- coding: UTF-8 -*-

import wx
import csv

def slider1_release(event):
    event.Skip()
    qtext2.Enable()
    ltext2.Enable()
    htext2.Enable()
    slider2.Enable()

def slider2_release(event):
    event.Skip()
    qtext3.Enable()
    ltext3.Enable()
    htext3.Enable()
    slider3.Enable()

def slider3_release(event):
    event.Skip()
    qtext4.Enable()
    ltext4.Enable()
    htext4.Enable()
    slider4.Enable()

def slider4_release(event):
    event.Skip()
    qtext5.Enable()
    ltext5.Enable()
    htext5.Enable()
    slider5.Enable()

def slider5_release(event):
    event.Skip()
    qtext6.Enable()
    ltext6.Enable()
    htext6.Enable()
    slider6.Enable()

def slider6_release(event):
    event.Skip()
    button2.Enable()

def slider1_change(event):
    obj = event.GetEventObject()
    global value1
    value1 = obj.GetValue()

def slider2_change(event):
    obj = event.GetEventObject()
    global value2
    value2 = obj.GetValue()

def slider3_change(event):
    obj = event.GetEventObject()
    global value3
    value3 = obj.GetValue()

def slider4_change(event):
    obj = event.GetEventObject()
    global value4
    value4 = obj.GetValue()

def slider5_change(event):
    obj = event.GetEventObject()
    global value5
    value5 = obj.GetValue()

def slider6_change(event):
    obj = event.GetEventObject()
    global value6
    value6 = obj.GetValue()

def button1_click(event):
    '''
    global testerid, condition
    testerid = input1.GetValue()
    condition = input2.GetValue()
    if testerid != "ここに被験者IDを入力してください": #and condition != "ここに実験条件IDを入力してください":
        qtext1.Enable()
        ltext1.Enable()
        htext1.Enable()
        slider1.Enable()
    '''
    qtext1.Enable()
    ltext1.Enable()
    htext1.Enable()
    slider1.Enable()

def button2_click(event):
    '''
    print(testerid)
    print(condition)
    print(value1)
    print(value2)
    print(value3)
    print(value4)
    print(value5)
    print(value6)
    '''
    global testerid, condition, value1, value2, value3, value4, value5, value6
    f = open('NFD_' + str(testerid) + '_' + str(condition) + '_RTLX.csv', 'a', newline='')
    # data = ['精神的要求', '身体的要求', '時間的要求', 'パフォーマンス', '努力', '不満']
    data = [value1, value2, value3, value4, value5, value6]
    writer = csv.writer(f)
    writer.writerow(data)
    f.close()
    print('NFD_' + str(testerid) + '_' + str(condition) + '_RTLX.csv is outputed')
    wx.Exit()

def question(id, con):
    global testerid, condition
    #testerid = "被験者ID"
    #condition = "実験条件ID"
    testerid = id
    condition = con

    global value1, value2, value3, value4, value5, value6
    value1 = 50
    value2 = 50
    value3 = 50
    value4 = 50
    value5 = 50
    value6 = 50
    application = wx.App()

    font = wx.Font(17, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
    #frame = wx.Frame(None, wx.ID_ANY, "被験者アンケート", size=(1000,1000), style=wx.CAPTION | wx.CLIP_CHILDREN)
    frame = wx.Frame(None, wx.ID_ANY, "被験者アンケート", size=(1000,750), style=wx.CAPTION | wx.CLIP_CHILDREN)
    frame.Center()
    p = wx.Panel(frame, wx.ID_ANY)
    p.SetFont(font)

    global ltext1, ltext2, ltext3, ltext4, ltext5, ltext6, htext1, htext2, htext3, htext4, htext5, htext6, qtext1, qtext2, qtext3, qtext4, qtext5, qtext6, slider1, slider2, slider3, slider4, slider5, slider6, button1, button2
    '''
    global input1, input2, ltext1, ltext2, ltext3, ltext4, ltext5, ltext6, htext1, htext2, htext3, htext4, htext5, htext6, qtext1, qtext2, qtext3, qtext4, qtext5, qtext6, slider1, slider2, slider3, slider4, slider5, slider6, button1, button2
    input1 = wx.TextCtrl(p, wx.ID_ANY, "ここに被験者IDを入力してください", style=wx.TE_CENTER)
    input2 = wx.TextCtrl(p, wx.ID_ANY, "ここに実験条件IDを入力してください", style=wx.TE_CENTER)
    '''
    ltext1 = wx.StaticText(p, wx.ID_ANY, "低い")
    ltext2 = wx.StaticText(p, wx.ID_ANY, "低い")
    ltext3 = wx.StaticText(p, wx.ID_ANY, "低い")
    ltext4 = wx.StaticText(p, wx.ID_ANY, "良い")
    ltext5 = wx.StaticText(p, wx.ID_ANY, "少ない")
    ltext6 = wx.StaticText(p, wx.ID_ANY, "少ない")
    htext1 = wx.StaticText(p, wx.ID_ANY, "高い", style=wx.TE_RIGHT)
    htext2 = wx.StaticText(p, wx.ID_ANY, "高い", style=wx.TE_RIGHT)
    htext3 = wx.StaticText(p, wx.ID_ANY, "高い", style=wx.TE_RIGHT)
    htext4 = wx.StaticText(p, wx.ID_ANY, "悪い", style=wx.TE_RIGHT)
    htext5 = wx.StaticText(p, wx.ID_ANY, "多い", style=wx.TE_RIGHT)
    htext6 = wx.StaticText(p, wx.ID_ANY, "多い", style=wx.TE_RIGHT)
    qtext1 = wx.StaticText(p, wx.ID_ANY, "精神的要求（どの程度の精神的・知覚的活動が要求されましたか？）")
    qtext2 = wx.StaticText(p, wx.ID_ANY, "身体的要求（どの程度の身体的活動を必要としましたか？）")
    qtext3 = wx.StaticText(p, wx.ID_ANY, "時間的要求（作業の頻度や速さから、どの程度の時間的プレッシャーを感じましたか？）")
    qtext4 = wx.StaticText(p, wx.ID_ANY, "パフォーマンス（課題の目標を達成することに、どの程度成功したと思いますか？）")
    qtext5 = wx.StaticText(p, wx.ID_ANY, "努力（課題の目標を達成するために、どの程度の努力をしなければなりませんでしたか？）")
    qtext6 = wx.StaticText(p, wx.ID_ANY, "不満（作業中にどの程度の不安・落胆・ストレス・イライラを感じましたか？）")
    slider1 = wx.Slider(p, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider2 = wx.Slider(p, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider3 = wx.Slider(p, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider4 = wx.Slider(p, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider5 = wx.Slider(p, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider6 = wx.Slider(p, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    button1 = wx.Button(p, wx.ID_ANY, "回答を開始する")
    button2 = wx.Button(p, wx.ID_ANY, "回答を終了する")

    ltext1.Disable()
    ltext2.Disable()
    ltext3.Disable()
    ltext4.Disable()
    ltext5.Disable()
    ltext6.Disable()
    htext1.Disable()
    htext2.Disable()
    htext3.Disable()
    htext4.Disable()
    htext5.Disable()
    htext6.Disable()
    qtext1.Disable()
    qtext2.Disable()
    qtext3.Disable()
    qtext4.Disable()
    qtext5.Disable()
    qtext6.Disable()
    slider1.Disable()
    slider2.Disable()
    slider3.Disable()
    slider4.Disable()
    slider5.Disable()
    slider6.Disable()
    button2.Disable()

    slider1.Bind(wx.EVT_SLIDER, slider1_change)
    slider1.Bind(wx.EVT_LEFT_UP, slider1_release)
    slider2.Bind(wx.EVT_SLIDER, slider2_change)
    slider2.Bind(wx.EVT_LEFT_UP, slider2_release)
    slider3.Bind(wx.EVT_SLIDER, slider3_change)
    slider3.Bind(wx.EVT_LEFT_UP, slider3_release)
    slider4.Bind(wx.EVT_SLIDER, slider4_change)
    slider4.Bind(wx.EVT_LEFT_UP, slider4_release)
    slider5.Bind(wx.EVT_SLIDER, slider5_change)
    slider5.Bind(wx.EVT_LEFT_UP, slider5_release)
    slider6.Bind(wx.EVT_SLIDER, slider6_change)
    slider6.Bind(wx.EVT_LEFT_UP, slider6_release)
    button1.Bind(wx.EVT_BUTTON, button1_click)
    button2.Bind(wx.EVT_BUTTON, button2_click)

    scale1 = wx.BoxSizer(wx.HORIZONTAL)
    scale1.Add(ltext1, 1)
    scale1.Add(htext1, 1)
    scale2 = wx.BoxSizer(wx.HORIZONTAL)
    scale2.Add(ltext2, 1)
    scale2.Add(htext2, 1)
    scale3 = wx.BoxSizer(wx.HORIZONTAL)
    scale3.Add(ltext3, 1)
    scale3.Add(htext3, 1)
    scale4 = wx.BoxSizer(wx.HORIZONTAL)
    scale4.Add(ltext4, 1)
    scale4.Add(htext4, 1)
    scale5 = wx.BoxSizer(wx.HORIZONTAL)
    scale5.Add(ltext5, 1)
    scale5.Add(htext5, 1)
    scale6 = wx.BoxSizer(wx.HORIZONTAL)
    scale6.Add(ltext6, 1)
    scale6.Add(htext6, 1)

    layout = wx.BoxSizer(wx.VERTICAL)
    #layout.Add(input1, flag=wx.EXPAND | wx.ALL, border=20)
    #layout.Add(input2, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=20)
    layout.Add(button1, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=20)

    layout.Add(qtext1, flag=wx.LEFT | wx.RIGHT, border=20)
    layout.Add(slider1, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
    layout.Add(scale1, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)
    layout.Add(qtext2, flag=wx.LEFT | wx.RIGHT, border=20)
    layout.Add(slider2, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
    layout.Add(scale2, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)
    layout.Add(qtext3, flag=wx.LEFT | wx.RIGHT, border=20)
    layout.Add(slider3, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
    layout.Add(scale3, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)
    layout.Add(qtext4, flag=wx.LEFT | wx.RIGHT, border=20)
    layout.Add(slider4, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
    layout.Add(scale4, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)
    layout.Add(qtext5, flag=wx.LEFT | wx.RIGHT, border=20)
    layout.Add(slider5, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
    layout.Add(scale5, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)
    layout.Add(qtext6, flag=wx.LEFT | wx.RIGHT, border=20)
    layout.Add(slider6, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
    layout.Add(scale6, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)

    layout.Add(button2, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=20)
    p.SetSizer(layout)

    frame.Show()
    application.MainLoop()