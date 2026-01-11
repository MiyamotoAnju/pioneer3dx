import numpy as np
import csv
import matplotlib.pyplot as plt

class PerlinNoise1D:
    """
    1次元のパーリンノイズジェネレータ。
    """
    
    def __init__(self, seed=None):
        """
        初期化。シード値を指定して乱数を固定できます。
        """
        if seed is not None:
            np.random.seed(seed)
        
        # 0-255のランダムな順列テーブルを作成
        self.p = np.arange(256, dtype=int)
        np.random.shuffle(self.p)
        
        # テーブルを2倍に拡張して、インデックスが255を超えても参照できるようにする
        self.p = np.stack([self.p, self.p]).flatten()
        
        # 1次元の勾配テーブル (-1 または 1)
        # 簡略化のため、-1と1のランダムな値を使用します
        self.gradients = (np.random.randint(0, 2, 256) * 2 - 1).astype(float)
        self.gradients = np.stack([self.gradients, self.gradients]).flatten()

    def _fade(self, t):
        """
        フェード関数 (6t^5 - 15t^4 + 10t^3)
        これにより、格子点での勾配が0になり、滑らかな補間が可能になります。
        """
        return t * t * t * (t * (t * 6 - 15) + 10)

    def _lerp(self, a, b, t):
        """
        線形補間: a と b の間を t (0.0 - 1.0) で補間します。
        """
        return a + t * (b - a)

    def _grad(self, hash_val, x_dist):
        """
        1次元の勾配ベクトルと距離ベクトルの内積を計算します。
        """
        g = self.gradients[hash_val]
        return g * x_dist

    def noise(self, x):
        """
        指定された1次元座標 x のパーリンノイズ値を計算します。
        """
        # x の整数部（格子点のインデックス）
        X = int(x) & 255
        
        # x の小数部（格子点からの相対位置）
        xf = x - int(x)
        
        # フェード関数に入力するための値
        t = self._fade(xf)
        
        # 2つの格子点のハッシュ値（順列テーブルから取得）
        hash0 = self.p[X]
        hash1 = self.p[X + 1]
        
        # 勾配と距離ベクトルの内積を計算
        # v0: 左側の格子点
        # v1: 右側の格子点
        v0 = self._grad(hash0, xf)      # 距離ベクトルは xf
        v1 = self._grad(hash1, xf - 1)  # 距離ベクトルは xf - 1
        
        # 線形補間して最終的なノイズ値を返す
        # 補間の重みとしてフェード関数を通した t を使用する
        return self._lerp(v0, v1, t)

    def fractal_noise(self, x_array, octaves, persistence, lacunarity, scale):
        """
        複数のオクターブを重ね合わせたフラクタルノイズを生成します。
        
        引数:
        x_array (np.array): ノイズを生成する座標の配列
        octaves (int): 重ね合わせるノイズの層の数（オクターブ）
        persistence (float): 持続性。オクターブが上がるごとの振幅の減衰率 (例: 0.5)
        lacunarity (float): 隙間。オクターブが上がるごとの周波数の増加率 (例: 2.0)
        scale (float): 全体のスケール（周波数の基本値）
        """
        total_noise = np.zeros_like(x_array, dtype=float)
        frequency = scale
        amplitude = 1.0
        max_amplitude = 0.0  # 正規化のための最大振幅
        
        for _ in range(octaves):
            # noise関数を配列の各要素に適用
            # np.vectorizeを使うか、ループ処理する
            # ここでは簡潔さのためにnp.vectorizeを使用
            v_noise = np.vectorize(self.noise)
            total_noise += v_noise(x_array * frequency) * amplitude
            
            max_amplitude += amplitude
            amplitude *= persistence
            frequency *= lacunarity
            
        # 結果を [-1.0, 1.0] の範囲に正規化する
        # 1Dパーリンノイズの理論上の最大値は0.5ですが、
        # オクターブを重ねるため、加算された振幅の合計で割るのが一般的です。
        return total_noise / max_amplitude


# --- メインの実行部分 (使用例) ---
if __name__ == "__main__":
    
# --- パラメータ設定 ---
    
    # 1. ノイズ生成器のインスタンス化 (シード値で結果を固定)
    pn = PerlinNoise1D(seed=101)
    
    # 2. サンプリングに関するパラメータ
    sampling_frequency = 100.0  # サンプリング周波数 (Hz)
    duration = 5.0              # 生成するノイズの長さ (秒)

    # 3. ノイズの形状に関するパラメータ
    octaves = 4             # オクターブ数 (多いほど複雑に)
    persistence = 0.5       # 持続性 (小さいほど高周波成分が弱まる)
    lacunarity = 2.0        # 隙間 (周波数の増加率)
    
    # スケール (時間1単位あたりにノイズ空間をどれだけ進むか)
    # 値が小さいと低周波 (ゆっくり)、大きいと高周波 (速い)
    scale = 1.5
    
    # 4. CSVファイル名
    csv_filename = "perlin_noise_output_test.csv"

    # -----------------------

    # サンプリング周波数とデュレーションからx軸（時間軸）を計算
    
    # 総サンプル数 N = fs * T + 1 (0秒時点を含むため+1)
    num_points = int(sampling_frequency * duration) + 1
    
    # 0秒からduration秒までの時間配列を生成
    x_values = np.linspace(0.0, duration, num_points)
    
    # フラクタルノイズの生成
    noise_values = pn.fractal_noise(
        x_array=x_values,
        octaves=octaves,
        persistence=persistence,
        lacunarity=lacunarity,
        scale=scale
    )
    
    # --- CSVファイルへの保存 ---
    try:
        with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # ヘッダー（列名）を書き込む
            writer.writerow(["time_sec", "noise_value"])
            
            # データを1行ずつ書き込む
            for x, noise in zip(x_values, noise_values):
                writer.writerow([x, noise])
                
        print(f"ノイズデータを {csv_filename} に保存しました。")
        print(f"  サンプリング周波数: {sampling_frequency} Hz")
        print(f"  デュレーション: {duration} 秒")
        print(f"  総サンプル数: {num_points}")

    except IOError as e:
        print(f"エラー: ファイルの書き込みに失敗しました。 {e}")

    
    # --- 結果のプロット ---
    plt.figure(figsize=(12, 6))
    plt.plot(x_values, noise_values)
    plt.title(f"1D Perlin Noise (Fs={sampling_frequency} Hz, Duration={duration} s, Scale={scale})")
    plt.xlabel("Time (seconds)")
    plt.ylabel("Noise Value")
    plt.grid(True)
    plt.show()

    # --- パラメータを変更して比較 ---
    
    # スケールを変更 (より高周波に)
    scale_high_freq = 0.1
    noise_high_freq = pn.fractal_noise(
        x_array=x_values,
        octaves=octaves,
        persistence=persistence,
        lacunarity=lacunarity,
        scale=scale_high_freq
    )
    
    # オクターブを変更 (より複雑に)
    octaves_complex = 8
    noise_complex = pn.fractal_noise(
        x_array=x_values,
        octaves=octaves_complex,
        persistence=persistence,
        lacunarity=lacunarity,
        scale=scale
    )

    # 比較プロット
    plt.figure(figsize=(12, 8))
    
    plt.subplot(3, 1, 1)
    plt.plot(x_values, noise_values, 'b-')
    plt.title(f"Original (Scale={scale}, Octaves={octaves})")
    plt.grid(True)
    
    plt.subplot(3, 1, 2)
    plt.plot(x_values, noise_high_freq, 'r-')
    plt.title(f"High Frequency (Scale={scale_high_freq}, Octaves={octaves})")
    plt.grid(True)
    
    plt.subplot(3, 1, 3)
    plt.plot(x_values, noise_complex, 'g-')
    plt.title(f"More Octaves (Scale={scale}, Octaves={octaves_complex})")
    plt.grid(True)
    
    plt.tight_layout()
    plt.show()