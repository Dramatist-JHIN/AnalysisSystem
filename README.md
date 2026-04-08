# 微博舆情分析系统 (Weibo Analysis System)

这是一个集 **分布式爬虫、知识图谱、NLP 分析与深度学习预测** 于一体的微博舆情监测与分析平台。系统能够自动抓取微博话题数据，提取实体与关系，构建知识图谱，并利用双变量 LSTM 模型预测舆情的热度与情感趋势。

## 🚀 核心功能

1.  **自动化数据采集**: 基于 Scrapy 框架的高性能微博 API 爬虫，支持多话题数据抓取。
2.  **多维度 NLP 分析**:
    *   **情感分析**: 利用智谱 GLM-4-Flash 进行精准的舆情极性判定。
    *   **实体关系抽取**: 自动识别微博内容中的人物、组织、地名及其逻辑关联。
    *   **事件分类**: 基于舆情行业通用体系对微博内容进行自动归类。
3.  **舆情知识图谱**: 
    *   使用 Neo4j 存储实体、事件及其关联，实现舆情传播路径的可视化探查。
    *   使用 SQLite 进行原始数据的结构化持久化。
4.  **趋势预测分析**: 
    *   构建 **多变量 LSTM 模型**，同时输入“舆情热度”与“情感分数”，预测未来舆情走向。
5.  **数据可视化**: 基于 Flask 的 Web 后台提供数据展示接口。

## 🛠️ 技术栈

*   **爬虫框架**: Scrapy, Beautiful Soup 4, Requests
*   **NLP & 大模型**: ZhipuAI API (GLM-4), OpenAI SDK
*   **数据库**: Neo4j (知识图谱), SQLite3 (结构化存储)
*   **深度学习**: TensorFlow / Keras (LSTM 预测)
*   **Web 框架**: Flask (可视化后端)
*   **其他工具**: Pandas, NumPy, Scikit-learn, Pydantic

## 📂 项目结构

```text
weibo_analysis_system/
├── src/
│   ├── crawler/        # Scrapy 爬虫实现（Spider, Pipelines, Middlewares）
│   ├── analysis/       # NLP 核心：情感分析、实体提取、LSTM 预测模型
│   ├── kg/             # 知识图谱操作：Neo4j 存储与 SQLite 查询接口
│   ├── preprocessing/  # 数据清洗与分词工具
│   └── visualization/  # Flask 可视化 Web 应用
├── config/             # 项目配置（settings.py, .env）
├── data/               # 数据存储（SQLite DB, Raw JSON, Debug Logs）
├── main.py             # 舆情分析系统执行主入口
└── test_*.py           # 系统全流程与模型测试脚本
```

## ⚙️ 环境配置

1.  **克隆项目**
    ```bash
    git clone <repository_url>
    cd weibo_analysis_system
    ```

2.  **安装依赖**
    ```bash
    pip install -r requirements.txt
    ```

3.  **配置环境变量**
    在 `config/.env` 文件中配置以下信息（参照 `config/settings.py`）：
    ```ini
    ZHIPUAI_API_KEY=你的API密钥
    NEO4J_URI=bolt://localhost:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=你的密码
    ```

4.  **初始化数据库**
    确保 Neo4j 服务已启动并配置正确。

## 📖 使用指南

-   **运行全流程测试**: 执行爬虫、数据入库、图谱构建及初步分析。
    ```bash
    python test_full_pipeline.py
    ```
-   **启动主程序**: 进行完整的舆情趋势预测输出。
    ```bash
    python main.py
    ```
-   **启动可视化面板**:
    ```bash
    python src/visualization/app.py
    ```
-   **模型评估**: 运行 `test_lstm_predict.py` 查看 LSTM 模型的预测效果。

## 📊 舆情预测原理
系统提取历史数据中每个时间节点的“热度（互动量等权重计算）”与“平均情感值”，构成双维度时间序列。LSTM 模型学习这些序列的非线性特征，从而预测未来 $n$ 个时间步的趋势变化。
