"""
知识图谱Schema定义：舆情场景的节点、关系规范
"""
# 顶部路径修复，解决找不到config包的问题
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import EVENT_TYPE_SCHEMA
# ==================== 节点类型定义 ====================
NODE_TYPES = {
    # 舆情内容节点：核心节点，对应数据库的单条舆情数据
    "PublicOpinion": [
        "data_id", "content", "published_time", "capture_time",
        "sentiment", "reposts", "comments", "likes"
    ],
    # 发布者节点：对应微博用户
    "WeiboUser": ["user_name", "user_id"],
    # 平台节点：数据来源平台
    "SourcePlatform": ["platform_name"],
    # 事件类型节点：对应舆情行业通用分类体系
    "EventType": ["type_name", "level"],  # level=1一级分类，level=2二级分类
    # 话题节点：对应微博话题/关键词
    "Topic": ["topic_name"],
    # 实体节点：对应舆情中的实体（人物、企业、地点等）
    "Entity": ["entity_name", "entity_type"]
}

# ==================== 关系类型定义 ====================
RELATION_TYPES = {
    # 发布者 → 发布了 → 舆情内容
    "POSTED": "发布了",
    # 舆情内容 → 发布于 → 平台
    "PUBLISHED_ON": "发布于",
    # 舆情内容 → 属于 → 事件类型
    "BELONGS_TO": "属于",
    # 舆情内容 → 提及 → 话题
    "MENTIONS_TOPIC": "提及",
    # 舆情内容 → 提及 → 实体
    "MENTIONS_ENTITY": "提及",
    # 二级事件分类 → 属于 → 一级事件分类
    "SUB_TYPE_OF": "子分类属于"
}

# ==================== 事件分类节点初始化数据 ====================
def get_event_type_init_data():
    """生成事件分类节点的初始化数据，用于图谱初始化"""
    init_data = []
    # 一级分类
    for level1_type in EVENT_TYPE_SCHEMA.keys():
        init_data.append({
            "name": level1_type,
            "level": 1
        })
        # 二级分类
        for level2_type in EVENT_TYPE_SCHEMA[level1_type]:
            init_data.append({
                "name": level2_type,
                "level": 2,
                "parent": level1_type
            })
    return init_data