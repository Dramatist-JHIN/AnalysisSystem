"""
事件分类模块：基于舆情行业通用分类体系，给微博归类
完全复用你之前定义的8个一级分类+二级分类
"""
import os
import json
from dotenv import load_dotenv
from openai import OpenAI
from config.settings import EVENT_TYPE_SCHEMA

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", ".env"))

class EventClassifier:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url="https://open.bigmodel.cn/api/paas/v4/"
        )
        self.model = "glm-4-flash"
        # 把事件分类体系转成字符串，给大模型看
        self.event_type_str = json.dumps(EVENT_TYPE_SCHEMA, ensure_ascii=False, indent=2)
        print("✅ 事件分类模块初始化完成（基于舆情行业通用体系）")

    def classify(self, text: str) -> list:
        """
        给微博分类，返回匹配的事件类型列表（支持多标签）
        :param text: 微博文本
        :return: 事件类型列表，比如["产品服务类", "服务投诉"]
        """
        if not text or len(text.strip()) < 5:
            return []

        prompt = f"""
你是一个专业的舆情事件分类助手，请从以下舆情行业通用分类体系中，给微博文本选择最匹配的事件类型，严格按JSON格式输出。

舆情行业通用事件分类体系：
{self.event_type_str}

要求：
1. event_types：匹配的事件类型列表，优先选二级分类，没有合适的再选一级分类
2. 最多选3个最匹配的类型，不要多选

输出格式示例：
{{
    "event_types": ["产品服务类", "服务投诉"]
}}

微博文本：
{text}
        """

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content.strip())
            return result.get("event_types", [])
        except Exception as e:
            print(f"⚠️ 事件分类失败：{e}")
            return []