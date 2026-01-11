import pandas as pd
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt

# CSVファイルを読み込む
file_path = 'NFD_IMU_15_r_20250808_001905.csv'
df = pd.read_csv(file_path, parse_dates=['Timestamp'], index_col='Timestamp')

# 加速度データを選択
acc_data = {
    'AccX': df['AccX'],
    'AccY': df['AccY'],
    'AccZ': df['AccZ']
}

# サンプリング周波数を計算（データのタイムスタンプから）
# タイムスタンプの差分の平均を計算し、その逆数をとる
sampling_frequency = 1 / df.index.to_series().diff().dt.total_seconds().mean()
print(f"推定サンプリング周波数: {sampling_frequency:.2f} Hz")


# 各加速度データに対してスペクトログラムを作成
for axis, data in acc_data.items():
    # 短時間フーリエ変換（STFT）を実行
    # npersegはセグメントごとのデータ点数。周波数分解能と時間分解能のトレードオフを調整します。
    f, t, Zxx = signal.stft(data, fs=sampling_frequency, nperseg=256)

    # スペクトログラムをプロット
    plt.figure(figsize=(12, 6))
    # Zxxの絶対値を取り、対数スケール（デシベル）に変換して表示
    plt.pcolormesh(t, f, np.abs(Zxx), shading='gouraud')
    plt.title(f'Spectrogram of {axis}')
    plt.ylabel('Frequency [Hz]')
    plt.xlabel('Time [sec]')
    plt.colorbar(label='Intensity')
    # 表示する周波数の範囲を調整（必要に応じて）
    # plt.ylim(0, sampling_frequency / 4) # 例：ナイキスト周波数の半分まで表示
    plt.show()