# 微信公众号文章爬虫

一个用于抓取单篇微信公众号文章完整内容并保存为JSON格式的Python爬虫工具。

## 功能特性

- ✅ 支持通过单篇文章URL抓取完整内容
- ✅ 提取文章标题、作者、发布时间
- ✅ 提取公众号信息（名称、ID、头像）
- ✅ 提取文章文字内容（HTML和纯文本）
- ✅ 提取所有图片（URL、alt文本、尺寸）
- ✅ 提取音频、视频等多媒体内容
- ✅ 提取文章中的链接
- ✅ 自动保存为JSON格式
- ✅ 包含详细的日志输出

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
python wechat_crawler.py <文章URL>
```

### 示例

```bash
python wechat_crawler.py https://mp.weixin.qq.com/s/NrjZYUOVhlF7ZvgDNVY_gQ
```

### 自定义输出文件名

```bash
python wechat_crawler.py https://mp.weixin.qq.com/s/NrjZYUOVhlF7ZvgDNVY_gQ --output my_article.json
```

### 使用 --url 参数

```bash
python wechat_crawler.py --url https://mp.weixin.qq.com/s/NrjZYUOVhlF7ZvgDNVY_gQ
```

## 参数说明

- `url`: 微信公众号文章URL（位置参数或使用--url）
- `--url`: 微信公众号文章URL（可选，与位置参数二选一）
- `--output`: 输出JSON文件名（默认wechat_article.json）

## 如何获取文章URL

1. 在微信中打开公众号文章
2. 点击右上角"..."菜单
3. 选择"复制链接"
4. 或者直接在浏览器中打开文章，复制地址栏的URL

文章URL格式示例：
```
https://mp.weixin.qq.com/s/NrjZYUOVhlF7ZvgDNVY_gQ
```

## 输出格式

JSON文件包含以下信息：

```json
{
  "url": "文章URL",
  "crawl_time": "爬取时间",
  "title": "文章标题",
  "author": "作者名称",
  "account": {
    "name": "公众号名称",
    "id": "公众号ID",
    "avatar": "公众号头像URL"
  },
  "publish_time": "发布时间（格式化）",
  "publish_timestamp": 1234567890,
  "publish_time_text": "发布时间文本",
  "content_html": "文章HTML内容",
  "content_text": "文章纯文本内容",
  "paragraphs": ["段落1", "段落2", ...],
  "images": [
    {
      "index": 1,
      "url": "图片URL",
      "alt": "图片alt文本",
      "title": "图片title",
      "width": "宽度",
      "height": "高度"
    }
  ],
  "image_count": 5,
  "media": {
    "audio": [
      {
        "index": 1,
        "src": "音频URL",
        "title": "音频标题"
      }
    ],
    "video": [
      {
        "index": 1,
        "src": "视频URL",
        "poster": "视频封面",
        "title": "视频标题"
      }
    ],
    "music": []
  },
  "audio_count": 1,
  "video_count": 1,
  "links": [
    {
      "index": 1,
      "text": "链接文本",
      "url": "链接URL"
    }
  ],
  "link_count": 3
}
```

## 提取的内容说明

### 基本信息
- **标题**: 文章标题
- **作者**: 文章作者
- **公众号信息**: 公众号名称、ID、头像
- **发布时间**: 发布时间（多种格式）

### 文字内容
- **content_html**: 完整的HTML内容
- **content_text**: 纯文本内容（去除HTML标签）
- **paragraphs**: 按段落分割的文本数组

### 图片内容
- 所有图片的URL
- 图片的alt和title属性
- 图片尺寸信息（如果有）
- 图片在文章中的顺序

### 多媒体内容
- **音频**: 文章中的音频文件（包括语音消息）
- **视频**: 文章中的视频文件和iframe嵌入
- **音乐**: 音乐播放器（如果有）

### 链接
- 文章中的所有超链接
- 链接文本和URL

## 注意事项

1. **请求频率**: 代码中已添加适当的请求头，模拟真实浏览器访问
2. **反爬虫**: 微信公众号有反爬虫机制，如果遇到访问限制，可以：
   - 增加请求间隔时间
   - 使用代理
   - 检查User-Agent是否正确
3. **URL格式**: 确保提供的是完整的文章URL，格式为 `https://mp.weixin.qq.com/s/xxxxx`
4. **编码问题**: 输出文件使用UTF-8编码，确保中文内容正确显示

## 常见问题

### Q: 提示"获取文章失败"怎么办？
A: 
- 检查URL是否正确
- 确认网络连接正常
- 检查文章是否已被删除或设置为私密
- 尝试在浏览器中打开URL确认可访问

### Q: 某些内容没有提取到？
A: 
- 可能是文章格式特殊，代码会尽可能提取所有内容
- 可以查看日志输出了解提取过程
- 如果发现特定格式无法提取，可以提交issue

### Q: 图片URL无法访问？
A: 
- 微信公众号的图片可能需要特定的Referer才能访问
- 部分图片可能需要登录或授权
- 图片URL在JSON中已保存，可以根据需要使用

### Q: 如何批量爬取多篇文章？
A: 
- 可以编写简单的脚本循环调用爬虫
- 或者修改代码添加批量处理功能

## 示例脚本

批量爬取多篇文章的示例：

```python
import subprocess
import json

urls = [
    "https://mp.weixin.qq.com/s/xxxxx1",
    "https://mp.weixin.qq.com/s/xxxxx2",
    "https://mp.weixin.qq.com/s/xxxxx3",
]

all_articles = []
for i, url in enumerate(urls):
    output_file = f"article_{i+1}.json"
    subprocess.run(["python", "wechat_crawler.py", url, "--output", output_file])
    
    with open(output_file, 'r', encoding='utf-8') as f:
        article = json.load(f)
        all_articles.append(article)

# 保存所有文章
with open("all_articles.json", 'w', encoding='utf-8') as f:
    json.dump(all_articles, f, ensure_ascii=False, indent=2)
```

## 许可证

MIT License
