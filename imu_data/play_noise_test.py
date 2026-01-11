import numpy as np
import pandas as pd
import sounddevice as sd
import noise  # pip install noise
import sys

# --- 1. ユーザー設定パラメータ  ---
# ノイズ生成パラメータ
params = {
    'octaves': 5,
    'persistence': 0.54,
    'lacunarity': 2.0,
    'scale': 7.19,   # ノイズの周波数スケール
    'seed': 0      # シード値（ベースとなる乱数パターン）
}

# 音量バランス設定
TOTAL_GAIN = 1.0         # 全体の音量 (0.0 ~ 1.0) ※最初は小さめで！
NOISE_STRENGTH = 1.0     # 合成波に対してノイズをどれくらい混ぜるか (0.0 ~ 1.0)

# ファイル設定
csv_file = 'wave_params_gravel.csv' # 手順1で保存したファイル
fs = 44100                   # サンプリング周波数
# -----------------------------------------------------------

# 2. 合成波データの読み込み
try:
    df = pd.read_csv(csv_file)
    freqs = df['frequency'].values
    amps = df['amplitude'].values
    phases = df['phase'].values
    print(f"合成波データを読み込みました: {len(df)} 成分")
except FileNotFoundError:
    print(f"エラー: {csv_file} が見つかりません。手順1を実行してください。")
    sys.exit()

# グローバル変数（経過時間）
current_time = 0.0

# 3. 再生用コールバック関数
def callback(outdata, frames, time_info, status):
    global current_time
    if status:
        print(status)

    # 時間軸の作成
    # outdataの長さ分だけ時間を進める
    t = (np.arange(frames) / fs) + current_time
    
    # --- A. 合成波 (FFT結果) の計算 ---
    # 行列演算で高速化: sum( A * cos(2πft + phase) )
    # t: (frames,), freqs: (N,) -> args: (frames, N)
    # shapeを合わせるために newaxis を使用
    args = 2 * np.pi * t[:, np.newaxis] * freqs[np.newaxis, :] + phases[np.newaxis, :]
    # cosを計算し、振幅を掛けて合計する
    base_waves = amps[np.newaxis, :] * np.cos(args)
    synthetic_signal = 2 * np.sum(base_waves, axis=1) # 2倍して元のスケールに戻す

    # --- B. パーリンノイズの計算 (指定パラメータを使用) ---
    # noiseライブラリの pnoise1 を使用して高速化
    # 引数として octaves, persistence, lacunarity を渡すことで同じ挙動を実現
    
    # scale は時間 t に掛けることで再現します (周波数として作用)
    base_val = params['seed'] # シード値をオフセットとして使う簡易手法
    
    # リスト内包表記で各時刻のノイズ値を計算
    # 音声処理では処理速度が重要なので、C言語実装の noise ライブラリを使います
    noise_signal = np.array([
        noise.pnoise1(ti * params['scale'] + base_val, 
                      octaves=params['octaves'], 
                      persistence=params['persistence'], 
                      lacunarity=params['lacunarity']) 
        for ti in t
    ])

    # --- C. 信号の合成 ---
    # 合成波 + (ノイズ * 強度)
    final_signal = synthetic_signal + (noise_signal * NOISE_STRENGTH)
    
    # 全体の音量調整
    final_signal = final_signal * TOTAL_GAIN
    
    # ステレオ出力用に形状変更 (frames, 1)
    outdata[:] = final_signal.reshape(-1, 1)

    # 時間を更新
    current_time += frames / fs

# 4. 再生実行
print("\n--- 再生中 ---")
print(f"ノイズ設定: Octaves={params['octaves']}, Persistence={params['persistence']}, Lacunarity={params['lacunarity']}")
print("Ctrl+C で停止します")

try:
    with sd.OutputStream(channels=1, samplerate=fs, callback=callback):
        while True:
            sd.sleep(1000)
except KeyboardInterrupt:
    print("\n再生を終了しました。")
except Exception as e:
    print(f"\nエラーが発生しました: {e}")