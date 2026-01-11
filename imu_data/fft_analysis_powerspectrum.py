import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def analyze_power_spectrum(csv_path, column_name, fs):
    """
    CSVファイルの指定列を読み込み、パワースペクトルを計算・表示する。
    
    Args:
        csv_path (str): CSVファイルのパス
        column_name (str): データが格納されている列名
        fs (float): サンプリング周波数 (Hz)
    """
    
    # --- 機能1: データの読み込みとパワースペクトルの計算 ---
    
    # CSVファイルからデータを読み込む
    try:
        data = pd.read_csv(csv_path)
        signal = data[column_name].values
    except FileNotFoundError:
        print(f"エラー: ファイル '{csv_path}' が見つかりません。")
        return
    except KeyError:
        print(f"エラー: 列 '{column_name}' が見つかりません。")
        return

    N = len(signal)
    if N == 0:
        print("エラー: データが空です。")
        return

    # FFTを実行
    yf = np.fft.fft(signal)
    
    # 周波数軸を作成
    # 1/fs はサンプリング周期 (T)
    xf = np.fft.fftfreq(N, 1 / fs)

    # パワースペクトルを計算 (振幅の2乗)
    # 規格化のためにNで割る
    power = (np.abs(yf) / N)**2

    # FFTの結果は対称なので、正の周波数成分のみを取得
    positive_mask = xf >= 0
    freqs = xf[positive_mask]
    power = power[positive_mask]

    # 負の周波数成分のエネルギーを正の周波数側に加算 (DC成分とNyquist周波数を
    # 除く)
    # これにより、片側パワースペクトルとなる
    power[1:-1] *= 2

    # --- 機能2: パワースペクトルのグラフを表示 ---
    
    print("機能2: パワースペクトルのグラフ（線形軸）を表示します。")
    plt.figure(figsize=(10, 6))
    plt.plot(freqs, power)
    plt.title('Power Spectrum (Linear Scale)')
    plt.xlabel('Frequency (Hz)')
    plt.ylabel('Power')
    plt.grid(True)
    plt.show()

    # --- 機能3 & 4: 両対数グラフの表示と傾きの計算 ---
    
    # 0 Hz (DC成分) は log(0) となり計算できないため除外する
    valid_indices = freqs > 0
    freqs_gt_0 = freqs[valid_indices]
    power_gt_0 = power[valid_indices]
    
    if len(freqs_gt_0) == 0:
        print("DC成分以外のデータがないため、両対数グラフの解析をスキップします。")
        return

    print("機能3: パワースペクトルの両対数グラフを表示します。")
    print("機能4: グラフの傾きをコンソールに出力します。")

    # 機能4: 傾きの計算
    # log10に変換したデータに対して線形フィッティング(1次)を行う
    log_freq = np.log10(freqs_gt_0)
    log_power = np.log10(power_gt_0)
    
    # np.polyfit(x, y, 1) は [傾き, 切片] を返す
    slope, intercept = np.polyfit(log_freq, log_power, 1)

    # コンソールに傾きと式を表示 (機能4)
    print("\n--- 両対数グラフの解析結果 ---")
    print(f"計算された傾き (Slope): {slope:.4f}")
    print(f"近似式: log10(Power) = {slope:.4f} * log10(Frequency) + {intercept:.4f}")
    print("----------------------------------\n")

    # 機能3: 両対数グラフの表示
    plt.figure(figsize=(10, 6))
    plt.loglog(freqs_gt_0, power_gt_0, label='Original Power')
    
    # フィットした直線を計算してプロット
    fit_line = 10**(slope * log_freq + intercept)
    plt.loglog(freqs_gt_0, fit_line, 'r--', label=f'Fit (Slope={slope:.2f})')
    
    plt.title('Power Spectrum (Log-Log Scale)')
    plt.xlabel('Frequency (Hz)')
    plt.ylabel('Power')
    plt.grid(True, which="both", ls="-")
    plt.legend()

    # --- グラフの保存機能 (コメントアウト) ---
    # 以下のコメントを解除すると、グラフが画像として保存されます。
    
    # file_name_to_save = 'log_log_power_spectrum.png'
    # plt.savefig(file_name_to_save)
    # print(f"両対数グラフを '{file_name_to_save}' として保存しました。")
    
    plt.show()


# --- 実行サンプル ---

def create_dummy_csv():
    """テスト用のダミーCSVファイルを作成する"""
    fs = 1000  # サンプリング周波数 1000 Hz
    t = np.linspace(0, 2, 2 * fs, endpoint=False) # 2秒間のデータ
    
    # 10Hzのサイン波 + 80Hzのサイン波 + ノイズ
    signal = (1.0 * np.sin(2 * np.pi * 10 * t) +
              0.3 * np.sin(2 * np.pi * 80 * t) +
              0.2 * np.random.randn(len(t))) # ホワイトノイズ
    
    # 1/fノイズ（ピンクノイズ）の傾きをシミュレート
    # (実際にはフィルタリングが必要だが、ここでは単純に周波数に反比例する成分を追加)
    # fft = np.fft.fft(np.random.randn(len(t)))
    # freqs = np.fft.fftfreq(len(t), 1/fs)
    # fft[1:] /= np.sqrt(np.abs(freqs[1:])) # 傾き -0.5 (Power) -> -1 (Power Spectrum)
    # pink_noise = np.fft.ifft(fft).real
    # signal += 0.5 * pink_noise / np.std(pink_noise)

    df = pd.DataFrame({'time': t, 'acceleration': signal})
    df.to_csv('dummy_data.csv', index=False)
    print("テスト用ファイル 'dummy_data.csv' を作成しました。")
    return fs

if __name__ == '__main__':
    # 1. テスト用のCSVファイルを作成
    #sampling_rate = create_dummy_csv()
    sampling_rate = 500
    
    # 2. 作成したCSVファイルを使ってメインの関数を実行
   
    analyze_power_spectrum(
        csv_path='perlin_noise_output_test_fs100_p01.csv', 
        column_name='noise_value', 
        fs=sampling_rate
    )