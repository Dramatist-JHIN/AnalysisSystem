# 顶部路径修复，彻底解决模块找不到的问题
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import time
import json
import re
import random
import brotli
import zstandard
from typing import List, Dict
from bs4 import BeautifulSoup
import requests

# 导入配置（仅PC端配置，无任何移动端逻辑）
from config.settings import CrawlerConfig

class SimpleWeiboCrawler:
    def __init__(self):
        self.config = CrawlerConfig()
        self.session = requests.Session()
        
        # 创建数据保存目录
        self.raw_data_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "data", "raw"
        )
        os.makedirs(self.raw_data_dir, exist_ok=True)
        
        # 调试HTML保存目录（排查问题必用）
        self.debug_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "data", "debug"
        )
        os.makedirs(self.debug_dir, exist_ok=True)
        
        print("✅ PC端微博爬虫初始化完成，已加载你浏览器的原生请求头")

    def _get_headers(self) -> Dict:
        """获取和浏览器完全一致的请求头，无任何修改"""
        return self.config.DEFAULT_HEADERS.copy()

    def _clean_text(self, text: str) -> str:
        """清洗微博文本噪声，适配PC端内容"""
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'#.*?#', '', text)
        text = re.sub(r'@[\w\u4e00-\u9fa5]+', '', text)
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        text = re.sub(r'[\U00010000-\U0010ffff]', '', text)
        return text

    def _parse_single_page(self, html: str, page_num: int) -> List[Dict]:
        """解析PC端微博话题页，适配最新页面结构"""
        weibo_list = []
        # 保存HTML到本地，排查问题时直接打开看内容
        with open(os.path.join(self.debug_dir, f"page_{page_num}.html"), 'w', encoding='utf-8') as f:
            f.write(html)
        
        soup = BeautifulSoup(html, 'lxml')
        # 匹配PC端微博的核心feed卡片，100%适配当前微博页面结构
        cards = soup.find_all('div', attrs={"action-type": "feed_list_item"})
        print(f"🔍 第{page_num}页找到 {len(cards)} 条微博卡片")
        
        for idx, card in enumerate(cards):
            try:
                # 1. 提取发布者昵称
                user_node = card.find('a', class_='name')
                user_name = self._clean_text(user_node.get_text()) if user_node else f"未知用户_{idx}"
                
                # 2. 提取微博正文（优先取完整展开内容，无则取默认摘要）
                content_node = card.find('p', attrs={"node-type": "feed_list_content_full"})
                if not content_node:
                    content_node = card.find('p', attrs={"node-type": "feed_list_content"})
                if not content_node:
                    continue
                content = self._clean_text(content_node.get_text())
                if len(content) < 5:
                    continue

                # 3. 提取发布时间
                time_node = card.find('a', attrs={"suda-data": "key=tblog_search_weibo&value=weibo_time"})
                publish_time = self._clean_text(time_node.get_text()) if time_node else "未知时间"
                
                # 4. 提取互动数据（转发、评论、点赞）
                act_bar = card.find('div', class_='card-act')
                reposts, comments, likes = 0, 0, 0
                if act_bar:
                    act_items = act_bar.find_all('li')
                    if len(act_items) >= 4:
                        # 转发数
                        reposts_text = act_items[1].get_text()
                        reposts = int(re.search(r'\d+', reposts_text).group()) if re.search(r'\d+', reposts_text) else 0
                        # 评论数
                        comments_text = act_items[2].get_text()
                        comments = int(re.search(r'\d+', comments_text).group()) if re.search(r'\d+', comments_text) else 0
                        # 点赞数
                        likes_text = act_items[3].get_text()
                        likes = int(re.search(r'\d+', likes_text).group()) if re.search(r'\d+', likes_text) else 0

                # 组装结构化数据
                weibo_data = {
                    "user_name": user_name,
                    "publish_time": publish_time,
                    "content": content,
                    "reposts": reposts,
                    "comments": comments,
                    "likes": likes,
                    "crawl_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                }
                weibo_list.append(weibo_data)
                print(f"📝 成功提取：{user_name} | {content[:40]}...")
                
            except Exception as e:
                print(f"⚠️ 解析第{idx+1}条微博失败，跳过：{str(e)}")
                continue
        
        return weibo_list

    def crawl(self) -> str:
        """爬取主流程，完全适配PC端配置"""
        all_weibos = []
        print(f"🚀 开始爬取话题：{self.config.TARGET_TOPIC_URL}")
        print(f"📄 计划爬取页数：{self.config.MAX_PAGES}，请求间隔：{self.config.REQUEST_DELAY}秒")

        for page in range(1, self.config.MAX_PAGES + 1):
            print(f"\n📍 正在爬取第 {page} 页...")
            # 构造PC端分页URL
            page_url = f"{self.config.TARGET_TOPIC_URL}&page={page}"
            
            try:
                # 发送请求，和浏览器行为完全一致
                response = self.session.get(
                    page_url,
                    headers=self._get_headers(),
                    timeout=self.config.TIMEOUT
                )
                response.raise_for_status()  # 直接抛出403/404等错误
                
                # 自动处理所有压缩格式（br/gzip/zstd，你请求头里包含的所有压缩方式）
                content_encoding = response.headers.get('Content-Encoding', '')
                if 'br' in content_encoding:
                    html = brotli.decompress(response.content).decode('utf-8')
                elif 'zstd' in content_encoding:
                    dctx = zstandard.ZstdDecompressor()
                    html = dctx.decompress(response.content).decode('utf-8')
                elif 'gzip' in content_encoding or 'deflate' in content_encoding:
                    html = response.text
                else:
                    html = response.text
                
                # 解析页面
                page_weibos = self._parse_single_page(html, page)
                all_weibos.extend(page_weibos)
                print(f"✅ 第 {page} 页爬取完成，提取 {len(page_weibos)} 条有效微博")
                
            except Exception as e:
                print(f"❌ 第 {page} 页爬取失败：{str(e)}")
                # 失败也等待，避免连续请求触发反爬
                if page < self.config.MAX_PAGES:
                    time.sleep(self.config.REQUEST_DELAY)
                continue
            
            # 非最后一页，添加等待间隔+随机抖动，模拟人类浏览行为
            if page < self.config.MAX_PAGES:
                wait_time = self.config.REQUEST_DELAY + random.uniform(0, 5)
                print(f"⏳ 等待 {wait_time:.1f} 秒后继续...")
                time.sleep(wait_time)

        # 保存最终数据
        if all_weibos:
            timestamp = time.strftime("%Y%m%d_%H%M%S", time.localtime())
            save_path = os.path.join(self.raw_data_dir, f"weibos_{timestamp}.json")
            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(all_weibos, f, ensure_ascii=False, indent=2)
            print(f"\n🎉 全部爬取完成！共获取 {len(all_weibos)} 条有效微博")
            print(f"💾 数据已保存至：{save_path}")
            return save_path
        else:
            print("\n❌ 未获取到任何有效微博数据")
            print("💡 排查方法：打开 data/debug/ 下的HTML文件，确认是否返回了正常的微博页面")
            return ""