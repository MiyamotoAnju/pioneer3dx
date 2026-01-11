import pandas as pd
import numpy as np
from scipy.signal import butter, filtfilt, welch

# -------------------------------------------------------------------
# ## ユーザー設定項目 ##
# -------------------------------------------------------------------

# 1. 入力するCSVファイルのパス
# 例: 'data/my_sensor_data.csv'
INPUT_CSV_PATH = 'filtered_resultant_vector_gravel.csv'

# 2. 処理結果を出力するCSVファイルのパス
# 例: 'data/filtered_data.csv'
OUTPUT_CSV_PATH = 'final_filtered_data_grass.csv'

# 3. 加速度データが含まれる列の名前（3つ指定）
# CSVファイルのヘッダー（1行目）を見て、正確な名前を入力してください
ACCEL_COLUMN_NAMES = ['AccX', 'AccY', 'AccZ']

# 4. センサーのサンプリング周波数 (Hz)
# この値を正確に設定することが、フィルタの性能に大きく影響します
SAMPLING_RATE = 500.0

# -------------------------------------------------------------------

def determine_lowpass_cutoff(signal, fs, energy_threshold=0.99, max_cutoff=40.0):
    """
    周波数分析を行い、信号エネルギーの99%が含まれる周波数を算出する。
    
    Args:
        signal (np.array): 解析対象の信号データ
        fs (float): サンプリング周波数
        energy_threshold (float): エネルギーのしきい値 (例: 0.99は99%)
        max_cutoff (float): カットオフ周波数の上限値
        
    Returns:
        float: 決定されたローパスフィルタのカットオフ周波数
    """
    # Welch法でパワースペクトル密度を推定
    frequencies, psd = welch(signal, fs, nperseg=fs*2)
    
    # 各周波数ビンのパワーを計算し、累積和を求める
    power = psd * (frequencies[1] - frequencies[0])
    cumulative_power = np.cumsum(power)
    total_power = cumulative_power[-1]
    
    # しきい値を超えるインデックスを見つける
    try:
        cutoff_index = np.where(cumulative_power >= energy_threshold * total_power)[0][0]
        determined_cutoff = frequencies[cutoff_index]
    except IndexError:
        # しきい値に達しない場合は、上限値を返す
        return max_cutoff
        
    # 上限値を超えないように調整
    return min(determined_cutoff, max_cutoff)

def main():
    """
    CSVファイルを読み込み、フィルタ処理を行って結果を保存するメイン関数
    """
    print(f"処理を開始します: {INPUT_CSV_PATH}")

    # --- 1. データの読み込み ---
    try:
        df = pd.read_csv(INPUT_CSV_PATH)
    except FileNotFoundError:
        print(f"エラー: ファイルが見つかりません -> {INPUT_CSV_PATH}")
        return

    # 指定された列が存在するかチェック
    for col in ACCEL_COLUMN_NAMES:
        if col not in df.columns:
            print(f"エラー: CSVファイルに '{col}' という列が存在しません。")
            return
            
    # --- 2. カットオフ周波数の決定 ---
    
    # ハイパスフィルタは重力(0Hz)除去のため、標準的な値に固定
    fc_high = 0.5
    
    # ローパスフィルタは周波数分析から決定 (最初の加速度列を代表として使用)
    signal_for_analysis = df[ACCEL_COLUMN_NAMES[0]].dropna().values
    fc_low = determine_lowpass_cutoff(signal_for_analysis, SAMPLING_RATE)

    print("\n--- カットオフ周波数の決定結果 ---")
    print(f"ハイパスフィルタ (重力除去): {fc_high:.2f} Hz")
    print(f"ローパスフィルタ (ノイズ除去): {fc_low:.2f} Hz (信号エネルギーの99%を保持)")
    print("---------------------------------\n")

    # --- 3. フィルタの設計と適用 ---
    filter_order = 4
    nyq = 0.5 * SAMPLING_RATE
    
    # バターワースフィルタを設計
    b_low, a_low = butter(filter_order, fc_low / nyq, btype='low', analog=False)
    b_high, a_high = butter(filter_order, fc_high / nyq, btype='high', analog=False)
    
    # 各列にフィルタを適用
    for col in ACCEL_COLUMN_NAMES:
        signal = df[col].dropna().values
        # ローパス -> ハイパスの順でフィルタを適用 (バンドパス処理)
        lp_filtered = filtfilt(b_low, a_low, signal)
        bp_filtered = filtfilt(b_high, a_high, lp_filtered)
        
        # 新しい列として結果をDataFrameに追加
        df[col + '_filtered'] = pd.Series(bp_filtered)

    # --- 4. 結果の保存 ---
    try:
        df.to_csv(OUTPUT_CSV_PATH, index=False, encoding='utf-8-sig')
        print(f"処理が完了しました。結果は '{OUTPUT_CSV_PATH}' に保存されました。")
    except Exception as e:
        print(f"エラー: ファイルの保存に失敗しました。 -> {e}")

if __name__ == '__main__':
    main()