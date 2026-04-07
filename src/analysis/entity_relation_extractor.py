"""
实体识别+关系抽取模块：从微博文本中提取实体和语义关系
实体类型：人物(Person)、企业(Company)、产品(Product)、地点(Location)
关系类型：提及(MENTIONS)、涉及(INVOLVES)
"""
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", ".env"))

class EntityRelationExtractor:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url="https://open.bigmodel.cn/api/paas/v4/"
        )
        self.model = "glm-4-flash"
        print("✅ 实体识别+关系抽取模块初始化完成")

    def extract(self, text: str) -> tuple:
        """
        提取实体和关系
        :param text: 微博文本
        :return: (实体列表: list, 关系列表: list)
        """
        if not text or len(text.strip()) < 5:
            return [], []

        prompt = f"""
你是一个专业的舆情实体关系抽取助手，请从以下微博文本中提取实体和关系，严格按JSON格式输出。

要求：
1. entities：实体列表，每个实体包含name（实体名）、type（实体类型：Person/Company/Product/Location）
2. relations：关系列表，每个关系包含source（源实体名）、target（目标实体名）、type（关系类型：MENTIONS/INVOLVES）
3. 如果没有实体或关系，返回空列表即可

输出格式示例：
{{
    "entities": [
        {{"name": "张三", "type": "Person"}},
        {{"name": "某科技公司", "type": "Company"}}
    ],
    "relations": [
        {{"source": "某科技公司", "target": "张三", "type": "INVOLVES"}}
    ]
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
            return result.get("entities", []), result.get("relations", [])
        except Exception as e:
            print(f"⚠️ 实体关系抽取失败：{e}")
            return [], []