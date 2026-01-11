import numpy as np
import sounddevice as sd
import noise  # 'noise'ライブラリ (pip install noise)
import time
import sys

# --- オーディオ設定 (共通) ---
SAMPLING_FREQUENCY = 1700  # サンプリング周波数 (Hz)
AMPLITUDE = 1.0             # 音量 (0.0 から 1.0)
SEED = 0                    # ノイズのシード値 (0で固定)

# --- プリセットパラメータ定義 ---
# 3種類のノイズパラメータを辞書のリストとして定義
PRESETS = [
    {
        "name": "1: gravel)",
        "base_freq": 7.19,    # 基本周波数を低く (8Hz)
        "octaves": 5,        # オクターブを少なく (単純なうねり)
        "persistence": 0.54,
        "lacunarity": 2.0
    },
    {
        "name": "2: grass",
        "base_freq": 9.01,   # 中程度の周波数 (40Hz)
        "octaves": 5,        # 標準的なオクターブ
        "persistence": 0.52,
        "lacunarity": 2.0
    },
    {
        "name": "3: carpet",
        "base_freq": 13.58,  # 基本周波数を高く (150Hz)
        "octaves": 4,        # オクターブを多く (複雑な音)
        "persistence": 0.6,  # 高周波成分を少し弱める
        "lacunarity": 2
    }
]

# --- グローバル変数 ---

# ストリームの状態（現在のサンプル位置）
stream_state = {'index': 0}

# ユーザーが選択したパラメータを保持する辞書
# (main関数で設定され、audio_callback関数で読み取られる)
selected_params = {}

# noise.pnoise1はスカラー値しか受け取れないため、NumPyのvectorizeでベクトル化
pnoise1_vec = np.vectorize(noise.pnoise1)


def audio_callback(outdata, frames, time, status):
    """
    サウンドデバイスから呼び出されるコールバック関数。
    'selected_params' に基づいてオーディオデータを生成する。
    """
    if status:
        print(status, file=sys.stderr)

    try:
        start_index = stream_state['index']
        indices = np.arange(start_index, start_index + frames)
        t = indices / SAMPLING_FREQUENCY
        
        # グローバル変数から選択されたパラメータを取得
        base_freq = selected_params["base_freq"]
        octaves = selected_params["octaves"]
        persistence = selected_params["persistence"]
        lacunarity = selected_params["lacunarity"]
        
        noise_input = t * base_freq
        
        # パラメータを使ってノイズを生成
        buffer = pnoise1_vec(noise_input,
                             octaves=octaves,
                             persistence=persistence,
                             lacunarity=lacunarity,
                             base=SEED)
        
        buffer = buffer * AMPLITUDE
        outdata[:] = buffer.reshape(-1, 1)
        
        stream_state['index'] += frames
        
    except Exception as e:
        print(f"コールバックエラー: {e}", file=sys.stderr)
        outdata.fill(0) # エラー時は無音を出力

# --- メイン処理 ---
def main():
    global selected_params  # グローバル変数を更新するために宣言

    print("再生したいパーリンノイズのプリセットを選んでください：\n")
    
    # プリセット一覧を表示
    for preset in PRESETS:
        print(f"  {preset['name']}")
        print(f"    (基本周波数: {preset['base_freq']} Hz, オクターブ: {preset['octaves']})\n")

    # ユーザーに入力を促す
    choice = 0
    while True:
        try:
            raw_choice = input(f"番号 (1-{len(PRESETS)}) を入力してください: ")
            choice = int(raw_choice)
            if 1 <= choice <= len(PRESETS):
                break
            else:
                print(f"エラー: 1から{len(PRESETS)}の間の番号を入力してください。")
        except ValueError:
            print("エラー: 有効な番号を入力してください。")

    # ユーザーの選択に基づいてパラメータを設定
    selected_params = PRESETS[choice - 1]

    print("\n--------------------------------------------------")
    print(f"「{selected_params['name']}」を再生します...")
    print(f"サンプリング周波数: {SAMPLING_FREQUENCY} Hz")
    print("Ctrl+C で停止します。")
    print("--------------------------------------------------")

    try:
        # 出力ストリームを開く
        with sd.OutputStream(
            samplerate=SAMPLING_FREQUENCY,
            channels=1,
            callback=audio_callback,
            dtype='float32'
        ):
            while True:
                time.sleep(1)
                
    except KeyboardInterrupt:
        print("\nストリームを停止しました。")
    except Exception as e:
        print(f"エラーが発生しました: {e}")

if __name__ == "__main__":
    main()