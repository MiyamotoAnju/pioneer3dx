import pandas as pd
import pingouin as pg
import matplotlib.pyplot as plt
import seaborn as sns

# 1. データの読み込み
try:
    df = pd.read_csv('summary_rtlx.csv')
except FileNotFoundError:
    print("エラー: summary_rtlx.csv が見つかりません。")
    exit()

# NASA-TLXの6次元リスト
dimensions = ['Mental', 'Physical', 'Temporal', 'Performance', 'Effort', 'Frustration']

# 2. 6項目の平均値を計算して「Overall Workload」列を作成
df['Overall Workload'] = df[dimensions].mean(axis=1)

# 条件名の置換と順序の定義
mapping = {'A': 'delay', 'B': 'predicted', 'C': 'none'}
df['Condition'] = df['Condition'].map(mapping)
order = ['delay', 'predicted', 'none']
# 条件名をインデックスに変換するための辞書（描画用）
idx_map = {name: i for i, name in enumerate(order)}

# --- 有意差表示用の関数 (ANOVA_error.py / ANOVA_RTLX.py を参考) ---
def get_sig_symbol(p):
    if p < 0.001: return '***'
    if p < 0.01: return '**'
    if p < 0.05: return '*'
    return 'n.s.'

def add_sig_bracket(x1, x2, y, h, text):
    plt.plot([x1, x1, x2, x2], [y, y+h, y+h, y], lw=1.2, c='black')
    plt.text((x1+x2)*.5, y+h, text, ha='center', va='bottom', color='black', fontsize=12)
# ----------------------------------------------

target = 'Overall Workload'
print("="*60)
print(f" NASA-TLX {target} 分析 (Repeated Measures ANOVA)")
print("="*60)

# 3. 反復測定分散分析の実行
# pingouinを使用して一元配置反復測定分散分析を実施
aov = pg.rm_anova(data=df, dv=target, within='Condition', subject='Subject_ID', detailed=True)
p_val = aov.loc[0, 'p-unc']
if 'p-GG-corr' in aov.columns:
    p_val = aov.loc[0, 'p-GG-corr']

print(aov[['Source', 'SS', 'DF', 'MS', 'F', 'p-unc', 'ng2']])

# 4. 可視化の準備
sns.set(style="whitegrid")
plt.figure(figsize=(7, 6))

# モノクロ箱ひげ図 (ANOVA_error.pyのデザインを継承)
ax = sns.boxplot(
    x='Condition', y=target, data=df, order=order, color='white',
    boxprops={'edgecolor': 'black'},
    whiskerprops={'color': 'black'},
    capprops={'color': 'black'},
    medianprops={'color': 'black'}
)

y_min, y_max = df[target].min(), df[target].max()
y_range = y_max - y_min
y_offset = y_range * 0.05 if y_range > 0 else 1.0

# 5. 有意差がある場合は事後検定とブラケット追加
if p_val < 0.05:
    print(f"  >> 有意差あり (p = {p_val:.4f})。事後検定を行います。")
    # Bonferroni補正付き事後検定
    posthoc = pg.pairwise_tests(data=df, dv=target, within='Condition', subject='Subject_ID', padjust='bonferroni')
    print(posthoc[['A', 'B', 'p-unc', 'p-corr', 'hedges']])

    # 有意なペアにブラケットを描画
    bracket_level = 0
    for i, row in posthoc.iterrows():
        if row['p-corr'] < 0.05:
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
plt.title(f'NASA-TLX: {target}')
plt.xlabel('Condition')
plt.ylabel('Average Score (0-100)')

# 図が切れるのを防ぐ調整
plt.tight_layout()

# PDFとして保存
output_filename = 'boxplot_overall_workload.pdf'
plt.savefig(output_filename, format='pdf', bbox_inches='tight')
plt.close() 

print(f"\n分析完了。グラフを {output_filename} として保存しました。")