"""
结构化数据库操作类：基于SQLite，完全匹配你提供的舆情表结构
"""
import os
import sqlite3
import numpy as np
import json
import uuid
import time
from datetime import datetime
from dotenv import load_dotenv
from typing import List, Dict

# 加载环境变量
load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", ".env"))

class PublicOpinionDB:
    def __init__(self):
        # 数据库文件路径
        self.db_path = os.getenv("SQLITE_DB_PATH", "data/db/public_opinion.db")
        # 确保数据库目录存在
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        # 初始化数据库连接
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # 支持按列名访问
        self.cursor = self.conn.cursor()
        # 初始化表
        self._init_table()
        print("✅ 结构化数据库初始化完成")

    def _init_table(self):
        """初始化舆情数据表，完全匹配你提供的表结构"""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS PublicOpinionData (
            DataID TEXT PRIMARY KEY,
            PublishedTime INTEGER,
            CaptureTime INTEGER,
            SourcePlatform TEXT,
            SourcePage TEXT,
            AuthorID TEXT,
            AuthorName TEXT,
            Language TEXT DEFAULT 'zh-CN',
            SummaryInfo TEXT,
            KeyWords TEXT,
            TopicTags TEXT,
            Sentiment REAL,
            SentimentReason TEXT,
            Entities TEXT,
            EngagementMetrics TEXT,
            Attachments TEXT,
            RawData TEXT,
            ProcessedFlag INTEGER DEFAULT 0
        );
        """
        self.cursor.execute(create_table_sql)
        self.conn.commit()

    def _weibo_data_to_db_format(self, weibo_data: Dict) -> Dict:
        """
        把爬虫输出的微博数据，转换为数据库表的标准格式
        完全兼容你现有爬虫的输出格式，零修改对接
        """
        # 生成唯一数据ID
        data_id = str(uuid.uuid4())
        # 当前时间戳（抓取时间）
        capture_time = int(time.time())
        # 处理发布时间（微博的发布时间转时间戳）
        try:
            # 适配微博的时间格式，比如"2026-04-01 12:00:00"、"10分钟前"等
            from dateutil.parser import parse
            published_time = int(parse(weibo_data.get("publish_time", "")).timestamp())
        except:
            published_time = capture_time

        # 互动数据转JSON
        engagement_metrics = json.dumps({
            "reposts": weibo_data.get("reposts", 0),
            "comments": weibo_data.get("comments", 0),
            "likes": weibo_data.get("likes", 0)
        }, ensure_ascii=False)

        # 原始数据转JSON
        raw_data = json.dumps(weibo_data, ensure_ascii=False)

        # 组装标准格式
        return {
            "DataID": data_id,
            "PublishedTime": published_time,
            "CaptureTime": capture_time,
            "SourcePlatform": "微博",
            "SourcePage": weibo_data.get("source_url", ""),
            "AuthorID": weibo_data.get("user_id", ""),
            "AuthorName": weibo_data.get("user_name", "未知用户"),
            "Language": "zh-CN",
            "SummaryInfo": weibo_data.get("content", "")[:500],  # 摘要取前500字
            "KeyWords": json.dumps([], ensure_ascii=False),  # 后续关键词分析模块填充
            "TopicTags": json.dumps([], ensure_ascii=False),  # 后续事件分类模块填充
            "Sentiment": 0.0,  # 后续情感分析模块填充
            "SentimentReason": "",  # 后续情感分析模块填充
            "Entities": json.dumps([], ensure_ascii=False),  # 后续实体抽取模块填充
            "EngagementMetrics": engagement_metrics,
            "Attachments": json.dumps([], ensure_ascii=False),
            "RawData": raw_data,
            "ProcessedFlag": 0  # 0=未分析，1=已分析
        }

    def insert_single_data(self, weibo_data: Dict) -> str:
        """
        插入单条微博数据到数据库
        :param weibo_data: 爬虫输出的单条微博数据
        :return: 插入的DataID
        """
        db_data = self._weibo_data_to_db_format(weibo_data)
        # 去重判断：同一作者+同一发布时间+同一内容，不重复插入
        check_sql = """
        SELECT DataID FROM PublicOpinionData 
        WHERE AuthorName = ? AND PublishedTime = ? AND SummaryInfo = ?
        """
        self.cursor.execute(check_sql, (db_data["AuthorName"], db_data["PublishedTime"], db_data["SummaryInfo"]))
        if self.cursor.fetchone():
            print(f"⚠️ 数据已存在，跳过插入：{db_data['AuthorName']} - {db_data['SummaryInfo'][:30]}...")
            return ""

        # 插入数据
        insert_sql = """
        INSERT INTO PublicOpinionData (
            DataID, PublishedTime, CaptureTime, SourcePlatform, SourcePage,
            AuthorID, AuthorName, Language, SummaryInfo, KeyWords, TopicTags,
            Sentiment, SentimentReason, Entities, EngagementMetrics,
            Attachments, RawData, ProcessedFlag
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.cursor.execute(insert_sql, tuple(db_data.values()))
        self.conn.commit()
        print(f"✅ 数据插入成功，DataID：{db_data['DataID']}")
        return db_data["DataID"]

    def insert_batch_data(self, weibo_list: List[Dict]) -> List[str]:
        """批量插入微博数据"""
        data_ids = []
        for weibo in weibo_list:
            data_id = self.insert_single_data(weibo)
            if data_id:
                data_ids.append(data_id)
        print(f"\n🎉 批量插入完成，共成功插入 {len(data_ids)} 条数据")
        return data_ids

    def get_unprocessed_data(self) -> List[Dict]:
        """获取所有未分析的数据（ProcessedFlag=0），给后续分析模块用"""
        query_sql = "SELECT * FROM PublicOpinionData WHERE ProcessedFlag = 0"
        self.cursor.execute(query_sql)
        rows = self.cursor.fetchall()
        return [dict(row) for row in rows]

    def update_processed_flag(self, data_id: str, flag: int = 1):
        """更新数据的分析状态"""
        update_sql = "UPDATE PublicOpinionData SET ProcessedFlag = ? WHERE DataID = ?"
        self.cursor.execute(update_sql, (flag, data_id))
        self.conn.commit()

    def close(self):
        """关闭数据库连接"""
        self.conn.close()
    # 在 PublicOpinionDB 类中添加以下方法
    def get_relevant_timeseries(self, node_name: str = None) -> np.ndarray:
        """
        从知识图谱关联数据获取【多变量时序数据】
        :param node_name: 知识图谱节点名称
        :return: 二维数组，形状 (n_samples, 2)
                第0列：舆情热度 (likes + comments + reposts)
                第1列：情感分数 (-1.0 ~ 1.0)
        """
        try:
            # 同时查询热度和情感分数
            self.cursor.execute("""
                SELECT 
                    likes + comments + reposts AS total_hot,
                    sentiment_score
                FROM PublicOpinionData
                ORDER BY published_time ASC
            """)
            results = self.cursor.fetchall()
            
            if not results:
                print("⚠️  未获取到有效数据，生成模拟多变量数据...")
                return self._generate_mock_multivariate_data()
                
            # 转换为 numpy 二维数组
            return np.array([[float(item[0]), float(item[1])] for item in results])
        except Exception as e:
            print(f"⚠️  获取多变量时序数据异常: {str(e)}")
            return self._generate_mock_multivariate_data()

    def _generate_mock_multivariate_data(self) -> np.ndarray:
        """生成模拟的多变量时序数据（用于测试）"""
        time_points = np.arange(0, 30)
        # 模拟热度：上升趋势 + 噪声
        hot_trend = 2 * time_points + 10
        hot_noise = np.random.normal(0, 3, time_points.shape)
        # 模拟情感：波动趋势 + 噪声
        sent_trend = 0.5 * np.sin(time_points * 0.3)
        sent_noise = np.random.normal(0, 0.1, time_points.shape)
        
        # 组合成二维数组 (n_samples, 2)
        return np.column_stack((hot_trend + hot_noise, sent_trend + sent_noise))
    
    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS PublicOpinionData (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT,
                published_time TEXT,
                author TEXT,
                likes INTEGER,
                comments INTEGER,
                reposts INTEGER,
                sentiment TEXT,          -- 👈 新增：情感极性 (positive/negative/neutral)
                sentiment_score REAL,    -- 👈 新增：情感分数 (-1.0 ~ 1.0)
                event_type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()  