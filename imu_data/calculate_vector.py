import pandas as pd
import numpy as np

# -------------------------------------------------------------------
# ## ユーザー設定項目 ##
# -------------------------------------------------------------------

# 1. 入力するCSVファイルのパス
# 例: 'data/my_sensor_data.csv'
INPUT_CSV_PATH = 'final_filtered_data_grass.csv'

# 2. 処理結果を出力するCSVファイルのパス
# 例: 'data/resultant_vector_data.csv'
OUTPUT_CSV_PATH = 'resultant_vector_grass.csv'

# 3. 合成ベクトルを計算する元となる列の名前（3つ指定）
# CSVファイルのヘッダー（1行目）を見て、正確な名前を入力してください
INPUT_COLUMN_NAMES = ['AccX_filtered', 'AccY_filtered', 'AccZ_filtered']

# 4. 新しく作成する合成ベクトルの列名
OUTPUT_COLUMN_NAME = 'Resultant_Vector'

# -------------------------------------------------------------------


def main():
    """
    CSVファイルを読み込み、合成ベクトルを計算して結果を保存するメイン関数
    """
    print(f"処理を開始します: {INPUT_CSV_PATH}")

    # --- 1. データの読み込み ---
    try:
        df = pd.read_csv(INPUT_CSV_PATH)
    except FileNotFoundError:
        print(f"エラー: ファイルが見つかりません -> {INPUT_CSV_PATH}")
        return

    # --- 2. 列の存在チェック ---
    for col in INPUT_COLUMN_NAMES:
        if col not in df.columns:
            print(f"エラー: CSVファイルに '{col}' という列が存在しません。")
            print(f"利用可能な列: {df.columns.tolist()}")
            return

    # --- 3. 合成ベクトルの計算 ---
    # 指定された3つの列のデータを抽出
    col1 = df[INPUT_COLUMN_NAMES[0]]
    col2 = df[INPUT_COLUMN_NAMES[1]]
    col3 = df[INPUT_COLUMN_NAMES[2]]
    
    # ユークリッドノルム (sqrt(x^2 + y^2 + z^2)) を計算
    df[OUTPUT_COLUMN_NAME] = np.sqrt(col1**2 + col2**2 + col3**2)
    
    print("合成ベクトルの計算が完了しました。")
    print("結果のプレビュー:")
    print(df[[*INPUT_COLUMN_NAMES, OUTPUT_COLUMN_NAME]].head())

    # --- 4. 結果の保存 ---
    try:
        # index=False オプションで、行番号がファイルに書き出されるのを防ぎます
        df.to_csv(OUTPUT_CSV_PATH, index=False, encoding='utf-8-sig')
        print(f"\n処理が完了しました。結果は '{OUTPUT_CSV_PATH}' に保存されました。")
    except Exception as e:
        print(f"エラー: ファイルの保存に失敗しました。 -> {e}")

if __name__ == '__main__':
    main()