import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# --- 設定項目 ---
# 読み込むCSVファイル名
csv_file = '2kHz_imu_grass.csv'
# フーリエ変換する列の名前
column_name = 'AccZ'
# 検出する主要周波数の数
num_peaks = 500
# ----------------

# 日本語フォントの設定
# Macの場合は 'Hiragino Maru Gothic Pro' など、環境に合わせて変更してください
plt.rcParams['font.family'] = 'MS Gothic'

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
phase_spectrum = np.angle(fft_result)  # 位相情報の取得

frequency_axis = np.fft.fftfreq(N, d=1/sampling_rate)

# 正の周波数成分のみを抽出
positive_freq_mask = frequency_axis > 0
frequencies = frequency_axis[positive_freq_mask]
amplitudes = amplitude_spectrum[positive_freq_mask]
phases = phase_spectrum[positive_freq_mask]

# 4. 主要な周波数成分を4つ算出
# 振幅が大きい順にインデックスを取得
sorted_indices = np.argsort(amplitudes)[::-1]
top_indices = sorted_indices[:num_peaks]

# 結果をコンソールに表示
top_peaks = pd.DataFrame({
    'frequency': frequencies[top_indices],
    'amplitude': amplitudes[top_indices],
    'phase': phases[top_indices]
})

print("--- 主要な周波数成分 Top 4 ---")
print(top_peaks.to_string(index=False))
print("---------------------------------")

# 5. 合成波の作成
# 時間軸の作成
t = df['time'].values if 'time' in df.columns else np.arange(N) / sampling_rate

# 直流成分（データの平均値）を初期値とする
dc_component = np.mean(data)
synthetic_wave = np.full_like(t, dc_component)

# Top 4の波を足し合わせて合成
for i in top_indices:
    amp = amplitudes[i]
    freq = frequencies[i]
    phase = phases[i]
    
    # 余弦波を作成して加算 (振幅を元のスケールに戻すため2倍する)
    component_wave = 2 * amp * np.cos(2 * np.pi * freq * t + phase)
    synthetic_wave += component_wave


# 6. グラフの描画 (個別に表示)

# --- グラフ1: 元の時系列データ ---
plt.figure(figsize=(10, 4))
plt.plot(t, data, label='Original Data', alpha=0.7)
plt.title('Original Time Series Data')
plt.xlabel('Time (s)')
plt.ylabel('Amplitude')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.ylim(0.4, 2.0)
plt.show() # ここで1つ目を表示

# --- グラフ2: 周波数スペクトル ---
plt.figure(figsize=(10, 4))
plt.plot(frequencies, amplitudes)
plt.scatter(frequencies[top_indices], amplitudes[top_indices], color='red', zorder=5, label='Top Peaks')
plt.title('Frequency Spectrum')
plt.xlabel('Frequency (Hz)')
plt.ylabel('Amplitude')
plt.legend()
plt.grid(True)
plt.xlim(0, 50) # 低周波帯域を拡大
plt.tight_layout()
plt.show() # ここで2つ目を表示

# --- グラフ3: 合成波との比較 ---
plt.figure(figsize=(10, 4))
#plt.plot(t, data, label='Original Data', alpha=0.5, color='gray')#元データ
#plt.plot(t, synthetic_wave, label=f'Synthetic Wave (Top {num_peaks} components)', color='red', alpha=0.8, linestyle='--')
plt.plot(t, synthetic_wave, color='blue', lw=1)
#plt.title('Synthetic Wave of Top Frequency Components')
plt.xlabel('Time (s)')
plt.ylabel('Amplitude(g)')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.ylim(0.4, 2.0)
plt.savefig('grass_acc_3.pdf')
plt.show() # ここで3つ目を表示

"""
# 6. グラフの描画
plt.style.use('seaborn-v0_8-whitegrid')
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 15))
fig.suptitle('result', fontsize=16)

# 6.1. 元の時系列データをプロット
ax1.plot(t, data, label='Accel', alpha=0.7)
ax1.set_title('Acceleration')
ax1.set_ylabel('Amplitude')
ax1.legend()
ax1.grid(True)


# 6.2. 周波数スペクトルをプロット
ax2.plot(frequencies, amplitudes)
ax2.scatter(frequencies[top_indices], amplitudes[top_indices], color='red', zorder=5, label='Top 4 Peaks')
ax2.set_title('Spectrum')
ax2.set_xlabel('frequency (Hz)')
ax2.set_ylabel('Amplitude')
ax2.set_xlim(0, sampling_rate / 2) # ナイキスト周波数まで
ax2.legend()
ax2.grid(True)


# 6.3. 合成波をプロット
ax3.plot(t, data, label='Accel', color='lightgray', alpha=0.5) # 比較用に元データを薄く表示
ax3.plot(t, synthetic_wave, label=f'combined wave (Top {num_peaks})', color='orange', linewidth=2)
#ax3.set_title(f'合成波 (主要{num_peaks}成分の合成)')
ax3.set_xlabel('time')
ax3.set_ylabel('Amplitude')
ax3.legend()
ax3.grid(True)

plt.tight_layout(rect=[0, 0, 1, 0.96])

# 保存せずに表示する
plt.show()
"""

"""
output_params_file = 'wave_params_carpet.csv'
top_peaks.to_csv(output_params_file, index=False)
print(f"合成波のパラメータを {output_params_file} に保存しました。")
"""