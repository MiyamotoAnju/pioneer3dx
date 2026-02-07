import pandas as pd
from scipy import stats
from statsmodels.stats.anova import AnovaRM
from statsmodels.stats.multitest import multipletests
import os
import matplotlib.pyplot as plt
import seaborn as sns

def analyze_reaction_time_summary():
    file_path = 'summary_reactiontime.csv'
    
    # 1. データの読み込み
    if not os.path.exists(file_path):
        print(f"エラー: {file_path} が見つかりません。")
        return

    df = pd.read_csv(file_path)
    
    # Subject_IDをカテゴリカルデータ（文字列）として扱う
    df['Subject_ID'] = df['Subject_ID'].astype(str)
    
    print("--- データを読み込みました ---")
    
    # 2. データの整合性チェック（欠損値の確認）
    conditions = ['A', 'B', 'C']
    valid_subjects = []
    
    for subject in df['Subject_ID'].unique():
        sub_data = df[df['Subject_ID'] == subject]
        if set(sub_data['Condition'].unique()) == set(conditions) and len(sub_data) == 3:
            valid_subjects.append(subject)
            
    print(f"全被験者数: {len(df['Subject_ID'].unique())} 名")
    print(f"分析対象（データ完備）: {len(valid_subjects)} 名")
    
    if len(valid_subjects) < 3:
        print("エラー: 統計分析を行うのに十分な被験者数がありません。")
        return

    # 有効なデータのみにフィルタリング
    df_valid = df[df['Subject_ID'].isin(valid_subjects)].copy()
    
    # 条件ごとのデータを配列として取得
    data_A = df_valid[df_valid['Condition'] == 'A']['Reaction_Time'].values
    data_B = df_valid[df_valid['Condition'] == 'B']['Reaction_Time'].values
    data_C = df_valid[df_valid['Condition'] == 'C']['Reaction_Time'].values

    # 3. 正規性の検定 (Shapiro-Wilk検定)
    print("\n--- 正規性の検定 (Shapiro-Wilk) ---")
    is_normal = True
    for cond, data in zip(['A', 'B', 'C'], [data_A, data_B, data_C]):
        stat, p = stats.shapiro(data)
        res_text = "正規性あり" if p >= 0.05 else "正規性なし(棄却)"
        print(f"条件 {cond}: p = {p:.4f} -> {res_text}")
        if p < 0.05:
            is_normal = False

    # 4. 統計的仮説検定の実行
    print("\n--- 統計分析の実行 ---")
    significant = False
    
    if is_normal:
        print(">> 全条件で正規性が確認されたため、「一元配置反復測定分散分析 (ANOVA)」を実施します。")
        try:
            aovrm = AnovaRM(df_valid, depvar='Reaction_Time', subject='Subject_ID', within=['Condition'])
            res = aovrm.fit()
            print(res)
            
            p_value = res.anova_table['Pr > F']['Condition']
            if p_value < 0.05:
                print(f"結果: 有意差あり (p = {p_value:.4f} < 0.05)")
                significant = True
            else:
                print(f"結果: 有意差なし (p = {p_value:.4f} >= 0.05)")
        except Exception as e:
            print(f"ANOVA実行エラー: {e}")
            
    else:
        print(">> 正規性が確認できない条件があるため、「Friedman検定」を実施します。")
        stat, p_value = stats.friedmanchisquare(data_A, data_B, data_C)
        print(f"Friedman Test: statistic={stat:.4f}, p-value={p_value:.4f}")
        
        if p_value < 0.05:
            print(f"結果: 有意差あり (p < 0.05)")
            significant = True
        else:
            print("結果: 有意差なし")

    # 事後検定の結果を格納する変数
    p_corrected = []
    reject = []
    pair_names = []

    # 5. 事後検定 (有意差があった場合のみ)
    if significant:
        print("\n--- 事後検定 (多重比較・Bonferroni修正) ---")
        
        # ペアの定義: ('A', 'B'), ('B', 'C'), ('A', 'C') の順で定義
        # A=delay, B=predicted, C=none
        pairs = [('A', 'B', data_A, data_B), 
                 ('B', 'C', data_B, data_C), 
                 ('A', 'C', data_A, data_C)]
        
        p_values_raw = []
        
        for name1, name2, d1, d2 in pairs:
            if is_normal:
                stat, p = stats.ttest_rel(d1, d2)
                test_name = "Paired t-test"
            else:
                stat, p = stats.wilcoxon(d1, d2)
                test_name = "Wilcoxon test"
            
            p_values_raw.append(p)
            pair_names.append((name1, name2))
        
        # Bonferroni補正
        reject, p_corrected, _, _ = multipletests(p_values_raw, alpha=0.05, method='bonferroni')
        
        for i, (name1, name2) in enumerate(pair_names):
            sig_mark = "*" if reject[i] else "n.s."
            print(f"{name1} vs {name2} : Corrected p = {p_corrected[i]:.4f} [{sig_mark}]")
    else:
        print("\n主効果に有意差が見られなかったため、事後検定は行いません。")

    # --- 可視化 (箱ひげ図) ---
    print("\n--- 箱ひげ図の作成 ---")
    
    # グラフ用データの準備
    df_plot = df_valid.copy()
    mapping = {'A': 'delay', 'B': 'predicted', 'C': 'none'}
    df_plot['Condition'] = df_plot['Condition'].map(mapping)
    order = ['delay', 'predicted', 'none']
    
    # デザイン設定
    sns.set(style="whitegrid")
    plt.figure(figsize=(7, 6))

    # 箱ひげ図
    ax = sns.boxplot(
        x='Condition', 
        y='Reaction_Time', 
        data=df_plot, 
        order=order, 
        color='white',
        boxprops={'edgecolor': 'black'},
        whiskerprops={'color': 'black'},
        capprops={'color': 'black'},
        medianprops={'color': 'black'}
    )

    # 有意差表示用の関数
    def get_sig_symbol(p):
        if p < 0.001: return '***'
        if p < 0.01: return '**'
        if p < 0.05: return '*'
        return 'n.s.'

    def add_sig_bracket(x1, x2, y, h, text):
        plt.plot([x1, x1, x2, x2], [y, y+h, y+h, y], lw=1.2, c='black')
        plt.text((x1+x2)*.5, y+h, text, ha='center', va='bottom', color='black', fontsize=12)

    # Y軸の範囲計算とブラケット描画
    y_max = df_plot['Reaction_Time'].max()
    y_range = y_max - df_plot['Reaction_Time'].min()
    h_step = y_range * 0.1  # ブラケットの高さの間隔
    current_y = y_max + h_step * 0.5
    
    # 有意差がある場合のみブラケットを描画
    if significant and len(p_corrected) > 0:
        # 条件名とインデックスの対応
        name_to_idx = {'A': 0, 'B': 1, 'C': 2}
        
        # 描画ループ (pair_namesの順序: A-B, B-C, A-C)
        for i, (n1, n2) in enumerate(pair_names):
            if reject[i]: # 有意差がある場合のみ描画
                idx1 = name_to_idx[n1]
                idx2 = name_to_idx[n2]
                
                # ブラケット追加
                add_sig_bracket(idx1, idx2, current_y, h_step * 0.3, get_sig_symbol(p_corrected[i]))
                current_y += h_step * 1.5 # 次のブラケットのために高さを上げる

    # レイアウト調整
    plt.ylim(0, current_y + h_step)
    plt.title('Reaction Time')
    plt.xlabel('Condition')
    plt.ylabel('Reaction Time (s)')
    
    plt.tight_layout()
    plt.savefig('ReactionTime_boxplot.pdf', format='pdf', bbox_inches='tight')
    plt.show()
    print("グラフを 'ReactionTime_boxplot.pdf' に保存しました。")

if __name__ == "__main__":
    analyze_reaction_time_summary()