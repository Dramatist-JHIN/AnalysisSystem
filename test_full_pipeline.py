"""
舆情分析系统 全流程测试代码
直接对接你现有的爬虫模块，零修改运行
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入你现有的爬虫
from src.crawler.simple_weibo_crawler import SimpleWeiboCrawler
# 导入全流程知识图谱模块
from src.kg.storer import OpinionGraphStorer
from src.kg.query import OpinionGraphQuery

def main():
    print("="*70)
    print("       舆情分析系统 全流程测试启动")
    print("="*70)

    # ==================== 第1步：爬虫获取数据（你现有的模块，完全不用改） ====================
    print("\n【第1步】调用爬虫获取微博数据...")
    crawler = SimpleWeiboCrawler()
    save_path = crawler.crawl()
    if not save_path:
        print("❌ 爬虫未获取到数据，结束测试")
        return

    # 读取爬虫数据
    import json
    with open(save_path, 'r', encoding='utf-8') as f:
        weibo_list = json.load(f)
    print(f"✅ 爬虫获取到 {len(weibo_list)} 条数据")

    # ==================== 第2步：全流程处理（NLP分析→数据库→知识图谱） ====================
    print("\n【第2步】全流程处理...")
    storer = OpinionGraphStorer()
    storer.store_crawler_data(weibo_list)

    # ==================== 第3步：查询验证结果 ====================
    print("\n【第3步】图谱数据验证...")
    query = OpinionGraphQuery()
    print(f"📊 总舆情数据量：{query.get_all_opinion_count()}")
    print(f"📊 情感分布：{query.get_sentiment_distribution()}")
    print(f"📊 事件类型分布：{query.get_event_type_distribution()}")

    # 关闭连接
    storer.close()

if __name__ == "__main__":
    main()