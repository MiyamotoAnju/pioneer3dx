import pandas as pd
from scipy.stats import friedmanchisquare, wilcoxon
import itertools
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# 1. データの読み込み
df = pd.read_csv('summary_googleform.csv')

# 条件名の置換 (A -> delay, B -> predicted, C -> none)
mapping = {'A': 'delay', 'B': 'predicted', 'C': 'none'}
df['Condition'] = df['Condition'].map(mapping)

# 表示順序の定義
order = ['delay', 'predicted', 'none']

# タイトル設定用辞書 (グラフごとに個別設定)
titles_map = {
    'あなたの操作に対して、ロボットが反応するまでにどのくらいの遅延を感じましたか': 'Reaction delay to perceived manipulation',
    'この条件でロボットを操作するのは、どのくらい容易でしたか': 'Ease of Operation',
    'ロボットが現在どのような路面を走行しているか、どのくらい直感的に分かりましたか': 'Road surface comprehension',
    'ロボットの操作体験は、どのくらい現実(リアル)に感じられましたか': 'Reality',
    'あなたは、どのくらい操作に没入していましたか': 'Immersion',
    'あなたは、どのくらいロボットと一体になっている感覚がありましたか': 'Sense of Unity',
    'リアリティスコア': 'Reality Score'
}

# ユーティリティ関数
def get_sig_symbol(p):
    """p値に応じた星印を返す関数 (ANOVA_error.pyに準拠)"""
    if p < 0.001: return '***'
    if p < 0.01: return '**'
    if p < 0.05: return '*'
    return 'n.s.'

def add_sig_bracket(x1, x2, y, h, text):
    """ANOVA_error.pyに忠実なブラケット追加関数"""
    plt.plot([x1, x1, x2, x2], [y, y+h, y+h, y], lw=1.2, c='black')
    plt.text((x1+x2)*.5, y+h, text, ha='center', va='bottom', color='black', fontsize=12)

# 分析対象の列
target_columns = df.columns[2:]

print("=== 分析と可視化を開始します ===\n")

# ANOVA_error.pyのデザイン設定 (重要)
sns.set(style="whitegrid")

for col in target_columns:
    # 統計分析用のピボット（被験者IDをインデックスにして条件ごとに整理）
    data_pivoted = df.pivot(index='Subject_ID', columns='Condition', values=col).dropna()
    
    # 1. Friedman検定の実施
    stat, p_friedman = friedmanchisquare(data_pivoted['delay'], data_pivoted['predicted'], data_pivoted['none'])
    
    print(f"項目: {col}")
    
    significant_pairs = []
    if p_friedman < 0.05:
        # 事後検定（Bonferroni補正付きWilcoxon符号付順位検定）
        pairs_list = list(itertools.combinations(order, 2))
        for p1, p2 in pairs_list:
            _, p_raw = wilcoxon(data_pivoted[p1], data_pivoted[p2])
            p_adj = min(p_raw * len(pairs_list), 1.0)
            symbol = get_sig_symbol(p_adj)
            if symbol != 'n.s.':
                # 表示用の情報を保存: (index1, index2, symbol)
                significant_pairs.append((order.index(p1), order.index(p2), symbol))

    # 2. 可視化 (ANOVA_error.pyのデザインを完全再現)
    plt.figure(figsize=(7, 6))

    # モノクロ箱ひげ図の設定
    ax = sns.boxplot(
        x='Condition', 
        y=col, 
        data=df, 
        order=order, 
        color='white',
        boxprops={'edgecolor': 'black'},
        whiskerprops={'color': 'black'},
        capprops={'color': 'black'},
        medianprops={'color': 'black'}
    )

    # タイトルと軸ラベルの設定
    display_title = titles_map.get(col, col)
    plt.title(display_title)
    plt.xlabel('Condition')
    plt.ylabel('Score')

    # Y軸の範囲取得
    y_max = df[col].max()
    y_min = df[col].min()
    y_range = y_max - y_min
    if y_range == 0: y_range = 1

    # 有意差ブラケットの追加
    if significant_pairs:
        # 重なりを避けるためにブラケットの高さを調整
        for i, (x1, x2, symbol) in enumerate(significant_pairs):
            bracket_y = y_max + 0.5 + i * (y_range * 0.2)
            h_bracket = y_range * 0.05
            add_sig_bracket(x1, x2, bracket_y, h_bracket, symbol)
        
        # y軸上限をブラケットに合わせて更新
        plt.ylim(0.5, y_max + 1 + len(significant_pairs) * (y_range * 0.25))
    else:
        plt.ylim(0.5, 8) # 7段階評価のため標準的な範囲を設定

    # PDF保存（端が切れないように調整）
    safe_name = "".join([c for c in display_title if c.isalnum() or c==' ']).replace(' ', '_')
    filename = f"Friedman_Boxplot_{safe_name}.pdf"
    plt.savefig(filename, bbox_inches='tight')
    plt.close()
    
    print(f" -> プロットを生成しました: {filename}")
    print("-" * 50)

print("\nすべての分析と可視化プロットの保存が完了しました。")