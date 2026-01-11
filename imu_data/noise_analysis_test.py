# ファイル名: analyze_noise_spectrum.py

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd  # CSV読み込みに使用
from scipy import fft  # FFT計算のため
from scipy.stats import linregress  # 線形回帰（傾き計算）のため
import warnings

# --- メインの実行部分 (CSV読み込みと分析) ---
if __name__ == "__main__":
    
    # --- 1. パラメータ設定 ---
    
    # 読み込むCSVファイル名
    csv_filename = "perlin_noise_grass.csv"
    
    # 逆算に使用する Lacunarity (生成側と合わせる)
    L_for_calc = 2.0
    
    # 傾きをフィットさせる周波数範囲 (Hz)
    fit_min_freq = 1.0
    fit_max_freq = 100.0 
    
    # --- 2. CSVファイルの読み込み ---
    try:
        df = pd.read_csv(csv_filename)
        # CSVから列名を指定してデータを取得
        time_values = df['time_sec'].values
        noise_values = df['noise_value'].values
    except FileNotFoundError:
        print(f"エラー: {csv_filename} が見つかりません。")
        print("先に perlin_noise_generator.py を実行してCSVファイルを作成してください。")
        exit()
    except KeyError:
        print(f"エラー: {csv_filename} に 'time_sec' または 'noise_value' の列がありません。")
        exit()

    # --- 3. サンプリング周波数の推定 ---
    # (時間データからサンプリング間隔を計算し、周波数を推定)
    N = len(time_values)
    duration = time_values[-1] - time_values[0] # データ全体の時間
    sampling_frequency = (N - 1) / duration     # サンプル数-1 / 時間
    
    print(f"CSVファイル {csv_filename} を読み込みました。")
    print(f"  総サンプル数: {N}")
    print(f"  推定サンプリング周波数: {sampling_frequency:.2f} Hz")

    # --- 4. FFTの実行とパワースペクトル密度(PSD)の計算 ---
    
    # 信号の端の影響を減らすためハニング窓を適用
    windowed_signal = noise_values * np.hanning(N)
    
    # FFTを実行
    yf = fft.fft(windowed_signal)
    
    # 周波数軸を作成
    xf = fft.fftfreq(N, 1 / sampling_frequency)
    
    # 片側スペクトル（正の周波数）のみ取得
    freqs = xf[1:N//2]  # 0Hz (DC成分) は除外
    power = np.abs(yf[1:N//2])**2
    
    # --- 5. 両対数グラフでの傾き (β) の計算 ---
    
    # フィットする周波数範囲のマスクを作成
    fit_mask = (freqs >= fit_min_freq) & (freqs <= fit_max_freq)
    
    if not np.any(fit_mask):
        print(f"警告: {fit_min_freq} Hz ～ {fit_max_freq} Hz の範囲に分析対象のデータがありません。")
        beta_measured = np.nan
        intercept_measured = np.nan
    else:
        # log10(0) や log10(負) の警告を無視しつつ計算
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            log_freqs = np.log10(freqs[fit_mask])
            log_power = np.log10(power[fit_mask])
            
            # log_powerが-infになった（powerが0だった）データを除外
            finite_mask = np.isfinite(log_power)
            log_freqs = log_freqs[finite_mask]
            log_power = log_power[finite_mask]
    
        # 線形回帰を実行
        result = linregress(log_freqs, log_power)
            
        beta_measured = result.slope
        intercept_measured = result.intercept

    # --- 6. persistence (持続性) の逆算 ---
    
    # 理論式: p = L^(β / 2)
    p_calculated = L_for_calc**(beta_measured / 2.0)
    
    # --- 7. 結果の表示 ---
    print("-" * 30)
    print(f"分析に使用した Lacunarity: {L_for_calc}")
    print(f"フィット範囲: {fit_min_freq} Hz ～ {fit_max_freq} Hz")
    print("-" * 30)
    print(f"測定された傾き (β_measured): {beta_measured:.4f}")
    print(f"逆算された persistence (p): {p_calculated:.4f}")
    print("-" * 30)

    # --- 8. グラフのプロット ---
    plt.figure(figsize=(12, 6))
    
    # (1) 生のパワースペクトル
    plt.loglog(freqs, power, 'b-', label='Measured PSD', alpha=0.5)
    
    # (2) フィットした直線
    if np.any(fit_mask) and np.isfinite(beta_measured):
        fit_freqs_plot = freqs[fit_mask]
        fit_line = 10**(intercept_measured + beta_measured * np.log10(fit_freqs_plot))
        plt.loglog(fit_freqs_plot, fit_line, 'r--', 
                 label=f'Fitted Line (Slope β = {beta_measured:.3f})')
             
    plt.title('Log-Log Plot of Power Spectral Density (PSD)')
    plt.xlabel('Frequency (Hz)')
    plt.ylabel('Power')
    plt.legend()
    plt.grid(True, which="both", ls="--")
    plt.show()