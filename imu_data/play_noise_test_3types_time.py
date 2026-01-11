import numpy as np
import pandas as pd
import sounddevice as sd
import noise  # pip install noise
import sys
import matplotlib.pyplot as plt

# ==========================================
# 1. 設定データベース (再生時間を追加)
# ==========================================
CONFIGS = {
    "gravel": {
        "csv_file": "wave_params_gravel.csv",
        "noise": {'octaves': 5, 'persistence': 0.54, 'lacunarity': 2.0, 'scale': 7.19, 'seed': 0},
        "volume": {'total_gain': 1.0, 'noise_strength': 1.0},
        "duration": 180  # 180秒
    },
    "grass": {
        "csv_file": "wave_params_grass.csv",
        "noise": {'octaves': 5, 'persistence': 0.52, 'lacunarity': 2.0, 'scale': 9.01, 'seed': 0},
        "volume": {'total_gain': 0.81, 'noise_strength': 0.5},
        "duration": 150  # 150秒
    },
    "carpet": {
        "csv_file": "wave_params_carpet.csv",
        "noise": {'octaves': 4, 'persistence': 0.6, 'lacunarity': 2.0, 'scale': 13.58, 'seed': 0},
        "volume": {'total_gain': 0.31, 'noise_strength': 0.5},
        "duration": 250  # 250秒
    }
}

# --- 基本設定 ---
fs = 44100
current_time = 0.0
recorded_frames = []

# --- ユーザー入力 ---
print("再生するタイプを選んでください: gravel / grass / carpet")
mode = input(">> ").strip().lower()

if mode not in CONFIGS:
    print(f"エラー: {mode} は見つかりません。")
    sys.exit()

conf = CONFIGS[mode]
target_duration = conf["duration"] # 指定された再生時間を取得

# CSVの読み込み
df = pd.read_csv(conf["csv_file"])
freqs = df['frequency'].values
amps = df['amplitude'].values
phases = df['phase'].values

# ==========================================
# 2. オーディオコールバック関数
# ==========================================
def callback(outdata, frames, time, status):
    global current_time
    if status:
        print(status, file=sys.stderr)
    
    t = np.arange(frames) / fs + current_time
    
    # 合成波の計算
    signal = np.zeros(frames)
    for f, a, p in zip(freqs, amps, phases):
        signal += a * np.sin(2 * np.pi * f * t + p)
    
    # パーリンノイズの追加
    n_conf = conf["noise"]
    n_vol = conf["volume"]
    ns = np.array([noise.pnoise1(ti * n_conf['scale'], 
                                 octaves=n_conf['octaves'], 
                                 persistence=n_conf['persistence'], 
                                 lacunarity=n_conf['lacunarity'], 
                                 base=n_conf['seed']) for ti in t])
    
    final_signal = (signal + ns * n_vol['noise_strength']) * n_vol['total_gain']
    
    # 記録用リストに保存
    recorded_frames.append(final_signal.copy())
    
    # 出力
    outdata[:] = final_signal.reshape(-1, 1)
    current_time += frames / fs

# ==========================================
# 3. 実行 (指定時間再生 -> グラフPDF保存)
# ==========================================
print(f"\n--- {mode} を再生中 (設定時間: {target_duration}秒) ---")
print("途中で停止してグラフを表示するには 'Ctrl+C' を押してください...")

try:
    with sd.OutputStream(channels=1, samplerate=fs, callback=callback):
        # 指定した時間に達するまでループ
        while current_time < target_duration:
            sd.sleep(100) # 0.1秒ごとにチェック

except KeyboardInterrupt:
    print("\n手動停止されました。")

print(f"\n再生終了 (合計: {current_time:.2f} 秒)")
print("PDFグラフを作成中... (データ量が多いと時間がかかります)")

# --- データの結合とグラフ描画 ---
if len(recorded_frames) > 0:
    full_wave = np.concatenate(recorded_frames)
    t_axis = np.linspace(0, len(full_wave) / fs, len(full_wave))
    
    plt.figure(figsize=(15, 6))
    plt.plot(t_axis, full_wave, linewidth=0.3, color='teal')
    plt.ylim(-0.6, 0.6)  # ★ここで縦軸を固定しています
    
    #plt.title(f"Waveform: {mode} ({target_duration}s target)")
    plt.xlabel("Time [s]")
    plt.ylabel("Amplitude")
    plt.grid(True, alpha=0.3)
    
    # PDFとして保存
    filename = f"waveform_{mode}.pdf"
    plt.savefig(filename)
    print(f"グラフを保存しました: {filename}")
    
    # 画面表示
    plt.show()
else:
    print("データが記録されませんでした。")