"""
知识图谱存储核心类：集成前置NLP分析，全流程自动化
"""
# ========== 新增：强制修复路径，必须放在文件第一行 ==========
import sys
import os
# 获取当前文件所在目录的上上级目录（项目根目录）
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(project_root)
# ======================================================
import json
from py2neo import Graph, Node, Relationship
from dotenv import load_dotenv
from typing import List, Dict

from src.kg.schema import NODE_TYPES, RELATION_TYPES, get_event_type_init_data
from src.kg.db_handler import PublicOpinionDB
# 新增：导入前置NLP模块
from src.analysis.sentiment_analyzer import SentimentAnalyzer
from src.analysis.entity_relation_extractor import EntityRelationExtractor
from src.analysis.event_classifier import EventClassifier

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", ".env"))

class OpinionGraphStorer:
    def __init__(self):
        self.graph = Graph(
            os.getenv("NEO4J_URI"),
            auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
        )
        self.db = PublicOpinionDB()
        # 初始化前置NLP模块
        self.sentiment_analyzer = SentimentAnalyzer()
        self.entity_extractor = EntityRelationExtractor()
        self.event_classifier = EventClassifier()
        # 初始化图谱Schema
        self._init_graph_schema()
        print("✅ 舆情知识图谱全流程模块初始化完成")

    def _init_graph_schema(self):
        """（你之前的代码不变，省略重复内容）"""
        constraints = [
            ("PublicOpinion", "data_id"),
            ("WeiboUser", "user_name"),
            ("SourcePlatform", "platform_name"),
            ("EventType", "type_name"),
            ("Topic", "topic_name"),
            ("Entity", "entity_name")
        ]
        for label, key in constraints:
            try:
                self.graph.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{key} IS UNIQUE")
            except Exception as e:
                pass
        event_type_data = get_event_type_init_data()
        for item in event_type_data:
            event_node = Node("EventType", type_name=item["name"], level=item["level"])
            self.graph.merge(event_node, "EventType", "type_name")
            if item["level"] == 2:
                parent_node = self.graph.nodes.match("EventType", type_name=item["parent"]).first()
                if parent_node:
                    self.graph.merge(Relationship(event_node, "SUB_TYPE_OF", parent_node))
        print("✅ 事件分类体系节点初始化完成")

    def _process_single_data(self, db_data: Dict):
        """
        核心流程：处理单条数据 → 前置NLP分析 → 回填数据库 → 构建图谱
        """
        data_id = db_data["DataID"]
        content = db_data["SummaryInfo"]
        print(f"\n📍 正在处理数据：{data_id} - {content[:40]}...")

        # ==================== 第1步：前置NLP分析（必须在图谱前） ====================
        # 1.1 情感分析
        sentiment_score, sentiment_reason = self.sentiment_analyzer.analyze(content)
        # 1.2 实体识别+关系抽取
        entities, relations = self.entity_extractor.extract(content)
        # 1.3 事件分类
        event_types = self.event_classifier.classify(content)

        # ==================== 第2步：回填分析结果到数据库 ====================
        update_sql = """
        UPDATE PublicOpinionData 
        SET Sentiment = ?, SentimentReason = ?, Entities = ?, TopicTags = ?, ProcessedFlag = 1
        WHERE DataID = ?
        """
        self.db.cursor.execute(update_sql, (
            sentiment_score,
            sentiment_reason,
            json.dumps(entities, ensure_ascii=False),
            json.dumps(event_types, ensure_ascii=False),
            data_id
        ))
        self.db.conn.commit()
        print(f"✅ NLP分析完成，已回填数据库")

        # ==================== 第3步：构建知识图谱 ====================
        # 解析互动数据
        engagement = json.loads(db_data["EngagementMetrics"])
        # 3.1 创建核心舆情内容节点
        opinion_node = Node(
            "PublicOpinion",
            data_id=data_id,
            content=content,
            published_time=db_data["PublishedTime"],
            capture_time=db_data["CaptureTime"],
            sentiment=sentiment_score,
            reposts=engagement["reposts"],
            comments=engagement["comments"],
            likes=engagement["likes"]
        )
        self.graph.merge(opinion_node, "PublicOpinion", "data_id")

        # 3.2 创建发布者节点+关系
        user_node = Node("WeiboUser", user_name=db_data["AuthorName"], user_id=db_data["AuthorID"])
        self.graph.merge(user_node, "WeiboUser", "user_name")
        self.graph.merge(Relationship(user_node, "POSTED", opinion_node))

        # 3.3 创建平台节点+关系
        platform_node = Node("SourcePlatform", platform_name=db_data["SourcePlatform"])
        self.graph.merge(platform_node, "SourcePlatform", "platform_name")
        self.graph.merge(Relationship(opinion_node, "PUBLISHED_ON", platform_node))

        # 3.4 创建实体节点+关系
        for entity in entities:
            entity_node = Node("Entity", entity_name=entity["name"], entity_type=entity["type"])
            self.graph.merge(entity_node, "Entity", "entity_name")
            self.graph.merge(Relationship(opinion_node, "MENTIONS_ENTITY", entity_node))

        # 3.5 创建事件类型节点+关系
        for event_type in event_types:
            event_node = self.graph.nodes.match("EventType", type_name=event_type).first()
            if event_node:
                self.graph.merge(Relationship(opinion_node, "BELONGS_TO", event_node))

        print(f"✅ 知识图谱构建完成")

    def store_crawler_data(self, weibo_list: List[Dict]):
        """
        核心入口：直接接收爬虫输出，全流程自动化处理
        """
        print("\n" + "="*70)
        print("       舆情知识图谱全流程处理启动")
        print("="*70)

        # 1. 批量存入结构化数据库
        self.db.insert_batch_data(weibo_list)
        # 2. 获取未分析的数据
        unprocessed_data = self.db.get_unprocessed_data()
        print(f"\n📊 待处理数据量：{len(unprocessed_data)}")
        # 3. 逐条处理：NLP分析→回填→构建图谱
        for data in unprocessed_data:
            self._process_single_data(data)
        print("\n" + "="*70)
        print("       🎉 全流程处理完成！")
        print("="*70)
        print("\n💡 打开Neo4j Browser，执行 MATCH (n) RETURN n 查看完整知识图谱")

    def clear_all_data(self):
        self.graph.run("MATCH (n) DETACH DELETE n")
        self.db.cursor.execute("DELETE FROM PublicOpinionData")
        self.db.conn.commit()
        print("⚠️ 所有数据已清空")

    def close(self):
        self.db.close()