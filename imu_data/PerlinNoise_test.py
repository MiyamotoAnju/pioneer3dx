# ファイル名: perlin_noise_generator.py

import numpy as np
import csv
import matplotlib.pyplot as plt

# --- PerlinNoise1D クラス (前回と同じ) ---
class PerlinNoise1D:
    """ 1次元のパーリンノイズジェネレータ """
    def __init__(self, seed=None):
        if seed is not None:
            np.random.seed(seed)
        self.p = np.arange(256, dtype=int)
        np.random.shuffle(self.p)
        self.p = np.stack([self.p, self.p]).flatten()
        self.gradients = (np.random.randint(0, 2, 256) * 2 - 1).astype(float)
        self.gradients = np.stack([self.gradients, self.gradients]).flatten()

    def _fade(self, t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    def _lerp(self, a, b, t):
        return a + t * (b - a)

    def _grad(self, hash_val, x_dist):
        g = self.gradients[hash_val]
        return g * x_dist

    def noise(self, x):
        X = int(x) & 255
        xf = x - int(x)
        t = self._fade(xf)
        hash0 = self.p[X]
        hash1 = self.p[X + 1]
        v0 = self._grad(hash0, xf)
        v1 = self._grad(hash1, xf - 1)
        return self._lerp(v0, v1, t)

    def fractal_noise(self, x_array, octaves, persistence, lacunarity, scale):
        total_noise = np.zeros_like(x_array, dtype=float)
        frequency = scale
        amplitude = 1.0
        max_amplitude = 0.0
        for _ in range(octaves):
            v_noise = np.vectorize(self.noise)
            total_noise += v_noise(x_array * frequency) * amplitude
            max_amplitude += amplitude
            amplitude *= persistence
            frequency *= lacunarity
        return total_noise / max_amplitude
# --- クラス定義ここまで ---


# --- メインの実行部分 (ノイズ生成と保存) ---
if __name__ == "__main__":
    
    # --- 1. パラメータ設定 ---
    pn = PerlinNoise1D(seed=101)
    sampling_frequency = 1700  # サンプリング周波数 (Hz)
    duration = 10.0              # 生成するノイズの長さ (秒)
    
    # --- 生成時のパラメータ ---
    persistence = 0.52
    lacunarity = 2.0
    # -----------------------
    
    octaves = 5
    scale = 9.01
    
    # --- 2. CSVファイル名 ---
    csv_filename = "perlin_noise_grass.csv"

    # --- 3. ノイズの生成 ---
    num_points = int(sampling_frequency * duration) + 1
    x_values = np.linspace(0.0, duration, num_points)
    
    noise_values = pn.fractal_noise(
        x_array=x_values,
        octaves=octaves,
        persistence=persistence,
        lacunarity=lacunarity,
        scale=scale
    )
    
    # --- 4. CSVファイルへの保存 ---
    try:
        with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # ヘッダーを書き込む (time_sec, noise_value)
            writer.writerow(["time_sec", "noise_value"])
            
            for x, noise in zip(x_values, noise_values):
                writer.writerow([x, noise])
                
        print(f"ノイズデータを {csv_filename} に保存しました。")
        print(f"  サンプリング周波数: {sampling_frequency} Hz")
        print(f"  デュレーション: {duration} 秒")
        print(f"  設定 persistence: {persistence}")
        print(f"  設定 lacunarity: {lacunarity}")

    except IOError as e:
        print(f"エラー: ファイルの書き込みに失敗しました。 {e}")
    
    # --- 5. グラフの表示 (ここから追加) ---
    try:
        plt.figure(figsize=(12, 6))
        plt.plot(x_values, noise_values, label=f'Octaves={octaves}, P={persistence}, L={lacunarity}')
        plt.title(f'Generated Perlin Noise (Seed={101}, Scale={scale})')
        plt.xlabel('Time (sec)')
        plt.ylabel('Noise Value')
        plt.grid(True)
        plt.legend()
        plt.show()
        
    except Exception as e:
        print(f"グラフの表示中にエラーが発生しました: {e}")
    # --- (ここまで追加) ---