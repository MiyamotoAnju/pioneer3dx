import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('agg')

# --- 設定項目 ---
# 読み込むCSVファイル名
csv_file = '2kHz_imu_carpet.csv'
# フーリエ変換する列の名前
column_name = 'AccZ'
# ----------------

# 1. CSVファイルの読み込み
try:
    df = pd.read_csv(csv_file)
except FileNotFoundError:
    print(f"エラー: ファイル '{csv_file}' が見つかりません。")
    exit()

# 2. 指定された列のデータを取得
if column_name not in df.columns:
    print(f"エラー: 列 '{column_name}' がCSVファイルに存在しません。")
    exit()

data = df[column_name].values
N = len(data) # データ数


# サンプリング周波数 (Hz)
# 時間の列がある場合は、それをもとに計算する
if 'time' in df.columns:
    # 時間の差分からサンプリング周期を計算し、その逆数を周波数とする
    sampling_rate = 1 / (df['time'].iloc[1] - df['time'].iloc[0])
else:
    # 時間の列がない場合は、仮に1.0とする
    sampling_rate = 1729
    print("警告: 'time'列が見つからないため、サンプリング周波数を1.0と仮定します。")


# 3. フーリエ変換 (FFT)
# 高速フーリエ変換を実行
fft_result = np.fft.fft(data)
# 振幅スペクトルを計算 (絶対値を取り、データ数で正規化)
amplitude_spectrum = np.abs(fft_result) / N

# 4. 周波数軸の作成
# 周波数分解能は sampling_rate / N
frequency_axis = np.fft.fftfreq(N, d=1/sampling_rate)

# 5. グラフの描画
plt.style.use('seaborn-v0_8-whitegrid') # グラフのスタイルを指定
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
fig.suptitle('フーリエ変換の結果', fontsize=16)

# 5.1. 元の時系列データをプロット
time_axis = df.get('time', np.arange(N)) # 時間軸があれば使用
ax1.plot(time_axis, data)
ax1.set_title('元の時系列データ')
ax1.set_xlabel('時間')
ax1.set_ylabel('振幅')

# 5.2. 周波数スペクトルをプロット (正の周波数成分のみ)
# FFTの結果は対称なので、半分のデータで良い
positive_frequency_mask = frequency_axis > 0
ax2.plot(frequency_axis[positive_frequency_mask], amplitude_spectrum[positive_frequency_mask])
ax2.set_title('周波数スペクトル')
ax2.set_xlabel('周波数 (Hz)')
ax2.set_ylabel('振幅')
# 主要なピークがわかりやすいようにx軸の範囲を調整
ax2.set_xlim(0, sampling_rate / 2) # ナイキスト周波数まで表示

plt.tight_layout(rect=[0, 0, 1, 0.96]) # タイトルが重ならないように調整
plt.show()
#plt.savefig('FFT_2kHz_carpet_z.png')

#print("グラフを保存しました。")