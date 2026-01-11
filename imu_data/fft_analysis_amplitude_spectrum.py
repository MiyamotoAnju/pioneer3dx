import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# --- ユーザー設定 ---

# 機能1: CSVファイルと列の指定
CSV_FILE_PATH = 'perlin_noise_output_test_fs100_p01.csv'  # (例: 'my_robot_data.csv')
COLUMN_NAME = 'noise_value'   # (例: 'acc_z')

# 信号のサンプリングレート (Hz)
# (例: 100Hzでデータを取得した場合)
SAMPLING_RATE = 500

# 機能3, 4: グラフを保存する場合の設定
SAVE_LOG_LOG_PLOT = False  # Trueにすると保存が有効になる
LOG_LOG_PLOT_FILENAME = 'log_log_spectrum_fit.png'

# --- 設定ここまで ---

def main():
    # --- 機能1: データの読み込みとFFTによる振幅スペクトル計算 ---
    
    # CSVファイルの読み込み
    try:
        df = pd.read_csv(CSV_FILE_PATH)
        if COLUMN_NAME not in df.columns:
            print(f"エラー: 列 '{COLUMN_NAME}' が見つかりません。")
            print(f"利用可能な列: {df.columns.tolist()}")
            return
        # 指定列のデータをNumpy配列として取得
        signal = df[COLUMN_NAME].values
    except FileNotFoundError:
        print(f"エラー: ファイル '{CSV_FILE_PATH}' が見つかりません。")
        return
    except Exception as e:
        print(f"データ読み込み中にエラーが発生しました: {e}")
        return

    # 信号の長さ
    N = len(signal)
    if N == 0:
        print("エラー: データが空です。")
        return
    
    print(f"{N}個のデータポイントを読み込みました。")

    # DC成分（平均値）を除去
    signal = signal - np.mean(signal)

    # 高速フーリエ変換 (実数信号なのでrfftが効率的)
    # fft_vals は複素数
    fft_vals = np.fft.rfft(signal)
    
    # 振幅スペクトルを計算 (正規化)
    # 0Hz成分はNで割り、他はN/2で割る（片側スペクトルのため2倍する）
    amplitude_spectrum = np.abs(fft_vals) / N
    amplitude_spectrum[1:] = 2 * amplitude_spectrum[1:]

    # 周波数軸を計算
    frequencies = np.fft.rfftfreq(N, d=1.0 / SAMPLING_RATE)

    # --- 機能2: 振幅スペクトル（線形）のグラフ表示 ---
    
    plt.figure(figsize=(12, 6))
    plt.plot(frequencies, amplitude_spectrum)
    plt.title('Amplitude Spectrum (Linear Axes)')
    plt.xlabel('Frequency (Hz)')
    plt.ylabel('Amplitude')
    plt.grid(True)
    plt.show()

    # --- 機能3 & 4: 両対数グラフの表示と傾きの計算 ---

    # 0Hz成分（DC成分）は対数グラフと傾き計算では除外する
    # (log(0)は-infとなり計算できないため)
    freqs_positive = frequencies[1:]
    amp_positive = amplitude_spectrum[1:]

    # 振幅が0または負の値を持つ場合、log10が計算できないため
    # 非常に小さな値に置き換える
    if np.any(amp_positive <= 0):
        print("警告: 振幅0以下のデータが含まれるため、傾き計算用に微小値に置き換えました。")
        amp_positive[amp_positive <= 0] = 1e-12

    # --- 機能4: 最小二乗法のためのデータ準備 ---
    
    # データを対数に変換
    log_freq = np.log10(freqs_positive)
    log_amp = np.log10(amp_positive)

    # 最小二乗法で1次関数（直線）に近似
    # p[0]が傾き(slope), p[1]が切片(intercept)
    slope, intercept = np.polyfit(log_freq, log_amp, 1)

    # 近似直線のY座標を計算
    regression_line = 10**(slope * log_freq + intercept)

    # --- 機能3: 両対数グラフの表示 ---
    
    plt.figure(figsize=(12, 6))
    # 元のデータをプロット
    plt.loglog(freqs_positive, amp_positive, label='Original Spectrum')
    # 近似直線をプロット
    plt.loglog(freqs_positive, regression_line, 'r--', 
             label=f'LSM Fit (Slope = {slope:.4f})')
    
    plt.title('Log-Log Amplitude Spectrum & Linear Fit')
    plt.xlabel('Frequency (Hz) [Log Scale]')
    plt.ylabel('Amplitude [Log Scale]')
    plt.grid(True, which="both", ls="--")
    plt.legend()

    # --- グラフの保存（オプション） ---
    if SAVE_LOG_LOG_PLOT:
        try:
            plt.savefig(LOG_LOG_PLOT_FILENAME)
            print(f"グラフを '{LOG_LOG_PLOT_FILENAME}' に保存しました。")
        except Exception as e:
            print(f"グラフの保存中にエラーが発生しました: {e}")
    # --- ここまで ---

    # グラフを表示
    plt.show()

    # --- 機能4: 傾きと式をプロンプトに表示 ---
    
    print("\n" + "="*40)
    print("  両対数グラフの最小二乗法による近似結果")
    print("="*40)
    print(f"  計算された傾き (Slope): {slope:.4f}")
    print(f"  計算された切片 (Intercept): {intercept:.4f}")
    print("\n  近似式:")
    print(f"  log10(Amplitude) = {slope:.4f} * log10(Frequency) + {intercept:.4f}")
    print("="*40)

if __name__ == "__main__":
    main()