"""
情感分析模块：使用免费大模型API，给每条微博计算情感倾向值
情感值范围：-1（极端负面）~ 1（极端正面），0为中性
"""
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

# 加载环境变量
load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", ".env"))

class SentimentAnalyzer:
    def __init__(self):
        # 初始化智谱AI客户端（永久免费）
        self.client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url="https://open.bigmodel.cn/api/paas/v4/"
        )
        self.model = "glm-4-flash"
        print("✅ 情感分析模块初始化完成（使用智谱GLM-4-Flash）")

    def analyze(self, text: str) -> tuple:
        """
        分析单条微博的情感
        :param text: 微博文本
        :return: (情感值: float, 情感原因: str)
        """
        if not text or len(text.strip()) < 5:
            return 0.0, "文本过短，无法分析"

        prompt = f"""
你是一个专业的舆情情感分析助手，请分析以下微博文本的情感倾向，严格按JSON格式输出，不要有其他文字。

要求：
1. sentiment_score：情感值，范围-1到1，-1极端负面，0中性，1极端正面
2. sentiment_reason：简短说明情感分析的原因，不超过50字

输出格式示例：
{{
    "sentiment_score": 0.8,
    "sentiment_reason": "文本表达了对产品的强烈正面评价"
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
            return float(result.get("sentiment_score", 0.0)), result.get("sentiment_reason", "")
        except Exception as e:
            print(f"⚠️ 情感分析失败：{e}")
            return 0.0, "分析失败"