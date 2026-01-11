import pandas as pd
import numpy as np
from scipy.io.wavfile import write
import os
import sys

def main():
    print("=== CSVデータ 音声変換ツール ===")

    # 1. CSVファイルの入力
    while True:
        csv_path = input("読み込むCSVファイル名（またはパス）を入力してください: ").strip().strip('"').strip("'")
        if os.path.exists(csv_path):
            break
        print("エラー: ファイルが見つかりません。もう一度入力してください。")

    # 2. CSVの読み込みと列の表示
    try:
        df = pd.read_csv(csv_path)
        print(f"\nファイル読み込み成功。含まれている列: {list(df.columns)}")
    except Exception as e:
        print(f"エラー: CSVファイルを読み込めませんでした。\n{e}")
        sys.exit(1)

    # 3. 対象列の選択
    while True:
        col_name = input("音声に変換したい「列名」を入力してください: ").strip()
        if col_name in df.columns:
            break
        print(f"エラー: 列 '{col_name}' は見つかりません。上記リストから正確に入力してください。")

    # 4. サンプリングレートの設定
    sr_input = input("サンプリングレート(Hz)を入力してください (Enterでデフォルト 2000): ").strip()
    if sr_input.isdigit():
        sample_rate = int(sr_input)
    else:
        sample_rate = 2000
        print(f"デフォルトの {sample_rate}Hz を使用します。")

    # 5. 出力ファイル名
    output_filename = input("保存するWAVファイル名を入力してください (Enterで 'output.wav'): ").strip()
    if not output_filename:
        output_filename = "output.wav"
    if not output_filename.lower().endswith(".wav"):
        output_filename += ".wav"

    # --- データ処理 ---
    print("\n変換処理中...")
    
    # データを取得し、数値以外が含まれている場合に備えて強制変換（エラーはNaNに）
    raw_data = pd.to_numeric(df[col_name], errors='coerce').values

    # NaN（欠損値）を0で埋める
    if np.isnan(raw_data).any():
        print("警告: データに数値以外の値や欠損が含まれていました。それらは0として扱います。")
        raw_data = np.nan_to_num(raw_data)

    # DCオフセット除去（中心を0に）
    data_centered = raw_data - np.mean(raw_data)

    # 正規化（-1.0 ～ 1.0）
    max_val = np.max(np.abs(data_centered))
    if max_val > 0:
        data_normalized = data_centered / max_val
    else:
        data_normalized = data_centered

    # 16bit PCMへ変換
    data_int16 = (data_normalized * 32767).astype(np.int16)

    # --- ファイル保存 ---
    try:
        write(output_filename, sample_rate, data_int16)
        print(f"\n完了！ ファイルを保存しました: {output_filename}")
        print(f"ファイルサイズ: {os.path.getsize(output_filename)} bytes")
    except Exception as e:
        print(f"エラー: ファイルの書き込みに失敗しました。\n{e}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n処理を中断しました。")