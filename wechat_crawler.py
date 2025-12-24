#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信公众号文章爬虫
支持通过单篇文章链接抓取完整内容并保存为JSON格式
"""

import requests
import json
import re
import time
import os
from urllib.parse import urlparse, parse_qs, urljoin
from typing import Dict, Optional, List
import logging
from bs4 import BeautifulSoup
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WeChatCrawler:
    """微信公众号文章爬虫类"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://mp.weixin.qq.com/',
        })
    
    def normalize_url(self, url: str) -> str:
        """
        规范化文章URL
        确保URL是完整的格式
        """
        if not url.startswith('http'):
            url = 'https://mp.weixin.qq.com' + url
        return url
    
    def extract_article_id(self, url: str) -> Optional[str]:
        """
        从URL中提取文章ID（最后一个字段）
        例如: https://mp.weixin.qq.com/s/NrjZYUOVhlF7ZvgDNVY_gQ -> NrjZYUOVhlF7ZvgDNVY_gQ
        """
        try:
            # 移除可能的查询参数和锚点
            url = url.split('?')[0].split('#')[0]
            # 提取最后一个字段
            parts = url.rstrip('/').split('/')
            if parts:
                return parts[-1]
            return None
        except Exception as e:
            logger.error(f"提取文章ID失败: {e}")
            return None
    
    def sanitize_filename(self, filename: str, max_length: int = 100) -> str:
        """
        清理文件名，移除非法字符
        """
        # 移除或替换非法字符
        illegal_chars = r'[<>:"/\\|?*]'
        filename = re.sub(illegal_chars, '_', filename)
        
        # 移除前后空格和点
        filename = filename.strip(' .')
        
        # 限制长度
        if len(filename) > max_length:
            filename = filename[:max_length]
        
        # 如果为空，使用默认值
        if not filename:
            filename = 'article'
        
        return filename
    
    def generate_filename(self, url: str, title: str = None) -> str:
        """
        生成输出文件名：{文章ID}_{文章标题}.json
        """
        article_id = self.extract_article_id(url)
        if not article_id:
            article_id = 'article'
        
        if title:
            # 清理标题
            clean_title = self.sanitize_filename(title, max_length=50)
            filename = f"{article_id}_{clean_title}.json"
        else:
            filename = f"{article_id}.json"
        
        return filename
    
    def extract_from_script(self, html: str, var_name: str) -> Optional[str]:
        """
        从HTML的script标签中提取JavaScript变量值
        """
        patterns = [
            rf'var {var_name}\s*=\s*"([^"]+)"',
            rf'var {var_name}\s*=\s*\'([^\']+)\'',
            rf'var {var_name}\s*=\s*([^;]+);',
        ]
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                return match.group(1).strip('"\'')
        return None
    
    def extract_article_info(self, html: str) -> Dict:
        """
        从HTML中提取文章信息
        """
        soup = BeautifulSoup(html, 'html.parser')
        article_data = {}
        
        # 提取标题
        title_elem = soup.find('h1', class_='rich_media_title') or soup.find('h1', id='activity-name')
        if title_elem:
            article_data['title'] = title_elem.get_text(strip=True)
        else:
            # 从script中提取
            title = self.extract_from_script(html, 'msg_title')
            if title:
                article_data['title'] = title
        
        # 提取公众号信息
        account_info = {}
        
        # 公众号名称
        account_name_elem = soup.find('strong', class_='profile_nickname') or soup.find('a', id='js_name')
        if account_name_elem:
            account_info['name'] = account_name_elem.get_text(strip=True)
        else:
            nickname = self.extract_from_script(html, 'nickname')
            if nickname:
                account_info['name'] = nickname
        
        # 公众号ID
        account_id = self.extract_from_script(html, 'user_name')
        if account_id:
            account_info['id'] = account_id
        
        # 公众号头像
        account_avatar = self.extract_from_script(html, 'msg_cdn_url')
        if account_avatar:
            account_info['avatar'] = account_avatar
        
        if account_info:
            article_data['account'] = account_info
        
        # 提取作者
        author_elem = soup.find('a', class_='rich_media_meta_text') or soup.find('span', class_='rich_media_meta_text')
        if author_elem:
            article_data['author'] = author_elem.get_text(strip=True)
        else:
            author = self.extract_from_script(html, 'msg_desc')
            if author:
                article_data['author'] = author
        
        # 提取发布时间
        publish_time = None
        time_elem = soup.find('em', class_='rich_media_meta_text') or soup.find('span', id='publish_time')
        if time_elem:
            time_text = time_elem.get_text(strip=True)
            article_data['publish_time_text'] = time_text
        
        # 从script中提取时间戳
        ct = self.extract_from_script(html, 'ct')
        if ct:
            try:
                article_data['publish_timestamp'] = int(ct)
                article_data['publish_time'] = datetime.fromtimestamp(int(ct)).strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass
        
        # 提取文章摘要
        digest_elem = soup.find('p', class_='rich_media_meta_text')
        if digest_elem:
            article_data['digest'] = digest_elem.get_text(strip=True)
        
        return article_data
    
    def extract_text_content(self, soup: BeautifulSoup) -> Dict:
        """
        提取文章文字内容
        """
        content_data = {}
        
        # 提取正文内容
        content_elem = soup.find('div', class_='rich_media_content') or soup.find('div', id='js_content')
        if content_elem:
            # 保存HTML内容
            content_data['content_html'] = str(content_elem)
            
            # 提取纯文本
            content_text = content_elem.get_text(separator='\n', strip=True)
            content_data['content_text'] = content_text
            
            # 提取段落
            paragraphs = []
            for p in content_elem.find_all(['p', 'div'], recursive=False):
                text = p.get_text(strip=True)
                if text:
                    paragraphs.append(text)
            if paragraphs:
                content_data['paragraphs'] = paragraphs
        
        return content_data
    
    def extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """
        提取文章中的图片
        """
        images = []
        content_elem = soup.find('div', class_='rich_media_content') or soup.find('div', id='js_content')
        
        if content_elem:
            # 查找所有图片
            img_tags = content_elem.find_all('img')
            
            for idx, img in enumerate(img_tags):
                img_data = {
                    'index': idx + 1,
                    'alt': img.get('alt', ''),
                    'title': img.get('title', ''),
                }
                
                # 获取图片URL
                img_url = img.get('data-src') or img.get('src') or img.get('data-original')
                if img_url:
                    # 处理相对URL
                    if img_url.startswith('//'):
                        img_url = 'https:' + img_url
                    elif img_url.startswith('/'):
                        img_url = urljoin(base_url, img_url)
                    elif not img_url.startswith('http'):
                        img_url = urljoin(base_url, img_url)
                    
                    img_data['url'] = img_url
                    
                    # 获取图片尺寸
                    if img.get('width'):
                        img_data['width'] = img.get('width')
                    if img.get('height'):
                        img_data['height'] = img.get('height')
                    
                    images.append(img_data)
        
        return images
    
    def extract_media(self, soup: BeautifulSoup, html: str) -> Dict:
        """
        提取音频、视频等多媒体内容
        """
        media_data = {
            'audio': [],
            'video': [],
            'music': [],
        }
        
        content_elem = soup.find('div', class_='rich_media_content') or soup.find('div', id='js_content')
        
        if content_elem:
            # 提取音频
            audio_tags = content_elem.find_all('audio')
            for idx, audio in enumerate(audio_tags):
                audio_info = {
                    'index': idx + 1,
                    'src': audio.get('src', ''),
                    'title': audio.get('title', ''),
                }
                if audio_info['src']:
                    media_data['audio'].append(audio_info)
            
            # 提取视频
            video_tags = content_elem.find_all('video')
            for idx, video in enumerate(video_tags):
                video_info = {
                    'index': idx + 1,
                    'src': video.get('src', ''),
                    'poster': video.get('poster', ''),
                    'title': video.get('title', ''),
                }
                if video_info['src']:
                    media_data['video'].append(video_info)
            
            # 提取iframe（可能包含视频）
            iframe_tags = content_elem.find_all('iframe')
            for idx, iframe in enumerate(iframe_tags):
                iframe_info = {
                    'index': idx + 1,
                    'src': iframe.get('src', ''),
                    'type': 'iframe',
                }
                if iframe_info['src']:
                    media_data['video'].append(iframe_info)
        
        # 从script中提取音频信息
        voice_encode_fileid = self.extract_from_script(html, 'voice_encode_fileid')
        if voice_encode_fileid:
            media_data['audio'].append({
                'type': 'voice',
                'fileid': voice_encode_fileid,
            })
        
        return media_data
    
    def extract_links(self, soup: BeautifulSoup) -> List[Dict]:
        """
        提取文章中的链接
        """
        links = []
        content_elem = soup.find('div', class_='rich_media_content') or soup.find('div', id='js_content')
        
        if content_elem:
            link_tags = content_elem.find_all('a', href=True)
            for idx, link in enumerate(link_tags):
                link_info = {
                    'index': idx + 1,
                    'text': link.get_text(strip=True),
                    'url': link.get('href', ''),
                }
                if link_info['url']:
                    links.append(link_info)
        
        return links
    
    def crawl_article(self, article_url: str) -> Optional[Dict]:
        """
        爬取单篇微信公众号文章的完整内容
        
        Args:
            article_url: 文章URL，格式如: https://mp.weixin.qq.com/s/xxxxx
        
        Returns:
            包含完整文章信息的字典
        """
        try:
            # 规范化URL
            article_url = self.normalize_url(article_url)
            logger.info(f"开始爬取文章: {article_url}")
            
            # 获取文章页面
            response = self.session.get(article_url, timeout=15)
            response.raise_for_status()
            response.encoding = 'utf-8'
            
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            # 构建文章数据
            article_data = {
                'url': article_url,
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            
            # 提取基本信息
            logger.info("正在提取文章基本信息...")
            basic_info = self.extract_article_info(html)
            article_data.update(basic_info)
            
            # 提取文字内容
            logger.info("正在提取文章文字内容...")
            text_content = self.extract_text_content(soup)
            article_data.update(text_content)
            
            # 提取图片
            logger.info("正在提取文章图片...")
            images = self.extract_images(soup, article_url)
            if images:
                article_data['images'] = images
                article_data['image_count'] = len(images)
            
            # 提取多媒体内容（音频、视频等）
            logger.info("正在提取多媒体内容...")
            media = self.extract_media(soup, html)
            if any(media.values()):
                article_data['media'] = media
                if media['audio']:
                    article_data['audio_count'] = len(media['audio'])
                if media['video']:
                    article_data['video_count'] = len(media['video'])
            
            # 提取链接
            logger.info("正在提取文章链接...")
            links = self.extract_links(soup)
            if links:
                article_data['links'] = links
                article_data['link_count'] = len(links)
            
            logger.info("文章爬取完成")
            return article_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"获取文章失败: {e}")
            return None
        except Exception as e:
            logger.error(f"解析文章异常: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def save_to_json(self, article_data: Dict, filename: str = 'wechat_article.json'):
        """
        保存文章到JSON文件
        
        Args:
            article_data: 文章数据（字典）
            filename: 输出文件名
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(article_data, f, ensure_ascii=False, indent=2)
            logger.info(f"文章已保存到 {filename}")
        except Exception as e:
            logger.error(f"保存文件失败: {e}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='微信公众号文章爬虫')
    parser.add_argument('url', type=str, nargs='?', help='微信公众号文章URL')
    parser.add_argument('--url', type=str, dest='article_url', help='微信公众号文章URL（与位置参数二选一）')
    parser.add_argument('--output', type=str, default=None, help='输出文件名（默认自动生成：{文章ID}_{文章标题}.json）')
    
    args = parser.parse_args()
    
    # 获取文章URL
    article_url = args.article_url or args.url
    
    if not article_url:
        print("错误: 请提供微信公众号文章URL")
        print("\n使用方法:")
        print("python wechat_crawler.py <文章URL>")
        print("或")
        print("python wechat_crawler.py --url <文章URL>")
        print("\n示例:")
        print("python wechat_crawler.py https://mp.weixin.qq.com/s/NrjZYUOVhlF7ZvgDNVY_gQ")
        print("\n输出文件:")
        print("默认自动生成文件名：{文章ID}_{文章标题}.json")
        print("使用 --output 参数可自定义输出文件名")
        return
    
    crawler = WeChatCrawler()
    
    # 爬取文章
    article_data = crawler.crawl_article(article_url)
    
    if article_data:
        # 生成输出文件名
        if args.output:
            output_filename = args.output
        else:
            title = article_data.get('title', '')
            output_filename = crawler.generate_filename(article_url, title)
        
        # 保存到JSON
        crawler.save_to_json(article_data, output_filename)
        print(f"\n✅ 成功爬取文章: {article_data.get('title', '未知标题')}")
        print(f"📄 已保存到: {output_filename}")
        print(f"\n文章信息:")
        print(f"  - 标题: {article_data.get('title', 'N/A')}")
        print(f"  - 作者: {article_data.get('author', 'N/A')}")
        if 'account' in article_data:
            print(f"  - 公众号: {article_data['account'].get('name', 'N/A')}")
        if 'images' in article_data:
            print(f"  - 图片数量: {article_data.get('image_count', 0)}")
        if 'media' in article_data:
            if article_data['media'].get('audio'):
                print(f"  - 音频数量: {len(article_data['media']['audio'])}")
            if article_data['media'].get('video'):
                print(f"  - 视频数量: {len(article_data['media']['video'])}")
    else:
        print("❌ 未能爬取到文章，请检查URL是否正确")


if __name__ == '__main__':
    main()

