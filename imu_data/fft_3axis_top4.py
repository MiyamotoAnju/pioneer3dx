import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks


from matplotlib import pyplot as plt
from matplotlib import font_manager

# 日本語に対応したファイルのパスを指定する
font_path = r"C:\Windows\Fonts\msgothic.ttc"

font_props = font_manager.FontProperties(fname=font_path)
plt.rcParams["font.family"] = font_props.get_name()


#import japanize_matplotlib  # 日本語文字化け対策ライブラリ
# フォントを指定
#plt.rcParams['font.family'] = 'Source Han Code JP'



# --- 設定項目 ---
# 読み込むCSVファイル名
csv_file = '2kHz_imu_carpet.csv'
# フーリエ変換する列の名前（3つ指定）
column_names = ['AccX', 'AccY', 'AccZ']
# 検出する主要周波数の数
num_peaks = 4
# ----------------

# 1. CSVファイルの読み込み
try:
    df = pd.read_csv(csv_file)
except FileNotFoundError:
    print(f"エラー: ファイル '{csv_file}' が見つかりません。ファイル名とパスを確認してください。")
    exit()

# 2. 指定された各列に対してFFTを実行
for column_name in column_names:
    print(f"\n===== '{column_name}' の解析を開始します =====")

    # 2.1. 列データの取得
    if column_name not in df.columns:
        print(f"警告: 列 '{column_name}' がCSVファイルに見つかりません。スキップします。")
        continue

    data = df[column_name].values
    N = len(data)

    # 2.2. サンプリング周波数の計算
    if 'time' in df.columns and len(df['time']) > 1:
        sampling_rate = 1 / (df['time'].iloc[1] - df['time'].iloc[0])
    else:
        sampling_rate = 1728  # time列がない場合、ファイル名から2000Hzと仮定
        print(f"警告: 'time'列がないため、サンプリング周波数を{sampling_rate}Hzと仮定します。")

    # 2.3. フーリエ変換 (FFT)
    fft_result = np.fft.fft(data)
    amplitude_spectrum = np.abs(fft_result) / N
    frequency_axis = np.fft.fftfreq(N, d=1 / sampling_rate)

    # 正の周波数成分のみを抽出
    positive_freq_mask = frequency_axis > 0
    frequencies = frequency_axis[positive_freq_mask]
    amplitudes = amplitude_spectrum[positive_freq_mask]

    # 2.4. 主要な周波数成分を算出
    peaks, _ = find_peaks(amplitudes, height=0)

    if len(peaks) > 0:
        peak_amplitudes = amplitudes[peaks]
        peak_frequencies = frequencies[peaks]
        top_peak_indices = np.argsort(peak_amplitudes)[::-1][:num_peaks]
        top_freqs = peak_frequencies[top_peak_indices]
        top_amps = peak_amplitudes[top_peak_indices]
    else:
        top_freqs, top_amps = [], []

    # 2.5. 結果をコンソールに表示 (この部分は変更なし)
    print(f"--- '{column_name}' の主要な周波数成分 Top {num_peaks} ---")
    if len(top_freqs) > 0:
        result_df = pd.DataFrame({'frequency (Hz)': top_freqs, 'amplitude': top_amps})
        print(result_df.to_string(index=False))
    else:
        print("ピークが見つかりませんでした。")
    print("---------------------------------")

    # 2.6. グラフの描画
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
    fig.suptitle(f'フーリエ変換の結果 ({column_name})', fontsize=16)

    # 元の時系列データ
    time_axis = df.get('time', np.arange(N) / sampling_rate)
    ax1.plot(time_axis, data)
    ax1.set_title('元の時系列データ')
    ax1.set_xlabel('時間 (s)')
    ax1.set_ylabel('振幅')
    ax1.grid(True)

    # 周波数スペクトル (ピーク表示なし)
    ax2.plot(frequencies, amplitudes, label='スペクトル')
    ax2.set_title('周波数スペクトル')
    ax2.set_xlabel('周波数 (Hz)')
    ax2.set_ylabel('振幅')
    ax2.grid(True)
    
    # x軸の範囲をナイキスト周波数までに設定
    ax2.set_xlim(0, sampling_rate / 2)
    if len(amplitudes) > 0:
        ax2.set_ylim(0, np.max(amplitudes) * 1.1)

    # 2.7. グラフをファイルに保存
    output_filename = f'result_FFT_carpet{column_name}.png'
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_filename)
    plt.close(fig)
    print(f"グラフを '{output_filename}' として保存しました。")

print("\n===== すべての処理が完了しました =====")