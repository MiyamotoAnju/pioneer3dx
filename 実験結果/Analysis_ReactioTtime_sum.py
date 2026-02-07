#指定の条件の反応時間を全て解析するコード
import pandas as pd
import os
import glob  # ファイル検索用に追加

def analyze_reaction_times(file_path):
    """
    指定されたCSVファイルを読み込み、路面変化に対する反応時間を解析する関数
    戻り値: 解析結果のリスト（辞書型）
    """
    if not os.path.exists(file_path):
        print(f"エラー: ファイルが見つかりません -> {file_path}")
        return []

    try:
        # CSVの読み込み
        df = pd.read_csv(file_path)
        
        
        # 列名の前後の空白を削除（エラー防止）
        df.columns = df.columns.str.strip()
        
        # 必要な列があるか確認
        required_cols = ['Elapsed_Time', 'Grass', 'Gravel', 'Carpet', 'Event']
        if not all(col in df.columns for col in required_cols):
            print(f"スキップ: {file_path} に必要な列が含まれていません。")
            return []

        # Event列の欠損値を空文字に置換し、文字列型にする
        df['Event'] = df['Event'].fillna('').astype(str)

        # "ENTER" (または任意の文字) が含まれる行を抽出
        event_rows = df[df['Event'].str.contains('ENTER', case=False, na=False)]

        if event_rows.empty:
            print(f"情報: {os.path.basename(file_path)} にはエンターキー押下の記録がありませんでした。")
            return []

        results = []
        filename_only = os.path.basename(file_path)

        print(f"\n--- 解析実行中: {filename_only} ---")
        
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
            
            # 現在の確率が80%未満の場合の警告 (計算はスキップ)
            if max_prob < 0.8:
                print(f"  [警告] Time:{press_time:.4f}s - 確率不足({max_prob:.2f})のためスキップ")
                continue

            # 現在の行から過去に遡ってデータを探索
            past_data = df.iloc[:index]
            
            # 逆順に探索して、対象の路面確率が0.8を下回っている「最後の行」を探す
            below_threshold = past_data[past_data[max_terrain] < 0.8]
            
            if not below_threshold.empty:
                last_below_index = below_threshold.index[-1]
                if last_below_index + 1 < len(df):
                    threshold_row = df.iloc[last_below_index + 1]
                    threshold_time = threshold_row['Elapsed_Time']
                else:
                    threshold_time = press_time
            else:
                threshold_time = df.iloc[0]['Elapsed_Time']

            # 反応時間を計算
            reaction_time = press_time - threshold_time
            
            # 結果リストに追加（ファイル名も含める）
            results.append({
                'Source_File': filename_only,
                'Press_Time': press_time,
                'Detected_Terrain': max_terrain,
                'Threshold_Crossed_Time': threshold_time,
                'Reaction_Time': reaction_time
            })

            print(f"  OK: 認識={max_terrain} | 変化検知={threshold_time:.4f}s -> 押下={press_time:.4f}s | 反応={reaction_time:.4f}秒")

        # 個別の結果をCSVとして保存
        if results:
            result_df = pd.DataFrame(results)
            output_filename = file_path.replace('.csv', '_ANALYSIS.csv')
            result_df.to_csv(output_filename, index=False)
            print(f"  -> 保存完了: {output_filename}")
        
        return results

    except Exception as e:
        print(f"エラー発生 ({file_path}): {e}")
        return []

# --- メイン処理 ---
if __name__ == "__main__":
    # 1. 解析したい実験条件を指定（ユーザーに入力させる）
    print("解析したい実験条件を入力してください (A, B, または C)")
    target_condition = input("条件 >> ").strip().upper() # 小文字で入力されても大文字に変換
    
    # 2. ファイル検索パターンの作成
    # 例: "NFD_*_A_REACTION.csv"
    search_pattern = f"NFD_*_{target_condition}_REACTION.csv"
    
    # ディレクトリ内の該当ファイルを全て取得
    files = glob.glob(search_pattern)
    
    # ファイルが見つかったか確認
    if not files:
        print(f"\n警告: 条件 '{target_condition}' に一致するファイルが見つかりませんでした。")
        print(f"現在のフォルダ内を '{search_pattern}' で検索しました。")
    else:
        print(f"\n=== 条件 {target_condition} の一括解析を開始します（対象ファイル数: {len(files)}） ===")
        
        all_results_buffer = []

        # 3. 見つかった各ファイルに対して解析を実行
        for file_path in files:
            # 既に解析済みのファイル(_ANALYSISつき)は除外する処理
            if "_ANALYSIS" in file_path:
                continue
                
            file_results = analyze_reaction_times(file_path)
            all_results_buffer.extend(file_results)
        
        # 4. 全ファイルのまとめCSVを出力（オプション）
        if all_results_buffer:
            summary_df = pd.DataFrame(all_results_buffer)
            
            # 反応時間の平均などを計算して表示
            mean_reaction = summary_df['Reaction_Time'].mean()
            std_reaction = summary_df['Reaction_Time'].std()
            
            print(f"\n=== 全体集計結果 (条件: {target_condition}) ===")
            print(f"総データ数: {len(summary_df)} 件")
            print(f"平均反応時間: {mean_reaction:.4f} 秒")
            print(f"標準偏差    : {std_reaction:.4f}")
            
            # まとめたファイルを保存
            summary_filename = f"SUMMARY_CONDITION_{target_condition}.csv"
            summary_df.to_csv(summary_filename, index=False)
            print(f"\n全データの集計ファイルを保存しました: {summary_filename}")
        
        print("\n全ての処理が完了しました。")