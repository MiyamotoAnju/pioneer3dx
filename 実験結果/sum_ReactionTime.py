import pandas as pd
import os

def prepare_dataset():
    # 入力ファイルと条件の対応
    files = {
        'A': 'SUMMARY_CONDITION_A.csv',
        'B': 'SUMMARY_CONDITION_B.csv',
        'C': 'SUMMARY_CONDITION_C.csv'
    }

    all_data = []
    print("--- データの読み込みと集計を開始します ---")

    for condition, filepath in files.items():
        if not os.path.exists(filepath):
            print(f"警告: ファイルが見つかりません -> {filepath}")
            continue

        # CSV読み込み
        df = pd.read_csv(filepath)
        
        # ファイル名から被験者IDを抽出する関数
        # 想定形式: NFD_001_A_REACTION.csv -> ID: 001
        def extract_subject_id(filename):
            parts = filename.split('_')
            if len(parts) > 1:
                return parts[1]
            return "Unknown"

        # Subject_ID列を作成
        df['Subject_ID'] = df['Source_File'].apply(extract_subject_id)
        
        # 被験者ごとに「反応時間」の平均値を算出
        # (1人の被験者が複数回エンターを押しているため平均をとる)
        subject_means = df.groupby('Subject_ID')['Reaction_Time'].mean().reset_index()
        
        # 条件ラベル(A, B, C)を追加
        subject_means['Condition'] = condition
        
        all_data.append(subject_means)
        print(f"条件 {condition}: {len(subject_means)} 名分のデータを処理しました。")

    # 全条件のデータを縦に結合
    if all_data:
        final_df = pd.concat(all_data, ignore_index=True)
        
        # 結果をCSVに保存
        output_filename = 'summary_reactiontime.csv'
        final_df.to_csv(output_filename, index=False)
        
        print("\n--- 完了 ---")
        print(f"整形済みデータを保存しました: {output_filename}")
        print("データ先頭:")
        print(final_df.head())
    else:
        print("エラー: データが結合できませんでした。")

if __name__ == "__main__":
    prepare_dataset()