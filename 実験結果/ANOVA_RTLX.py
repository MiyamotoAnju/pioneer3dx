import pandas as pd
import pingouin as pg
import matplotlib.pyplot as plt
import seaborn as sns

# 1. 統合したデータの読み込み
try:
    df = pd.read_csv('summary_rtlx.csv')
except FileNotFoundError:
    print("エラー: summary_rtlx.csv が見つかりません。先にファイルの統合を行ってください。")
    exit()

# 条件名の置換と順序の定義
mapping = {'A': 'delay', 'B': 'predicted', 'C': 'none'}
df['Condition'] = df['Condition'].map(mapping)
order = ['delay', 'predicted', 'none']
# 条件名をインデックスに変換するための辞書（描画用）
idx_map = {name: i for i, name in enumerate(order)}

# 分析対象のNASA-TLX 6次元
dimensions = [
    'Mental', 'Physical', 'Temporal', 'Performance', 'Effort', 'Frustration'
]

# --- 有意差表示用の関数 (ANOVA_error.py を参考) ---
def get_sig_symbol(p):
    if p < 0.001: return '***'
    if p < 0.01: return '**'
    if p < 0.05: return '*'
    return 'n.s.'

def add_sig_bracket(x1, x2, y, h, text):
    plt.plot([x1, x1, x2, x2], [y, y+h, y+h, y], lw=1.2, c='black')
    plt.text((x1+x2)*.5, y+h, text, ha='center', va='bottom', color='black', fontsize=12)
# ----------------------------------------------

print("="*60)
print(" NASA-TLX 一元配置反復測定分散分析 (Repeated Measures ANOVA)")
print("="*60)

for dim in dimensions:
    print(f"\n【分析項目: {dim}】")
    
    # 2. 反復測定分散分析の実行
    aov = pg.rm_anova(data=df, dv=dim, within='Condition', subject='Subject_ID', detailed=True)
    
    p_val = aov.loc[0, 'p-unc']
    if 'p-GG-corr' in aov.columns:
        p_val = aov.loc[0, 'p-GG-corr']

    print(aov[['Source', 'SS', 'DF', 'MS', 'F', 'p-unc', 'ng2']])
    
    # 可視化の準備
    sns.set(style="whitegrid")
    plt.figure(figsize=(7, 6))
    ax = sns.boxplot(
        x='Condition', y=dim, data=df, order=order, color='white',
        boxprops={'edgecolor': 'black'},
        whiskerprops={'color': 'black'},
        capprops={'color': 'black'},
        medianprops={'color': 'black'}
    )
    y_min, y_max = df[dim].min(), df[dim].max()
    y_range = y_max - y_min
    y_offset = y_range * 0.05 if y_range > 0 else 1.0 # ブラケットの高さ調整用

    # 3. 有意差がある場合は事後検定とブラケット追加
    if p_val < 0.05:
        print(f"  >> 有意差あり (p = {p_val:.4f})。条件間の差を特定するため事後検定を行います。")
        
        posthoc = pg.pairwise_tests(data=df, dv=dim, within='Condition', subject='Subject_ID', padjust='bonferroni')
        print(posthoc[['A', 'B', 'p-unc', 'p-corr', 'hedges']])

        # 有意なペアにブラケットを描画
        bracket_level = 0
        for i, row in posthoc.iterrows():
            if row['p-corr'] < 0.05:
                # A, Bの条件名からx軸のインデックスを取得
                x1, x2 = idx_map[row['A']], idx_map[row['B']]
                # 重ならないように高さをずらす
                y_pos = y_max + y_offset + (bracket_level * y_offset * 3)
                add_sig_bracket(x1, x2, y_pos, y_offset, get_sig_symbol(row['p-corr']))
                bracket_level += 1
                
        # ブラケットが表示されるようにy軸の範囲を拡張
        plt.ylim(plt.ylim()[0], y_max + (bracket_level * y_offset * 4) + y_offset)
    else:
        print(f"  >> 有意差なし (p = {p_val:.4f})")

    # グラフの仕上げ
    plt.title(f'NASA-RTLX: {dim}')
    plt.xlabel('Condition')
    plt.ylabel('Score')
    
    # 余白の自動調整（図が切れるのを防ぐ）
    plt.tight_layout()
    
    # PDFとして保存 (bbox_inches='tight' でさらに余白を最適化)
    output_filename = f'boxplot_{dim}.pdf'
    plt.savefig(output_filename, format='pdf', bbox_inches='tight')
    plt.close() 
    
    print(f"  >> グラフを {output_filename} として保存しました。")
    print("-" * 60)

print("\n分析および可視化完了。")