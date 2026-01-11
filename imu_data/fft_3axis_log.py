import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import japanize_matplotlib  # 日本語文字化け対策ライブラリ

# --- 設定項目 ---
# 読み込むCSVファイル名
csv_file = '2kHz_imu_carpet.csv'
# フーリエ変換する列の名前（3つ指定）
column_names = ['AccX', 'AccY', 'AccZ']
# ----------------

# 1. CSVファイルの読み込み
try:
    df = pd.read_csv(csv_file)
except FileNotFoundError:
    print(f"エラー: ファイル '{csv_file}' が見つかりません。ファイル名とパスを確認してください。")
    exit()

# ★★★ 変更点1：先に全データを処理して、グラフ描画用の情報を保存する ★★★
processed_data = []
global_min_amp = float('inf')
global_max_amp = float('-inf')

print("===== 全データの解析を開始します... =====")
for column_name in column_names:
    if column_name not in df.columns:
        print(f"警告: 列 '{column_name}' が見つかりません。スキップします。")
        continue

    data = df[column_name].values
    N = len(data)

    if 'time' in df.columns and len(df['time']) > 1:
        sampling_rate = 1 / (df['time'].iloc[1] - df['time'].iloc[0])
    else:
        sampling_rate = 1729

    # FFTを実行
    fft_result = np.fft.fft(data)
    amplitude_spectrum = np.abs(fft_result) / N
    frequency_axis = np.fft.fftfreq(N, d=1 / sampling_rate)

    positive_freq_mask = frequency_axis > 0
    frequencies = frequency_axis[positive_freq_mask]
    amplitudes = amplitude_spectrum[positive_freq_mask]

    # 0や非常に小さい値を除外して最小値・最大値を探す
    valid_amps = amplitudes[amplitudes > 1e-12] # 対数スケールのため0は含めない
    if len(valid_amps) > 0:
        current_min = np.min(valid_amps)
        current_max = np.max(valid_amps)
        if current_min < global_min_amp:
            global_min_amp = current_min
        if current_max > global_max_amp:
            global_max_amp = current_max

    # 後でグラフ化するために必要な情報を辞書として保存
    processed_data.append({
        'column_name': column_name,
        'time_axis': df.get('time', np.arange(N) / sampling_rate),
        'data': data,
        'frequencies': frequencies,
        'amplitudes': amplitudes,
        'sampling_rate': sampling_rate
    })

print("===== 解析完了。統一スケールでグラフを作成します... =====")

# ★★★ 変更点2：保存したデータを使って、統一スケールでグラフを１つずつ描画する ★★★
for result in processed_data:
    column_name = result['column_name']
    
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
    fig.suptitle(f'フーリエ変換の結果 ({column_name})', fontsize=16)

    # 元の時系列データ
    ax1.plot(result['time_axis'], result['data'])
    ax1.set_title('元の時系列データ')
    ax1.set_xlabel('時間 (s)')
    ax1.set_ylabel('振幅')
    ax1.grid(True)

    # 周波数スペクトル
    ax2.plot(result['frequencies'], result['amplitudes'])
    ax2.set_title('周波数スペクトル（縦軸: 対数スケール）')
    ax2.set_xlabel('周波数 (Hz)')
    ax2.set_ylabel('振幅 (log scale)')
    ax2.set_yscale('log')
    ax2.grid(True, which="both", ls="-", alpha=0.5)

    # ★★★ 変更点3：算出した共通の最小値・最大値をY軸の範囲として設定 ★★★
    ax2.set_ylim(global_min_amp, global_max_amp)

    ax2.set_xlim(0, result['sampling_rate'] / 2)

    # グラフをファイルに保存
    output_filename = f'result_FFT_log_carpet_{column_name}.png'
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_filename)
    plt.close(fig)
    print(f"グラフを '{output_filename}' として保存しました。")

print("\n===== すべての処理が完了しました =====")