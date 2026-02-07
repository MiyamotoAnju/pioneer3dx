import pandas as pd
import scipy.stats as stats
from statsmodels.stats.anova import AnovaRM
from statsmodels.stats.multitest import multipletests
import matplotlib.pyplot as plt
import seaborn as sns

# 1. データの読み込みと条件名の置換
df = pd.read_csv('summary_error.csv')
mapping = {'A': 'delay', 'B': 'predicted', 'C': 'none'}
df['Condition'] = df['Condition'].map(mapping)

# 表示順序の定義
order = ['delay', 'predicted', 'none']

# 2. 事後検定（Bonferroni補正付き対応のあるt検定）の実施
pairs = [('delay', 'predicted'), ('predicted', 'none'), ('delay', 'none')]
p_values = []
for c1, c2 in pairs:
    group1 = df[df['Condition'] == c1]['sum error']
    group2 = df[df['Condition'] == c2]['sum error']
    _, p_val = stats.ttest_rel(group1, group2)
    p_values.append(p_val)

reject, p_corrected, _, _ = multipletests(p_values, alpha=0.05, method='bonferroni')

def get_sig_symbol(p):
    if p < 0.001: return '***'
    if p < 0.01: return '**'
    if p < 0.05: return '*'
    return 'n.s.'

# 3. 可視化
sns.set(style="whitegrid")
plt.figure(figsize=(7, 6))

# モノクロ箱ひげ図
ax = sns.boxplot(
    x='Condition', 
    y='sum error', 
    data=df, 
    order=order, 
    color='white',
    boxprops={'edgecolor': 'black'},
    whiskerprops={'color': 'black'},
    capprops={'color': 'black'},
    medianprops={'color': 'black'}
)

# 有意差ブラケットの追加関数
def add_sig_bracket(x1, x2, y, h, text):
    plt.plot([x1, x1, x2, x2], [y, y+h, y+h, y], lw=1.2, c='black')
    plt.text((x1+x2)*.5, y+h, text, ha='center', va='bottom', color='black', fontsize=12)

y_max = df['sum error'].max()

# 有意なペアにのみブラケットを表示
if reject[0]: # delay vs predicted
    add_sig_bracket(0, 1, y_max + 1, 0.5, get_sig_symbol(p_corrected[0]))

if reject[1]: # predicted vs none
    add_sig_bracket(1, 2, y_max + 2.5, 0.5, get_sig_symbol(p_corrected[1]))

plt.ylim(0, y_max + 6)
plt.title('Total Errors')
plt.xlabel('Condition')
plt.ylabel('Sum Error Count')

plt.savefig('error_boxplot_2y.png')
plt.show()