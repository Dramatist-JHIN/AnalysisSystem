"""
多变量 LSTM 综合预测测试代码
同时预测：舆情热度趋势 + 情感趋势
"""
import numpy as np
import matplotlib.pyplot as plt
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.analysis.lstm_predictor import LSTMMultivariatePredictor

def test_multivariate_prediction():
    print("=" * 80)
    print("🎯 知识图谱多变量 LSTM 综合预测测试")
    print("📊 同时预测：舆情热度趋势 + 情感趋势")
    print("=" * 80)

    # 1. 初始化多变量预测器
    predictor = LSTMMultivariatePredictor(
        time_step=7,
        epochs=30,
        batch_size=4
    )

    # 2. 训练模型
    predictor.train(node_name="微博舆情热点")

    # 3. 同时预测未来5个时间步
    predictions = predictor.predict(predict_steps=5)
    hot_pred = predictions["hot_predictions"]
    sent_pred = predictions["sentiment_predictions"]
    
    print(f"\n📊 预测未来5个时间步：")
    print(f"  🔥 舆情热度预测: {[f'{x:.2f}' for x in hot_pred]}")
    print(f"  💖 情感分数预测: {[f'{x:.2f}' for x in sent_pred]}")

    # 4. 模型评估
    evaluation = predictor.evaluate()
    print(f"\n📈 模型评估：")
    print(f"  热度预测 - MSE: {evaluation['hot_mse']:.4f}, MAE: {evaluation['hot_mae']:.4f}")
    print(f"  情感预测 - MSE: {evaluation['sentiment_mse']:.4f}, MAE: {evaluation['sentiment_mae']:.4f}")

    # 5. 双维度可视化
    print("\n🎨 生成综合可视化图谱...")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    
    # 获取历史数据
    history_data = predictor._load_data()
    history_hot = history_data[:, 0]
    history_sent = history_data[:, 1]
    last_idx = len(history_hot)
    future_idx = np.arange(last_idx, last_idx + len(hot_pred))

    # 子图1：舆情热度
    ax1.plot(history_hot, label='历史热度', color='blue', alpha=0.7)
    ax1.plot(future_idx, hot_pred, label='预测热度', color='red', linestyle='--', marker='o')
    ax1.set_title('知识图谱舆情热度时序分析（LSTM多变量预测）', fontsize=14)
    ax1.set_ylabel('热度值', fontsize=12)
    ax1.legend(fontsize=12)
    ax1.grid(True, alpha=0.3)

    # 子图2：情感趋势
    ax2.plot(history_sent, label='历史情感', color='green', alpha=0.7)
    ax2.plot(future_idx, sent_pred, label='预测情感', color='purple', linestyle='--', marker='s')
    ax2.set_title('知识图谱情感分数时序分析（LSTM多变量预测）', fontsize=14)
    ax2.set_xlabel('时间步', fontsize=12)
    ax2.set_ylabel('情感分数 (-1.0负面 ~ 1.0正面)', fontsize=12)
    ax2.legend(fontsize=12)
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)  # 中性线

    plt.tight_layout()
    plt.savefig('lstm_multivariate_prediction.png', dpi=300)
    print("✅ 综合可视化图谱已保存至: lstm_multivariate_prediction.png")

    print("\n🎉 多变量 LSTM 综合预测模块测试完成！")
    return predictions

if __name__ == "__main__":
    test_multivariate_prediction()