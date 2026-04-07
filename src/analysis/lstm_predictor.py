"""
基于知识图谱多变量时序特征的 LSTM 综合预测模块
功能：同时输入【舆情热度 + 情感分数】→ 同时预测【未来热度 + 未来情感】
"""
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error
import json
import os
import sys
from typing import List, Tuple, Dict

# 项目路径修复
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.kg.db_handler import PublicOpinionDB

class LSTMMultivariatePredictor:
    """
    知识图谱多变量时序预测器
    支持同时预测：舆情热度趋势 + 情感趋势
    """
    def __init__(self, time_step: int = 7, epochs: int = 30, batch_size: int = 4):
        #Gpu检测与确认
        import tensorflow as tf
        print("=" * 60)
        print("🔍 检测 TensorFlow 可用设备...")
        gpus = tf.config.list_physical_devices('GPU')
        if gpus:
            print(f"✅ 发现 {len(gpus)} 个 GPU，将优先使用 GPU 训练")
            for gpu in gpus:
                print(f"   - {gpu.name}")
            # 可选：强制 TensorFlow 只使用 GPU（避免 CPU  fallback）
            try:
                tf.config.experimental.set_memory_growth(gpus[0], True)
            except:
                pass
        else:
            print("⚠️  未发现 GPU，将使用 CPU 训练（速度较慢）")
        print("=" * 60)
    
        self.time_step = time_step
        self.epochs = epochs
        self.batch_size = batch_size
        self.model = None
        # 两个独立的标准化器：分别处理热度和情感
        self.scaler_hot = MinMaxScaler(feature_range=(0, 1))
        self.scaler_sent = MinMaxScaler(feature_range=(0, 1))
        self.db = PublicOpinionDB()

    def _load_data(self, node_name: str = None) -> np.ndarray:
        """加载多变量时序数据"""
        print("🔗 从知识图谱关联数据库加载多变量数据...")
        data = self.db.get_relevant_timeseries(node_name)
        if len(data) < self.time_step + 1:
            raise ValueError(f"❌ 数据长度不足，请至少提供 {self.time_step + 1} 个数据点")
        return data

    def _create_sequences(self, data: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        构造多变量 LSTM 训练样本
        输入：(n_samples, time_step, 2)  [热度, 情感]
        输出：(n_samples, 2)  [未来热度, 未来情感]
        """
        X, y = [], []
        for i in range(self.time_step, len(data)):
            X.append(data[i - self.time_step:i, :])  # 取前time_step个时间步的所有特征
            y.append(data[i, :])                      # 预测当前时间步的所有特征
        return np.array(X), np.array(y)

    def build_model(self, input_shape: Tuple[int, int]) -> None:
        """
        构建多变量 LSTM 模型
        输入形状：(time_step, 2)
        输出形状：(2,)  [热度预测值, 情感预测值]
        """
        model = Sequential([
            Input(shape=input_shape),
            LSTM(units=128, return_sequences=True),
            Dropout(0.3),
            LSTM(units=64, return_sequences=False),
            Dropout(0.3),
            Dense(units=32, activation='relu'),
            Dense(units=2)  # 输出2个值：热度 + 情感
        ])
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        self.model = model
        print("✅ 多变量 LSTM 综合预测模型构建完成")

    def train(self, node_name: str = None) -> None:
        """模型训练"""
        data = self._load_data(node_name)
        
        # 分别标准化两个特征
        data_scaled = np.zeros_like(data)
        data_scaled[:, 0] = self.scaler_hot.fit_transform(data[:, 0].reshape(-1, 1)).flatten()
        data_scaled[:, 1] = self.scaler_sent.fit_transform(data[:, 1].reshape(-1, 1)).flatten()
        
        # 构造样本
        X_train, y_train = self._create_sequences(data_scaled)
        
        if self.model is None:
            self.build_model((X_train.shape[1], X_train.shape[2]))
            
        print(f"🚀 开始训练多变量 LSTM 模型，数据量：{len(X_train)} 样本")
        self.model.fit(
            X_train, y_train,
            epochs=self.epochs,
            batch_size=self.batch_size,
            verbose=1
        )

    def predict(self, predict_steps: int = 5) -> Dict[str, List[float]]:
        """
        同时预测未来热度和情感
        :param predict_steps: 预测未来n个时间步
        :return: 字典，包含热度预测列表和情感预测列表
        """
        if self.model is None:
            raise RuntimeError("❌ 请先训练模型 (调用 train() 方法)")

        # 获取最后time_step个历史数据
        last_data = self._load_data()[-self.time_step:]
        # 标准化
        last_sequence = np.zeros_like(last_data)
        last_sequence[:, 0] = self.scaler_hot.transform(last_data[:, 0].reshape(-1, 1)).flatten()
        last_sequence[:, 1] = self.scaler_sent.transform(last_data[:, 1].reshape(-1, 1)).flatten()
        last_sequence = last_sequence.reshape(1, self.time_step, 2)
        
        hot_predictions = []
        sent_predictions = []

        for _ in range(predict_steps):
            # 预测
            pred = self.model.predict(last_sequence, verbose=0)
            # 反标准化
            hot_pred = self.scaler_hot.inverse_transform(pred[:, 0].reshape(-1, 1))[0][0]
            sent_pred = self.scaler_sent.inverse_transform(pred[:, 1].reshape(-1, 1))[0][0]
            
            hot_predictions.append(float(hot_pred))
            sent_predictions.append(float(sent_pred))
            
            # 更新序列
            last_sequence = np.roll(last_sequence, -1, axis=1)
            last_sequence[0, -1, :] = pred[0, :]

        return {
            "hot_predictions": hot_predictions,
            "sentiment_predictions": sent_predictions
        }

    def evaluate(self) -> Dict[str, float]:
        """评估模型性能（分别评估热度和情感）"""
        data = self._load_data()
        data_scaled = np.zeros_like(data)
        data_scaled[:, 0] = self.scaler_hot.transform(data[:, 0].reshape(-1, 1)).flatten()
        data_scaled[:, 1] = self.scaler_sent.transform(data[:, 1].reshape(-1, 1)).flatten()
        
        X_test, y_test = self._create_sequences(data_scaled)
        y_pred = self.model.predict(X_test, verbose=0)
        
        # 反标准化
        y_test_hot = self.scaler_hot.inverse_transform(y_test[:, 0].reshape(-1, 1))
        y_pred_hot = self.scaler_hot.inverse_transform(y_pred[:, 0].reshape(-1, 1))
        y_test_sent = self.scaler_sent.inverse_transform(y_test[:, 1].reshape(-1, 1))
        y_pred_sent = self.scaler_sent.inverse_transform(y_pred[:, 1].reshape(-1, 1))
        
        return {
            "hot_mse": float(mean_squared_error(y_test_hot, y_pred_hot)),
            "hot_mae": float(mean_absolute_error(y_test_hot, y_pred_hot)),
            "sentiment_mse": float(mean_squared_error(y_test_sent, y_pred_sent)),
            "sentiment_mae": float(mean_absolute_error(y_test_sent, y_pred_sent))
        }

# 导出模块
__all__ = ["LSTMMultivariatePredictor"]