"""
全局配置文件：舆情事件分类体系、爬虫配置等
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

# ==================== 舆情行业通用事件分类体系 ====================
EVENT_TYPE_SCHEMA = {
    "品牌声誉类": ["品牌口碑", "代言人舆情", "品牌侵权", "品牌辟谣", "品牌活动舆情"],
    "产品服务类": ["产品质量", "产品上新", "服务投诉", "售后问题", "虚假宣传"],
    "企业经营类": ["高管变动", "财报发布", "投融资", "并购重组", "上市退市", "企业战略调整"],
    "违法违规类": ["行政处罚", "监管问询", "司法诉讼", "偷税漏税", "合规违规", "反垄断"],
    "社会民生类": ["民生政策", "民生投诉", "公共服务", "社会热点", "民生事件"],
    "政策法规类": ["政策发布", "政策解读", "监管新规", "行业规范", "地方政策"],
    "突发事件类": ["安全事故", "自然灾害", "突发舆情", "公关危机", "群体性事件"],
    "行业动态类": ["行业数据", "行业趋势", "技术革新", "竞品动态", "行业活动"]
}

# 所有一级事件分类列表
EVENT_TYPE_LEVEL1 = list(EVENT_TYPE_SCHEMA.keys())

class CrawlerConfig:
    # ==================== 爬取目标配置（PC端话题页） ====================
    # 目标话题URL，和你浏览器访问的完全一致，可自行替换话题
    TARGET_TOPIC_URL = "https://s.weibo.com/weibo?q=%23人工智能%23"
    # 最大爬取页数（建议≤3页，学习测试足够，避免触发反爬）
    MAX_PAGES = 2
    # 请求间隔（秒，必须≥15，避免账号/IP被封禁）
    REQUEST_DELAY = 18

    # ==================== 反爬配置 ====================
    TIMEOUT = 30
    DEFAULT_HEADERS = {
        "Host": "s.weibo.com",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "Cache-Control": "no-cache",
        "Cookie": "SCF=AhMxdZlR4TZQQv8ndwo0Ep_lyNDX4RwSApyIEyEoymgG0U32dYsQkXAW9ML9iX5zxTZwubO9YYF5PoFpHt9RjSg.; SUB=_2A25Ez7VcDeRhGeFG7VUZ9ivIzDiIHXVnpUiUrDV8PUNbmtAYLVCnkW9NeRn0PpGg2rQVzX3gRu7psLkkOR83j37C; SUBP=0033WrSXqPxfM725Ws9jqgMF55529P9D9WWOunruc7WlhQk5bOuP.rqj5NHD95QN1hqN1hqfShMXWs4DqcjMi--NiK.Xi-2Ri--ciKnRi-zNS0ncS0ncSKBNS5tt; ALF=02_1777553932; SINAGLOBAL=8889508205566.963.1774961934595; UOR=,,cn.bing.com; _s_tentry=cn.bing.com; Apache=3296282817491.96.1775262835740; ULV=1775262835749:4:3:4:3296282817491.96.1775262835740:1775128483904; PC_TOKEN=5556a9d3ef",
        "Pragma": "no-cache",
        "Priority": "u=0, i",
        "Referer": "https://www.doubao.com/",
        "Sec-Ch-Ua": '"Chromium";v="146", "Not-A.Brand";v="24", "Microsoft Edge";v="146"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "cross-site",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0"
    }