import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# --- 設定項目 ---
# 読み込むCSVファイル名
csv_file = 'resultant_vector_carpet.csv'
# フーリエ変換する列の名前
column_name = 'Resultant_Vector'
# 検出する主要周波数の数
num_peaks = 4
# ----------------

# 日本語フォントの設定（文字化け対策）
# ご自身の環境に合わせてフォント名を変更してください (例: 'MS Gothic', 'IPAexGothic')
# この行が不要な場合や、エラーになる場合はコメントアウトしてください。
plt.rcParams['font.family'] = 'Yu Gothic'

# 1. CSVファイルの読み込みとデータ取得
try:
    df = pd.read_csv(csv_file)
    data = df[column_name].values
    N = len(data)
except (FileNotFoundError, KeyError) as e:
    print(f"エラー: ファイルまたは列の読み込みに失敗しました。詳細: {e}")
    exit()

# 2. サンプリング周波数の計算
if 'time' in df.columns and len(df['time']) > 1:
    sampling_rate = 1 / (df['time'].iloc[1] - df['time'].iloc[0])
else:
    sampling_rate = 500.0
    print("警告: 'time'列がないかデータが1点のみのため、サンプリング周波数を500.0と仮定します。")

# 3. フーリエ変換 (FFT)
fft_result = np.fft.fft(data)
amplitude_spectrum = np.abs(fft_result) / N
frequency_axis = np.fft.fftfreq(N, d=1/sampling_rate)

# 正の周波数成分のみを抽出
positive_freq_mask = frequency_axis > 0
frequencies = frequency_axis[positive_freq_mask]
amplitudes = amplitude_spectrum[positive_freq_mask]

# 4. 主要な周波数成分を4つ算出
spectrum_df = pd.DataFrame({'frequency': frequencies, 'amplitude': amplitudes})
spectrum_df['freq_rounded'] = round(spectrum_df['frequency'] / (sampling_rate/N))
peak_df = spectrum_df.loc[spectrum_df.groupby('freq_rounded')['amplitude'].idxmax()]
top_peaks = peak_df.sort_values(by='amplitude', ascending=False).head(num_peaks)

# 5. 結果をコンソールに表示
print("--- 主要な周波数成分 Top 4 ---")
print(top_peaks[['frequency', 'amplitude']].to_string(index=False))
print("---------------------------------")

# 6. グラフの描画
plt.style.use('seaborn-v0_8-whitegrid')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
fig.suptitle('フーリエ変換の結果', fontsize=16)

# 6.1. 元の時系列データをプロット
time_axis = df.get('time', np.arange(N))
ax1.plot(time_axis, data)
ax1.set_title('元の時系列データ')
ax1.set_xlabel('時間')
ax1.set_ylabel('振幅')
ax1.grid(True)

# 6.2. 周波数スペクトルをプロット (ピーク表示なし)
ax2.plot(frequencies, amplitudes)
ax2.set_title('周波数スペクトル')
ax2.set_xlabel('周波数 (Hz)')
ax2.set_ylabel('振幅')
ax2.grid(True)

# x軸の範囲をナイキスト周波数までに設定
ax2.set_xlim(0, sampling_rate / 2)

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig('result_FFT_carpet_top4.png')
print("\nグラフを 'fourier_transform_simple_graph.png' として保存しました。")