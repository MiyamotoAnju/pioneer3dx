import pandas as pd
import glob
import re

# 1. データの保存先（ファイル名のパターンに一致するものを取得）
file_list = glob.glob('NFD_*_*_RTLX.csv')

all_data = []

# 各次元の名前（質問順）
columns = [
    'Mental', 'Physical', 'Temporal', 'Performance', 'Effort', 'Frustration'
]

for file_path in file_list:
    # 2. ファイル名から被験者IDと条件を抽出
    # 例: NFD_001_A_RTLX.csv -> ID: 001, Condition: A
    match = re.search(r'NFD_(.*)_(.*)_RTLX.csv', file_path)
    if match:
        subject_id = match.group(1)
        condition = match.group(2)
        
        # 3. CSVファイルを読み込む
        # ヘッダーがないため header=None で読み込み
        df = pd.read_csv(file_path, header=None)
        
        # 1行のデータをリスト化
        scores = df.iloc[0].tolist()
        
        # 4. ID、条件、スコアを組み合わせて1行のデータにする
        row = [subject_id, condition] + scores
        all_data.append(row)

# 5. データフレームを作成して保存
final_df = pd.DataFrame(all_data, columns=['Subject_ID', 'Condition'] + columns)

# 被験者IDと条件でソート（見やすくするため）
final_df = final_df.sort_values(['Subject_ID', 'Condition'])

# 統合した結果をCSVとして保存
final_df.to_csv('summary_rtlx.csv', index=False, encoding='utf-8-sig')

print(f"統合完了: {len(final_df)}件のデータを summary_rtlx.csv に保存しました。")