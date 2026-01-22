# 大神文档完整转换流程：从页面获取到图床部署

## 概述
本Prompt提供了一套完整的操作指南，用于将“大神”平台（dashen.zhuanspirit.com，基于Confluence）的页面及其子页面内容转换为Markdown文档，并将所有图片迁移到免费图床（推荐GitHub + jsDelivr CDN）。整个过程分为四个核心阶段：
1. **获取页面结构**：通过MCP工具或REST API获取指定页面及其子页面信息。
2. **内容转换**：将Confluence格式内容转换为Markdown。
3. **图片处理**：下载所有图片附件，并上传到免费图床。
4. **链接更新**：更新Markdown中的图片链接为图床URL。

## 前提条件

### 1. 认证信息
- **有效的登录Cookie**：从浏览器开发者工具（F12 → Application/Storage → Cookies）获取以下字段：
  - `JSESSIONID`
  - `sso_uid`
  - `sso_code`
  - `sso_company_code`
  - `kid`
- **页面ID**：目标Confluence页面的ID（从URL中获取，如`pageId=523648189`）。

### 2. 工具与环境
- **MCP工具**（可选）：如果AI助手支持MCP（Model Context Protocol），可以使用以下工具：
  - `getPageContent`：获取指定pageId的页面内容
  - `get_rest_api_content_search`：根据标题、空间、内容搜索页面
  - `get_rest_api_space`：获取所有空间列表
- **HTTP客户端**：`curl`、`requests`（Python）或`Invoke-WebRequest`（PowerShell）
- **Python环境**：用于运行脚本（需安装`requests`库）

### 3. 图床账户（推荐方案）
- **GitHub账户**：用于存储图片文件
- **GitHub仓库**：创建一个公开仓库（如`username/image-host`）
- **GitHub Token**（可选）：用于API上传（可设置仓库Secrets）

## 完整操作流程

### 阶段一：获取页面内容与结构

#### 方法A：使用MCP工具（推荐，如果AI支持）
```python
# 通过MCP工具获取页面内容
页面ID = "523648189"
页面内容 = mcp_call_tool("dashen", "getPageContent", {"pageId": 页面ID})

# 获取子页面列表（通过搜索parent=当前页面）
搜索条件 = f"parent={页面ID}"
子页面列表 = mcp_call_tool("dashen", "get_rest_api_content_search", {"cql": 搜索条件})
```

#### 方法B：使用REST API（通用）
```bash
# 获取页面内容（可能需要转换为Markdown格式）
curl -s -H "Cookie: JSESSIONID=<value>; sso_uid=<value>; sso_code=<value>; sso_company_code=<value>; kid=<value>" \
  "https://dashen.zhuanspirit.com/rest/api/content/<page_id>?expand=body.view,children.page" \
  -o "page_content.json"

# 获取子页面列表
curl -s -H "Cookie: JSESSIONID=<value>; ..." \
  "https://dashen.zhuanspirit.com/rest/api/content/<page_id>/child/page" \
  -o "child_pages.json"
```

### 阶段二：内容转换为Markdown

#### 步骤1：提取文本内容
从API响应中提取`body.view.value`（HTML格式）或`body.storage.value`（Confluence存储格式）。

#### 步骤2：转换为Markdown
- **简单转换**：使用正则表达式替换基础格式
- **推荐工具**：使用`confluence2md`、`html2text`或`pandoc`进行转换
- **手动处理**：对于简单文档，可直接复制Confluence页面的"查看源代码"或使用浏览器插件

#### 步骤3：保存Markdown文件
```python
import json

with open('page_content.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# 提取HTML内容
html_content = data['body']['view']['value']

# 转换为Markdown（示例使用html2text）
import html2text
h = html2text.HTML2Text()
h.ignore_links = False
markdown_content = h.handle(html_content)

# 保存为文件
with open('page.md', 'w', encoding='utf-8') as f:
    f.write(f"# {data['title']}\n\n")
    f.write(markdown_content)

print(f"已保存: page.md")
```

### 阶段三：下载图片附件

#### 步骤1：获取附件列表
```bash
curl -s -H "Cookie: JSESSIONID=<value>; ..." \
  "https://dashen.zhuanspirit.com/rest/api/content/<page_id>/child/attachment" \
  -o "attachments.json"
```

#### 步骤2：批量下载图片
创建`download_images.py`：
```python
import json
import requests
import os

with open('attachments.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

attachments = data.get('results', [])
os.makedirs('images', exist_ok=True)

cookie = "JSESSIONID=<value>; sso_uid=<value>; sso_code=<value>; sso_company_code=<value>; kid=<value>"
headers = {'Cookie': cookie}

for att in attachments:
    filename = att['title']
    if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp')):
        download_url = att['_links']['download']
        full_url = f"https://dashen.zhuanspirit.com{download_url}"
        print(f"下载: {filename}")
        resp = requests.get(full_url, headers=headers)
        with open(f'images/{filename}', 'wb') as f:
            f.write(resp.content)

print(f"下载完成，共 {len(attachments)} 个图片文件")
```

### 阶段四：图片上传到图床（GitHub + jsDelivr）

#### 方案A：手动上传（简单）
1. 将`images/`文件夹上传到GitHub仓库的`images/`目录
2. 获取图片URL格式：`https://cdn.jsdelivr.net/gh/<username>/<repo>/images/<filename>`

#### 方案B：使用GitHub API自动上传（推荐）
创建`upload_to_github.py`：
```python
import os
import base64
import requests

# 配置信息
GITHUB_TOKEN = "your_github_token"
REPO_OWNER = "your_username"
REPO_NAME = "your_repo"
BRANCH = "main"
IMAGE_DIR = "images"

def upload_file_to_github(filepath, content):
    """上传文件到GitHub仓库"""
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/contents/{IMAGE_DIR}/{os.path.basename(filepath)}"
    
    # 检查文件是否已存在
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    # 读取文件内容并Base64编码
    with open(filepath, 'rb') as f:
        content = base64.b64encode(f.read()).decode('utf-8')
    
    data = {
        "message": f"Upload image: {os.path.basename(filepath)}",
        "content": content,
        "branch": BRANCH
    }
    
    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        print(f"✓ 上传成功: {os.path.basename(filepath)}")
        return f"https://cdn.jsdelivr.net/gh/{REPO_OWNER}/{REPO_NAME}/{IMAGE_DIR}/{os.path.basename(filepath)}"
    else:
        print(f"✗ 上传失败: {response.text}")
        return None

# 上传所有图片
image_urls = {}
for filename in os.listdir('images'):
    if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
        filepath = os.path.join('images', filename)
        cdn_url = upload_file_to_github(filepath)
        if cdn_url:
            image_urls[filename] = cdn_url

print(f"上传完成，共 {len(image_urls)} 张图片")
```

### 阶段五：更新Markdown图片链接

#### 步骤1：替换链接
创建`update_markdown_links.py`：
```python
import re
import os

# 读取Markdown文件
with open('page.md', 'r', encoding='utf-8') as f:
    content = f.read()

# 方案A：替换为本地路径（离线使用）
# content = re.sub(r'!\[(.*?)\]\(https://dashen\.zhuanspirit\.com/download/attachments/\d+/([^)]+)\)', 
#                  r'![\1](images/\2)', content)

# 方案B：替换为GitHub+jsDelivr CDN链接
cdn_base = "https://cdn.jsdelivr.net/gh/<username>/<repo>/images/"
content = re.sub(r'!\[(.*?)\]\(https://dashen\.zhuanspirit\.com/download/attachments/\d+/([^)]+)\)',
                 lambda m: f'![{m.group(1)}]({cdn_base}{m.group(2)})', content)

# 保存更新后的文件
with open('page_final.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Markdown图片链接已更新")
```

#### 步骤2：验证结果
打开`page_final.md`，检查：
1. 所有图片是否正常显示
2. 格式是否保持正确
3. 链接是否全部更新

## 给AI助手的完整指令模板

```
请协助我完成大神平台文档的完整转换流程。

### 任务描述
将指定大神页面（及其子页面）转换为Markdown文档，并将所有图片迁移到免费图床。

### 提供信息
- **页面ID**: <page_id>
- **Cookie**: JSESSIONID=<value>; sso_uid=<value>; sso_code=<value>; sso_company_code=<value>; kid=<value>
- **图床方案**: GitHub + jsDelivr CDN（或其他指定方案）
- **GitHub信息**（如适用）:
  - 用户名: <github_username>
  - 仓库名: <repo_name>
  - Token: <github_token>（可选）

### 执行步骤
请按顺序执行以下操作：

1. **获取页面内容**
   - 使用MCP工具`getPageContent`或REST API获取页面完整内容
   - 获取子页面列表（如有）
   - 保存原始数据为JSON文件

2. **转换为Markdown**
   - 从API响应中提取HTML/Confluence格式内容
   - 转换为Markdown格式（使用html2text或类似工具）
   - 保存为`page.md`文件

3. **下载图片附件**
   - 获取附件列表（`/rest/api/content/<page_id>/child/attachment`）
   - 批量下载所有图片文件到本地`images/`目录
   - 记录下载结果

4. **上传到图床**
   - 将`images/`目录中的图片上传到GitHub仓库
   - 生成jsDelivr CDN链接
   - 保存图片URL映射表

5. **更新Markdown链接**
   - 将`page.md`中的在线图片链接替换为CDN链接
   - 保存最终文件为`page_final.md`
   - 验证图片显示正常

6. **清理与归档**
   - 删除临时文件（如JSON文件）
   - 整理最终输出文件

### 输出要求
- 处理后的`page_final.md`文件
- 图片URL映射表（如`image_urls.json`）
- 操作日志摘要

请在每个步骤完成后确认结果，如有问题及时反馈。
```

## 注意事项与最佳实践

### 1. 错误处理
- **Cookie过期**：如果下载失败（403错误），请重新获取Cookie
- **API限流**：添加适当的延迟，避免请求过快
- **网络超时**：设置合理的超时时间（建议30-60秒）

### 2. 文件管理
- **备份原始数据**：保留API响应JSON文件，便于调试
- **版本控制**：对Markdown文件使用Git进行版本管理
- **清理临时文件**：处理后删除不必要的中间文件

### 3. 性能优化
- **并发下载**：对于大量图片，可使用多线程下载（但注意服务器压力）
- **增量更新**：如果重复处理同一页面，可跳过已下载的图片
- **缓存机制**：缓存API响应，减少重复请求

### 4. 质量控制
- **图片格式验证**：确保下载的图片文件完整可读
- **链接有效性**：测试所有CDN链接可访问
- **格式兼容性**：确保Markdown在常用查看器中正常渲染

## 常见问题解答

### Q1: 如果页面内容不是HTML格式怎么办？
A: Confluence API可能返回`body.storage`格式（Confluence自有格式）。可使用`confluence2md`库或请求`?expand=body.view`获取HTML视图。

### Q2: 图片上传到GitHub有大小限制吗？
A: GitHub对单个文件有100MB限制，对仓库总大小有推荐限制。对于图片，通常不会超过此限制。

### Q3: jsDelivr在中国可以访问吗？
A: 可以。jsDelivr在中国有镜像节点，访问速度较快，无需梯子。

### Q4: 如何处理子页面的嵌套结构？
A: 建议递归处理子页面，为每个子页面创建单独的Markdown文件，并在父页面中添加索引链接。

### Q5: 自动化脚本的安全性如何保障？
A: 不要将敏感信息（如Cookie、Token）硬编码在脚本中。使用环境变量或配置文件，并将这些文件添加到`.gitignore`。

---

**最后更新**: 2025-01-22  
**基于对话总结**: 从页面获取、内容转换、图片下载到图床部署的完整流程。  
**适用场景**: 文档迁移、知识库备份、内容发布到静态网站等。