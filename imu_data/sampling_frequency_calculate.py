import pandas as pd

# CSVファイルを読み込みます
df = pd.read_csv('2kHz_imu_grass.csv')

# 'Timestamp'列をdatetimeオブジェクトに変換します
df['Timestamp'] = pd.to_datetime(df['Timestamp'])

# 最初のタイムスタンプと最後のタイムスタンプの差を計算します
time_difference = df['Timestamp'].iloc[-1] - df['Timestamp'].iloc[0]

# データの総数を取得します
n_samples = len(df)

# サンプリング周波数を計算します
# (サンプル数 - 1) / 時間（秒）
sampling_frequency = (n_samples - 1) / time_difference.total_seconds()

print(f"合計時間: {time_difference}")
print(f"サンプル数: {n_samples}")
print(f"計算されたサンプリング周波数: {sampling_frequency} Hz")