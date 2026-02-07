import pandas as pd
import os

def analyze_reaction_times(file_path):
    """
    指定されたCSVファイルを読み込み、路面変化に対する反応時間を解析する関数
    """
    if not os.path.exists(file_path):
        print(f"エラー: ファイルが見つかりません -> {file_path}")
        return

    try:
        # CSVの読み込み
        df = pd.read_csv(file_path)
        
        # 列名の前後の空白を削除（エラー防止）
        df.columns = df.columns.str.strip()
        
        # 必要な列があるか確認
        required_cols = ['Elapsed_Time', 'Grass', 'Gravel', 'Carpet', 'Event']
        if not all(col in df.columns for col in required_cols):
            print(f"エラー: 必要な列がCSVに含まれていません。含まれている列: {df.columns.tolist()}")
            return

        # Event列の欠損値を空文字に置換し、文字列型にする
        df['Event'] = df['Event'].fillna('').astype(str)

        # "ENTER" (または任意の文字) が含まれる行を抽出
        # ※実際のファイルでは "ENTER_PRESSED" と記録されています
        event_rows = df[df['Event'].str.contains('ENTER', case=False, na=False)]

        if event_rows.empty:
            print("警告: 'Event'列にエンターキー押下(ENTER)の記録が見つかりませんでした。")
            return

        results = []

        print(f"--- 解析結果: {os.path.basename(file_path)} ---")
        
        for index, row in event_rows.iterrows():
            press_time = row['Elapsed_Time']
            
            # その時点での各路面の確率を取得
            probs = {
                'Grass': row['Grass'],
                'Gravel': row['Gravel'],
                'Carpet': row['Carpet']
            }
            
            # 最も確率が高い路面を特定
            max_terrain = max(probs, key=probs.get)
            max_prob = probs[max_terrain]
            
            # 現在の確率が80%未満の場合の警告
            if max_prob < 0.8:
                print(f"Time: {press_time:.4f}s - 警告: エンター押下時の最大確率({max_terrain})が80%未満です({max_prob:.4f})。計算をスキップします。")
                continue

            # 現在の行から過去に遡ってデータを探索
            # 現在の行より前のデータを取得
            past_data = df.iloc[:index]
            
            # 逆順に探索して、対象の路面確率が0.8を下回っている「最後の行」を探す
            # つまり、その「次の行」が0.8を超え始めた瞬間となる
            below_threshold = past_data[past_data[max_terrain] < 0.8]
            
            if not below_threshold.empty:
                # 0.8を下回っていた最後の時刻のインデックスを取得
                last_below_index = below_threshold.index[-1]
                
                # その次の行（0.8を超えた最初の行）を取得
                # ※インデックスが連続していると仮定
                if last_below_index + 1 < len(df):
                    threshold_row = df.iloc[last_below_index + 1]
                    threshold_time = threshold_row['Elapsed_Time']
                else:
                    # エラーハンドリング（通常ここには来ない）
                    threshold_time = press_time
            else:
                # 記録開始時点からずっと80%を超えていた場合
                threshold_time = df.iloc[0]['Elapsed_Time']

            # 反応時間を計算
            reaction_time = press_time - threshold_time
            
            results.append({
                'Press_Time': press_time,
                'Detected_Terrain': max_terrain,
                'Threshold_Crossed_Time': threshold_time,
                'Reaction_Time': reaction_time
            })

            print(f"押下時刻: {press_time:.4f}s | 認識地面: {max_terrain} | 80%超過時刻: {threshold_time:.4f}s | 反応時間: {reaction_time:.4f}秒")

        # 結果をCSVとして保存する場合（オプション）
        if results:
            result_df = pd.DataFrame(results)
            output_filename = file_path.replace('.csv', '_ANALYSIS.csv')
            result_df.to_csv(output_filename, index=False)
            print(f"\n詳細な解析結果を保存しました: {output_filename}")

    except Exception as e:
        print(f"予期せぬエラーが発生しました: {e}")

# --- メイン処理 ---
if __name__ == "__main__":
    # 解析したいCSVファイル名を指定してください
    target_file = "NFD_002_B_REACTION.csv" 
    
    analyze_reaction_times(target_file)