import pandas as pd
import numpy as np
from scipy.fft import fft, fftfreq
import matplotlib.pyplot as plt

def perform_fft_on_acceleration(file_path):
    """
    CSVファイルから加速度データを読み込み、フーリエ変換を実行して、
    各軸（X, Y, Z）の結果をグラフ化する関数。

    Args:
        file_path (str): データが格納されているCSVファイルのパス。
    """
    # CSVファイルを読み込む
    df = pd.read_csv(file_path)

    # Timestamp列をdatetimeオブジェクトに変換してサンプリング周波数を計算
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])

    # タイムスタンプの差分（秒）から平均サンプリング周期を計算
    sampling_period = df['Timestamp'].diff().dt.total_seconds().mean()
    # サンプリング周波数はサンプリング周期の逆数
    sampling_frequency = 1 / sampling_period
    
    print(f"推定サンプリング周波数: {sampling_frequency:.2f} Hz")

    # --- 各軸に対してFFTとプロットを実行 ---
    for axis in ['AccX', 'AccY', 'AccZ']:
        # 現在の軸の加速度データを取得
        acc_data = df[axis].values
        
        # データ点数
        N = len(acc_data)
        
        # フーリエ変換を実行
        yf = fft(acc_data)
        # フーリエ変換に対応する周波数軸を生成
        xf = fftfreq(N, 1 / sampling_frequency)
        
        # --- グラフ描画 ---
        plt.figure(figsize=(12, 7))
        
        # 正の周波数領域のみをプロット（yf[0:N//2]）
        # 振幅をデータ点数Nで正規化
        plt.plot(xf[:N//2], 2.0/N * np.abs(yf[0:N//2]))
        
        plt.title(f'Fourier Transform of {axis}')
        plt.xlabel('Frequency (Hz)')
        plt.ylabel('Amplitude')
        plt.grid()
        plt.show()

# --- スクリプトの実行 ---
# ファイル名を指定
csv_file = 'gravel.csv'
perform_fft_on_acceleration(csv_file)