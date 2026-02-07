# -*- coding: UTF-8 -*-

import wx
import wx.lib.scrolledpanel as scrolled  # スクロールパネル用に追加
import csv

# --- グローバル変数の初期化（単体実行時のエラー防止） ---
testerid = ""
condition = ""
value1 = value2 = value3 = value4 = value5 = value6 = 50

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
    qtext1.Enable()
    ltext1.Enable()
    htext1.Enable()
    slider1.Enable()

def button2_click(event):
    global testerid, condition, value1, value2, value3, value4, value5, value6
    filename = 'NFD_' + str(testerid) + '_' + str(condition) + '_RTLX.csv'
    
    with open(filename, 'a', newline='') as f:
        data = [value1, value2, value3, value4, value5, value6]
        writer = csv.writer(f)
        writer.writerow(data)
    
    print(f'{filename} is outputed')
    # wx.Exit() ではなく、親フレームを閉じる
    wx.GetTopLevelWindows()[0].Close()

def question(id, con):
    global testerid, condition
    testerid = id
    condition = con

    global value1, value2, value3, value4, value5, value6
    value1 = value2 = value3 = value4 = value5 = value6 = 50
    
    application = wx.App()

    font = wx.Font(17, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
    
    # 修正点1: ウィンドウサイズを少し小さくし、リサイズ可能な標準スタイルに変更
    frame = wx.Frame(None, wx.ID_ANY, "被験者アンケート", size=(900, 800), style=wx.DEFAULT_FRAME_STYLE)
    frame.Center()

    # 修正点2: ScrolledPanelを導入
    main_panel = scrolled.ScrolledPanel(frame, wx.ID_ANY)
    main_panel.SetFont(font)

    global ltext1, ltext2, ltext3, ltext4, ltext5, ltext6, htext1, htext2, htext3, htext4, htext5, htext6, qtext1, qtext2, qtext3, qtext4, qtext5, qtext6, slider1, slider2, slider3, slider4, slider5, slider6, button1, button2
    
    # --- パーツの定義 (ここは既存と同じ) ---
    ltext1 = wx.StaticText(main_panel, wx.ID_ANY, "低い")
    ltext2 = wx.StaticText(main_panel, wx.ID_ANY, "低い")
    ltext3 = wx.StaticText(main_panel, wx.ID_ANY, "低い")
    ltext4 = wx.StaticText(main_panel, wx.ID_ANY, "良い")
    ltext5 = wx.StaticText(main_panel, wx.ID_ANY, "少ない")
    ltext6 = wx.StaticText(main_panel, wx.ID_ANY, "少ない")
    htext1 = wx.StaticText(main_panel, wx.ID_ANY, "高い", style=wx.TE_RIGHT)
    htext2 = wx.StaticText(main_panel, wx.ID_ANY, "高い", style=wx.TE_RIGHT)
    htext3 = wx.StaticText(main_panel, wx.ID_ANY, "高い", style=wx.TE_RIGHT)
    htext4 = wx.StaticText(main_panel, wx.ID_ANY, "悪い", style=wx.TE_RIGHT)
    htext5 = wx.StaticText(main_panel, wx.ID_ANY, "多い", style=wx.TE_RIGHT)
    htext6 = wx.StaticText(main_panel, wx.ID_ANY, "多い", style=wx.TE_RIGHT)
    qtext1 = wx.StaticText(main_panel, wx.ID_ANY, "精神的要求（どの程度の精神的・知覚的活動が要求されましたか？）")
    qtext2 = wx.StaticText(main_panel, wx.ID_ANY, "身体的要求（どの程度の身体的活動を必要としましたか？）")
    qtext3 = wx.StaticText(main_panel, wx.ID_ANY, "時間的要求（作業の頻度や速さから、どの程度の時間的プレッシャーを感じましたか？）")
    qtext4 = wx.StaticText(main_panel, wx.ID_ANY, "パフォーマンス（課題の目標を達成することに、どの程度成功したと思いますか？）")
    qtext5 = wx.StaticText(main_panel, wx.ID_ANY, "努力（課題の目標を達成するために、どの程度の努力をしなければなりませんでしたか？）")
    qtext6 = wx.StaticText(main_panel, wx.ID_ANY, "不満（作業中にどの程度の不安・落胆・ストレス・イライラを感じましたか？）")
    slider1 = wx.Slider(main_panel, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider2 = wx.Slider(main_panel, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider3 = wx.Slider(main_panel, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider4 = wx.Slider(main_panel, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider5 = wx.Slider(main_panel, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    slider6 = wx.Slider(main_panel, wx.ID_ANY, value=50, minValue=0, maxValue=100)
    button1 = wx.Button(main_panel, wx.ID_ANY, "回答を開始する")
    button2 = wx.Button(main_panel, wx.ID_ANY, "回答を終了する")

    # 初期状態は無効化
    for ctrl in [ltext1, ltext2, ltext3, ltext4, ltext5, ltext6, htext1, htext2, htext3, htext4, htext5, htext6, qtext1, qtext2, qtext3, qtext4, qtext5, qtext6, slider1, slider2, slider3, slider4, slider5, slider6, button2]:
        ctrl.Disable()

    # Bind処理 (既存と同じ)
    slider1.Bind(wx.EVT_SLIDER, slider1_change); slider1.Bind(wx.EVT_LEFT_UP, slider1_release)
    slider2.Bind(wx.EVT_SLIDER, slider2_change); slider2.Bind(wx.EVT_LEFT_UP, slider2_release)
    slider3.Bind(wx.EVT_SLIDER, slider3_change); slider3.Bind(wx.EVT_LEFT_UP, slider3_release)
    slider4.Bind(wx.EVT_SLIDER, slider4_change); slider4.Bind(wx.EVT_LEFT_UP, slider4_release)
    slider5.Bind(wx.EVT_SLIDER, slider5_change); slider5.Bind(wx.EVT_LEFT_UP, slider5_release)
    slider6.Bind(wx.EVT_SLIDER, slider6_change); slider6.Bind(wx.EVT_LEFT_UP, slider6_release)
    button1.Bind(wx.EVT_BUTTON, button1_click)
    button2.Bind(wx.EVT_BUTTON, button2_click)

    # レイアウト設定 (既存と同じ)
    layout = wx.BoxSizer(wx.VERTICAL)
    layout.Add(button1, flag=wx.EXPAND | wx.ALL, border=20)

    sliders = [(qtext1, slider1, ltext1, htext1), (qtext2, slider2, ltext2, htext2), 
               (qtext3, slider3, ltext3, htext3), (qtext4, slider4, ltext4, htext4),
               (qtext5, slider5, ltext5, htext5), (qtext6, slider6, ltext6, htext6)]

    for q, s, l, h in sliders:
        layout.Add(q, flag=wx.LEFT | wx.RIGHT, border=20)
        layout.Add(s, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=40)
        scale = wx.BoxSizer(wx.HORIZONTAL)
        scale.Add(l, 1); scale.Add(h, 1)
        layout.Add(scale, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=25)

    layout.Add(button2, flag=wx.EXPAND | wx.BOTTOM | wx.LEFT | wx.RIGHT, border=20)
    
    # 修正点3: パネルにSizerをセットし、スクロールを有効化
    main_panel.SetSizer(layout)
    main_panel.SetupScrolling()

    frame.Show()
    application.MainLoop()

#"""""
# --- 単体実行用のテストコード ---
if __name__ == "__main__":
    # ここにテスト用のIDと条件を入力します
    test_id = "testuser01"
    test_condition = "A"
    
    print(f"Starting test for ID: {test_id}, Condition: {test_condition}")
    question(test_id, test_condition)
#"""""