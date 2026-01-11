import numpy as np
import pandas as pd
import sounddevice as sd
import noise  # pip install noise
import sys
import matplotlib.pyplot as plt

# ==========================================
# 1. 設定データベース
# ==========================================
CONFIGS = {
    # --- 砂利 (Gravel) ---
    "gravel": {
        "csv_file": "wave_params_gravel.csv",
        "noise": {'octaves': 5, 'persistence': 0.54, 'lacunarity': 2.0, 'scale': 7.19, 'seed': 0},
        "volume": {'total_gain': 1.0, 'noise_strength': 1.0}
    },
    # --- 芝生 (Grass) ---
    "grass": {
        "csv_file": "wave_params_grass.csv",
        "noise": {'octaves': 5, 'persistence': 0.52, 'lacunarity': 2.0, 'scale': 9.01, 'seed': 0},
        "volume": {'total_gain': 0.81, 'noise_strength': 0.5}
    },
    # --- カーペット (Carpet) ---
    "carpet": {
        "csv_file": "wave_params_carpet.csv",
        "noise": {'octaves': 4, 'persistence': 0.6, 'lacunarity': 2.0, 'scale': 13.58, 'seed': 0},
        "volume": {'total_gain': 0.31, 'noise_strength': 0.5}
    }
}

fs = 44100  # サンプリング周波数

# ==========================================
# 2. ユーザー入力によるモード選択
# ==========================================
print("再生する地面の種類を入力してください (gravel / grass / carpet)")
selected_mode = input(">> ").strip().lower()

if selected_mode not in CONFIGS:
    print(f"エラー: '{selected_mode}' は登録されていません。")
    sys.exit()

# 設定取得
current_config = CONFIGS[selected_mode]
noise_params = current_config["noise"]
vol_params = current_config["volume"]

# CSV読み込み
try:
    df = pd.read_csv(current_config['csv_file'])
    freqs = df['frequency'].values
    amps = df['amplitude'].values
    phases = df['phase'].values
    print(f"データを読み込みました。再生準備完了。")
except FileNotFoundError:
    print(f"エラー: ファイル '{current_config['csv_file']}' が見つかりません。")
    sys.exit()

# ==========================================
# 3. 再生用コールバック関数
# ==========================================
# グローバル変数
current_time = 0.0
recorded_frames = []  # 再生した波形データをすべてここに保存します

def callback(outdata, frames, time_info, status):
    global current_time
    if status:
        print(status)

    # 時間軸の作成
    t = (np.arange(frames) / fs) + current_time
    
    # --- A. 合成波 (FFT結果) の計算 ---
    args = 2 * np.pi * t[:, np.newaxis] * freqs[np.newaxis, :] + phases[np.newaxis, :]
    base_waves = amps[np.newaxis, :] * np.cos(args)
    synthetic_signal = 2 * np.sum(base_waves, axis=1)

    # --- B. パーリンノイズの計算 ---
    base_val = noise_params['seed']
    scale = noise_params['scale']
    octaves = noise_params['octaves']
    persistence = noise_params['persistence']
    lacunarity = noise_params['lacunarity']
    
    # ノイズ生成
    noise_signal = np.array([
        noise.pnoise1(ti * scale + base_val, 
                      octaves=octaves, 
                      persistence=persistence, 
                      lacunarity=lacunarity) 
        for ti in t
    ])

    # --- C. 合成と音量調整 ---
    noise_str = vol_params['noise_strength']
    total_gain = vol_params['total_gain']
    
    final_signal = synthetic_signal + (noise_signal * noise_str)
    final_signal = final_signal * total_gain
    
    # データを記録用リストに追加 (コピーを保存)
    recorded_frames.append(final_signal.copy())
    
    # ステレオ出力用に整形
    outdata[:] = final_signal.reshape(-1, 1)

    # 時間を更新
    current_time += frames / fs

# ==========================================
# 4. 実行 (再生 -> 停止 -> グラフ表示)
# ==========================================
print("\n--- 再生中 ---")
print("停止してグラフを表示するには 'Ctrl+C' を押してください...")

try:
    with sd.OutputStream(channels=1, samplerate=fs, callback=callback):
        while True:
            sd.sleep(1000)

except KeyboardInterrupt:
    print("\n\n再生を停止しました。")
    print("これまでの全データをグラフ化しています... (データ量によっては数秒かかります)")

    # --- データの結合とグラフ描画 ---
    if len(recorded_frames) > 0:
        # リストにたまった波形をつなげて1つの配列にする
        full_wave = np.concatenate(recorded_frames)
        
        # 時間軸を作成 (0秒 ～ 再生終了時間)
        total_duration = len(full_wave) / fs
        t_axis = np.linspace(0, total_duration, len(full_wave))
        
        print(f"再生時間: {total_duration:.2f} 秒")
        print("グラフを表示します。ウィンドウを閉じると完全に終了します。")

        # グラフ描画
        plt.figure(figsize=(12, 6))
        plt.plot(t_axis, full_wave, linewidth=0.5)
        plt.title(f"Recorded Waveform: {selected_mode} (Total: {total_duration:.2f}s)")
        plt.xlabel("Time [s]")
        plt.ylabel("Amplitude")
        plt.grid(True)
        
        # 全体が見えるようにX軸を設定
        plt.xlim(0, total_duration)
        plt.ylim(-0.6, 0.6)  # ★ここで縦軸を固定しています
        
        plt.show()
    else:
        print("再生データがありませんでした。")

except Exception as e:
    print(f"\nエラーが発生しました: {e}")