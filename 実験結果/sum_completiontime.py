import pandas as pd
import os

# 設定
subjects = [f"{i:03}" for i in range(1, 13)]  # 001～012
conditions = ['A', 'B', 'C']
results = []

# 各ファイルを順番に読み込む
for sub in subjects:
    for cond in conditions:
        filename = f"NFD_{sub}_{cond}_REACTION.csv"
        
        # ファイルが存在するか確認して読み込む
        if os.path.exists(filename):
            df = pd.read_csv(filename)
            
            # タスク完了時間（Elapsed_Time列の最後の値）を取得
            completion_time = df['Elapsed_Time'].iloc[-1]
            
            # リストに追加
            results.append({
                'Subject_ID': sub,
                'Condition': cond,
                'Completion_Time': completion_time
            })
        else:
            print(f"Warning: {filename} が見つかりませんでした。")

# データフレームに変換して保存
summary_df = pd.DataFrame(results)
summary_df.to_csv('summary_completion_times.csv', index=False)

print("まとめ処理が完了しました。'summary_completion_times.csv' を作成しました。")
print(summary_df.head())