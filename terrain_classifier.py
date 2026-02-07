import os
# OpenGLとの干渉を防ぐため、TensorFlowのGPU使用を完全に無効化する
os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'


import cv2
import numpy as np
import tensorflow as tf

class TerrainClassifier:
    def __init__(self, model_path=None):
        if model_path is None:
            base_dir = os.path.dirname(__file__)
            model_path = os.path.join(base_dir, 'results', 'model_3class_20epoch_new.h5')
        
        self.img_size = 100
        self.labels = ['Grass', 'Gravel', 'Carpet']
        
        # ロード前にCPU実行を再確認
        tf.config.set_visible_devices([], 'GPU')
        self.model = tf.keras.models.load_model(model_path)

    def predict(self, frame_bgr):
        # 推論ロジックはそのまま
        height, width = frame_bgr.shape[:2]
        cropped = frame_bgr[height // 2:, :]
        img = cv2.resize(cropped, (self.img_size, self.img_size))
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        input_batch = np.expand_dims(img_rgb, axis=0)
        prediction = self.model.predict(input_batch, verbose=0)[0]
        return prediction.tolist()