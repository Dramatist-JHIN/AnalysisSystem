"""
知识图谱查询接口：给后续可视化、舆情分析模块提供标准化查询能力
"""
from py2neo import Graph
from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", ".env"))

class OpinionGraphQuery:
    def __init__(self):
        self.graph = Graph(
            os.getenv("NEO4J_URI"),
            auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
        )

    def get_all_opinion_count(self) -> int:
        """获取总舆情数据量"""
        result = self.graph.run("MATCH (n:PublicOpinion) RETURN count(n) as count").data()
        return result[0]["count"]

    def get_sentiment_distribution(self) -> list:
        """获取情感分布统计"""
        cypher = """
        MATCH (o:PublicOpinion)
        RETURN 
            CASE 
                WHEN o.sentiment > 0.3 THEN '正面'
                WHEN o.sentiment < -0.3 THEN '负面'
                ELSE '中性'
            END as sentiment,
            count(o) as count
        """
        return self.graph.run(cypher).data()

    def get_event_type_distribution(self) -> list:
        """获取事件类型分布统计"""
        cypher = """
        MATCH (o:PublicOpinion)-[:BELONGS_TO]->(t:EventType)
        RETURN t.type_name as event_type, count(o) as count
        ORDER BY count DESC
        """
        return self.graph.run(cypher).data()

    def get_top_user_by_post(self, limit: int = 10) -> list:
        """获取发布量最高的用户"""
        cypher = """
        MATCH (u:WeiboUser)-[:POSTED]->(o:PublicOpinion)
        RETURN u.user_name as user_name, count(o) as post_count
        ORDER BY post_count DESC
        LIMIT $limit
        """
        return self.graph.run(cypher, limit=limit).data()

    def get_relation_graph(self, limit: int = 100) -> dict:
        """获取可视化用的关系图谱数据"""
        cypher = """
        MATCH (s)-[r]->(o)
        RETURN id(s) as source, id(o) as target, type(r) as label
        LIMIT $limit
        """
        edges = self.graph.run(cypher, limit=limit).data()
        # 获取节点
        node_cypher = """
        MATCH (n)
        RETURN id(n) as id, labels(n)[0] as label, properties(n) as properties
        LIMIT $limit
        """
        nodes = self.graph.run(node_cypher, limit=limit).data()
        return {"nodes": nodes, "edges": edges}