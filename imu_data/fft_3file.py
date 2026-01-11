import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
from matplotlib import font_manager

# --- 日本語フォント設定 ---
# ご自身の環境に合わせてフォントへのパスを指定してください
# 例: Windowsの場合
font_path = r"C:\Windows\Fonts\meiryo.ttc"
# 例: macOSの場合
# font_path = r"/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
# 例: Linuxの場合 (インストールされている場合)
# font_path = r"/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

# フォントプロパティを設定
try:
    font_props = font_manager.FontProperties(fname=font_path)
    plt.rcParams["font.family"] = font_props.get_name()
except FileNotFoundError:
    print(f"警告: 指定されたフォント '{font_path}' が見つかりません。デフォルトのフォントを使用します。")
    print("日本語が文字化けする可能性があります。")


# --- 設定項目 ---
# 読み込むCSVファイル名 (3つ指定)
csv_files = ['2kHz_imu_gravel.csv', '2kHz_imu_grass.csv', '2kHz_imu_carpet.csv']
# 各CSVファイルでフーリエ変換する列の名前 (3つ指定)
column_names = ['AccZ', 'AccZ', 'AccZ']
# 検出する主要周波数の数
num_peaks = 4
# ----------------

# --- 全データの縦軸スケールを合わせるための前処理 ---
global_min = np.inf
global_max = -np.inf

print("===== グラフの縦軸スケールを合わせるために、全データの最小値・最大値を確認します =====")
for csv_file, column_name in zip(csv_files, column_names):
    try:
        df_pre = pd.read_csv(csv_file)
        if column_name in df_pre.columns:
            data = df_pre[column_name].values
            current_min = np.min(data)
            current_max = np.max(data)
            if current_min < global_min:
                global_min = current_min
            if current_max > global_max:
                global_max = current_max
            print(f"'{csv_file}' ('{column_name}') の範囲: {current_min:.4f} 〜 {current_max:.4f}")
        else:
            print(f"警告: ファイル '{csv_file}' に列 '{column_name}' が見つかりません。")
    except FileNotFoundError:
        print(f"エラー: ファイル '{csv_file}' が見つかりません。スキップします。")
print("======================================================================")


# --- メイン処理 ---
# 1. 指定された各ファイルと列の組み合わせに対してFFTを実行
for csv_file, column_name in zip(csv_files, column_names):
    print(f"\n===== '{csv_file}' の '{column_name}' の解析を開始します =====")

    # 1.1. CSVファイルの読み込み
    try:
        df = pd.read_csv(csv_file)
    except FileNotFoundError:
        print(f"エラー: ファイル '{csv_file}' が見つかりません。次の処理に進みます。")
        continue

    # 1.2. 列データの取得
    if column_name not in df.columns:
        print(f"警告: 列 '{column_name}' がCSVファイルに見つかりません。スキップします。")
        continue

    data = df[column_name].values
    N = len(data)

    # 1.3. サンプリング周波数の計算
    if 'time' in df.columns and len(df['time']) > 1:
        # 時間の差分が一定でない場合を考慮し、平均を取る
        sampling_rate = 1 / np.mean(np.diff(df['time']))
    else:
        # ファイル名からサンプリング周波数を推定 (例: '2kHz_...' -> 2000)
        try:
            rate_in_khz = float(''.join(filter(str.isdigit, csv_file.split('k')[0])))
            sampling_rate = rate_in_khz * 1000
            print(f"警告: 'time'列がないため、ファイル名からサンプリング周波数を{sampling_rate}Hzと仮定します。")
        except (ValueError, IndexError):
            sampling_rate = 2000  # デフォルト値
            print(f"警告: 'time'列がなくファイル名からも推定できませんでした。サンプリング周波数を{sampling_rate}Hzと仮定します。")


    # 1.4. フーリエ変換 (FFT)
    fft_result = np.fft.fft(data)
    amplitude_spectrum = np.abs(fft_result) / N
    frequency_axis = np.fft.fftfreq(N, d=1 / sampling_rate)

    # 正の周波数成分のみを抽出
    positive_freq_mask = frequency_axis > 0
    frequencies = frequency_axis[positive_freq_mask]
    amplitudes = amplitude_spectrum[positive_freq_mask]

    # 1.5. 主要な周波数成分を算出
    peaks, _ = find_peaks(amplitudes, height=0)

    if len(peaks) > 0:
        peak_amplitudes = amplitudes[peaks]
        peak_frequencies = frequencies[peaks]
        top_peak_indices = np.argsort(peak_amplitudes)[::-1][:num_peaks]
        top_freqs = peak_frequencies[top_peak_indices]
        top_amps = peak_amplitudes[top_peak_indices]
    else:
        top_freqs, top_amps = [], []

    # 1.6. 結果をコンソールに表示
    print(f"--- '{column_name}' の主要な周波数成分 Top {num_peaks} ---")
    if len(top_freqs) > 0:
        result_df = pd.DataFrame({'frequency (Hz)': top_freqs, 'amplitude': top_amps})
        print(result_df.to_string(index=False))
    else:
        print("ピークが見つかりませんでした。")
    print("---------------------------------")

    # 1.7. グラフの描画
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
    fig.suptitle(f'フーリエ変換の結果 ({csv_file} - {column_name})', fontsize=16)

    # 元の時系列データ
    time_axis = df.get('time', np.arange(N) / sampling_rate)
    ax1.plot(time_axis, data)
    ax1.set_title('元の時系列データ')
    ax1.set_xlabel('時間 (s)')
    ax1.set_ylabel('振幅')
    # ★★★ 縦軸のスケールを統一 ★★★
    ax1.set_ylim(global_min * 1.1, global_max * 1.1)
    ax1.grid(True)

    # 周波数スペクトル
    ax2.plot(frequencies, amplitudes, label='スペクトル')
    ax2.set_title('周波数スペクトル')
    ax2.set_xlabel('周波数 (Hz)')
    ax2.set_ylabel('振幅')
    ax2.grid(True)
    
    # x軸の範囲をナイキスト周波数までに設定
    ax2.set_xlim(0, sampling_rate / 2)
    if len(amplitudes) > 0:
        ax2.set_ylim(0, np.max(amplitudes) * 1.1)

    # 1.8. グラフをファイルに保存
    # ファイル名が重複しないように、CSVファイル名と列名から生成
    base_filename = csv_file.replace('.csv', '')
    output_filename = f'result_FFT_{base_filename}_{column_name}.png'
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_filename)
    plt.close(fig)
    print(f"グラフを '{output_filename}' として保存しました。")

print("\n===== すべての処理が完了しました =====")