#指定したcsvファイルのグラフをただ描くやつ

##以下、指定ファイルの合成波を表示
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def plot_combined_wave(file_path):
    # 1. CSVデータの読み込み
    df = pd.read_csv(file_path)
    
    # 2. 時間軸の設定
    # データの周波数分布（約0.6Hz〜10Hz）に合わせて設定
    duration = 180.0      # 表示する期間（秒）
    sample_rate = 500   # サンプリングレート（Hz）
    t = np.linspace(0, duration, int(sample_rate * duration))

    # 3. 合成波の計算
    # 各成分波（正弦波）を計算して合計する
    composite_wave = np.zeros_like(t)
    for _, row in df.iterrows():
        f = row['frequency']
        a = row['amplitude']
        p = row['phase']
        # y = A * sin(2 * pi * f * t + phase)
        composite_wave += a * np.sin(2 * np.pi * f * t + p)

    # 4. グラフの描画
    plt.figure(figsize=(12, 5))
    plt.plot(t, composite_wave, color='blue', lw=1)
    #縦軸の範囲を指定
    plt.ylim(-0.6, 1.0)
    
    #plt.title('Synthesized Composite Wave')
    plt.xlabel('Time [s]')
    plt.ylabel('Amplitude')
    plt.grid(True, linestyle='--', alpha=0.7)
    
    # 画像として保存
    #plt.savefig('gravel_acc_2.pdf')
    plt.show()

# 実行
plot_combined_wave('wave_params_gravel.csv')



##以下、普通の列を指定して描くやつ
"""
import pandas as pd
import matplotlib.pyplot as plt

def plot_waveform_from_csv(file_path):
    # 1. CSVファイルを読み込む
    # header=0は1行目が列名であることを想定しています
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        print(f"エラー: {file_path} が見つかりませんでした。")
        return

    # データの確認（デバッグ用）
    print("データの先頭5行:")
    print(df.head())

    # 2. グラフの作成
    # CSVの列名が 'time' と 'amplitude' であると仮定しています
    # お使いのCSVの列名に合わせて適宜変更してください
    plt.plot(df['time'], df['amplitude'], label='Waveform')
   

    # 3. グラフの装飾
    #plt.title('Waveform Visualization')
    plt.xlabel('Time [s]')
    plt.ylabel('Amplitude')
    plt.grid(True)     # グリッド線を表示
    plt.legend()       # 凡例を表示

    # 4. 表示または保存
    plt.savefig('waveform_plot.png') # 画像として保存する場合
    plt.show()                       # 画面に表示する場合

# 実行例
# 'data.csv' は実際のファイル名に書き換えてください
plot_waveform_from_csv('waveform_data.csv')
"""