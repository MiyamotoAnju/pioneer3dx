import pandas as pd
import numpy as np
from scipy.fft import fft, fftfreq
from scipy.signal import find_peaks

def extract_main_frequencies(file_path, num_peaks=4):
    """
    CSVファイルから加速度データを読み込み、フーリエ変換を実行して、
    各軸の主要な周波数成分（振幅の大きい上位N個）を抽出して表示する。

    Args:
        file_path (str): データが格納されているCSVファイルのパス。
        num_peaks (int): 抽出するピークの数。
    """
    # CSVファイルを読み込む
    df = pd.read_csv(file_path)

    # Timestamp列をdatetimeオブジェクトに変換してサンプリング周波数を計算
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    sampling_period = df['Timestamp'].diff().dt.total_seconds().mean()
    sampling_frequency = 1 / sampling_period

    print(f"--- 上位{num_peaks}個の主要な周波数成分 ---")

    # 各軸に対して処理を実行
    for axis in ['AccX', 'AccY', 'AccZ']:
        # 加速度データを取得
        acc_data = df[axis].values
        N = len(acc_data)
        
        # フーリエ変換を実行
        yf = fft(acc_data)
        xf = fftfreq(N, 1 / sampling_frequency)
        
        # 振幅スペクトルを計算（正の周波数領域のみ）
        amplitude = 2.0/N * np.abs(yf[0:N//2])
        frequency_axis = xf[:N//2]
        
        # find_peaks関数でピークを検出
        # prominenceパラメータは、ピークが周囲からどれだけ際立っているかを指定し、
        # 小さなノイズによるピークを無視するのに役立ちます。
        peaks, properties = find_peaks(amplitude, prominence=0.001)
        
        # 検出されたピークの振幅を取得
        peak_amplitudes = properties['prominences']
        
        # ピークの周波数と振幅をペアにして、振幅の大きい順に並べ替え
        peak_info = sorted(
            zip(frequency_axis[peaks], peak_amplitudes), 
            key=lambda item: item[1], 
            reverse=True
        )
        
        # 結果を表示
        print(f"\n[{axis}]")
        if not peak_info:
            print("顕著なピークは見つかりませんでした。")
        else:
            for i, (freq, amp) in enumerate(peak_info[:num_peaks]):
                print(f"  {i+1}. 周波数: {freq:.2f} Hz (振幅: {amp:.4f})")

# --- スクリプトの実行 ---
csv_file = 'gravel.csv'
extract_main_frequencies(csv_file, num_peaks=4)