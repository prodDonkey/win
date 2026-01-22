# 大神（Confluence）文档转本地 Markdown 规范

本文档总结了从“大神”平台（dashen.zhuanspirit.com，基于 Confluence）下载图片并生成本地 Markdown 文件的完整操作流程。遵循此规范，您可以使用任何 AI 模型或手动执行，快速将在线文档转换为可离线浏览的 Markdown 文件。

## 前提条件

1.  **有效的登录 Cookie**：您需要拥有目标页面的访问权限，并获取以下 Cookie 字段：
    - `JSESSIONID`
    - `sso_uid`
    - `sso_code`
    - `sso_company_code`
    - `kid`

    获取方法：在浏览器中登录大神平台，打开开发者工具（F12），进入 **Application/Storage > Cookies**，复制上述字段的值。

2.  **目标页面 ID**：需要转换的 Confluence 页面 ID。通常可以从页面 URL 中获取，例如 `https://dashen.zhuanspirit.com/pages/viewpage.action?pageId=523648189` 中的 `pageId=523648189`。

3.  **原始 Markdown 文件**：已经从页面复制出的 Markdown 内容，保存为 `word.md`（或其他名称）。其中包含类似 `![image](https://dashen.zhuanspirit.com/download/attachments/523648189/image2024-4-17_10-49-28.png)` 的在线图片链接。

## 操作流程

### 步骤 1：获取附件列表

使用以下 `curl` 命令（或等效的 HTTP 客户端）获取页面所有附件的元数据，保存为 `attachments.json`。

```bash
curl -s -H "Cookie: JSESSIONID=<your_jsessionid>; sso_uid=<your_sso_uid>; sso_code=<your_sso_code>; sso_company_code=<your_sso_company_code>; kid=<your_kid>" \
  "https://dashen.zhuanspirit.com/rest/api/content/<page_id>/child/attachment" \
  -o "attachments.json"
```

**重要提示**：
- 在 PowerShell 中，`curl` 是 `Invoke-WebRequest` 的别名，可能不支持 `-s` 等参数。请使用 `curl.exe` 或直接使用 `Invoke-WebRequest`。
- 将 `<...>` 替换为实际值。
- 如果返回 403 错误，请检查 Cookie 是否正确且未过期。

### 步骤 2：批量下载图片

从 `attachments.json` 中提取所有图片附件的下载链接，并批量下载到本地 `images/` 目录。

#### 方法 A：使用脚本（推荐）

创建一个 Python 脚本 `download_images.py`：

```python
import json
import requests
import os

with open('attachments.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

attachments = data.get('results', [])
if not attachments:
    print("未找到附件")
    exit()

os.makedirs('images', exist_ok=True)

cookie = "JSESSIONID=<your_jsessionid>; sso_uid=<your_sso_uid>; sso_code=<your_sso_code>; sso_company_code=<your_sso_company_code>; kid=<your_kid>"
headers = {'Cookie': cookie}

for att in attachments:
    filename = att['title']
    download_url = att['_links']['download']
    full_url = f"https://dashen.zhuanspirit.com{download_url}"
    print(f"下载: {filename}")
    resp = requests.get(full_url, headers=headers)
    with open(f'images/{filename}', 'wb') as f:
        f.write(resp.content)

print("所有图片下载完成")
```

运行脚本前，请安装 `requests` 库：`pip install requests`。

#### 方法 B：手动逐个下载

如果附件数量少，也可手动从 `attachments.json` 中提取每个 `_links.download` 字段，拼接完整 URL 后用下载工具下载。

### 步骤 3：替换 Markdown 中的图片链接

将原始 `word.md` 中的在线图片链接替换为本地相对路径 `images/文件名`。

#### 使用 Python 脚本替换

创建 `replace_links.py`：

```python
import re

with open('word.md', 'r', encoding='utf-8') as f:
    content = f.read()

# 匹配形如 ![image](https://dashen.zhuanspirit.com/download/attachments/523648189/xxx.png) 的链接
pattern = r'!\[(.*?)\]\(https://dashen\.zhuanspirit\.com/download/attachments/\d+/([^)]+)\)'
new_content = re.sub(pattern, r'![\1](images/\2)', content)

with open('word.md', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("图片链接已替换为本地路径")
```

运行脚本即可完成替换。

#### 手动替换

在编辑器中，使用查找替换功能，将 `https://dashen.zhuanspirit.com/download/attachments/523648189/` 全部替换为 `images/`。

### 步骤 4：验证与整理

1.  打开 `word.md`，检查图片是否正常显示。
2.  删除临时文件 `attachments.json`（如需保留元数据可跳过）。
3.  将 `images/` 目录和 `word.md` 一起归档，即可实现离线浏览。

## 高级选项：图床迁移（可选）

如果希望将图片托管到免费公共图床以便在线分享，推荐以下方案：

### 方案 A：GitHub + jsDelivr CDN（最稳定，国内访问快）

1.  将 `images/` 上传到 GitHub 仓库（例如 `username/repo` 的 `images/` 目录）。
2.  将 Markdown 中的图片链接替换为：
    ```
    ![alt](https://cdn.jsdelivr.net/gh/username/repo/images/文件名)
    ```
3.  jsDelivr 提供全球 CDN 加速，中国大陆可直接访问，无需梯子。

### 方案 B：使用其他免费图床（如 SM.MS、Imgur）

注意：许多图床现已要求注册并获取 API Token 才能上传。请根据相应平台的文档操作。

## 给 AI 模型的指令模板

如果您希望使用 AI 模型自动执行此流程，请提供以下清晰指令：

```
请协助我将大神平台的文档转换为本地 Markdown 文件。

前提信息：
- 页面 ID: <page_id>
- Cookie: JSESSIONID=<value>; sso_uid=<value>; sso_code=<value>; sso_company_code=<value>; kid=<value>
- 原始 Markdown 已保存为 word.md（内容包含在线图片链接）

请按顺序执行：
1. 使用上述 Cookie 获取页面附件列表，保存为 attachments.json。
2. 从 attachments.json 解析所有图片附件，下载到本地 images/ 目录。
3. 将 word.md 中的所有在线图片链接（格式为 https://dashen.zhuanspirit.com/download/attachments/<page_id>/xxx.png）替换为本地相对路径 images/xxx.png。
4. 输出处理后的 word.md 文件。

请在每个步骤完成后确认结果。
```

## 注意事项

1.  **Cookie 有效期**：Cookie 可能会过期，如果下载失败请重新获取。
2.  **文件名特殊字符**：附件文件名可能包含空格或特殊字符，请确保脚本能正确处理。
3.  **图片格式**：附件不限于 PNG，也可能是 JPG、GIF 等，脚本应支持所有常见图片格式。
4.  **大文件处理**：如果附件较大，建议使用流式下载或增加超时时间。
5.  **并发限制**：避免对服务器发起过多并发请求，以免被限制。

## 文件结构示例

完成后的项目目录结构：

```
项目目录/
├── word.md                 # 处理后的 Markdown 文件（图片链接已本地化）
├── images/                 # 所有下载的图片
│   ├── image2024-4-17_10-49-28.png
│   ├── image2024-4-17_10-51-42.png
│   └── ...
└── 大神文档转MD规范.md      # 本规范文件
```

---

**最后更新**：2025-01-22  
**基于对话总结**：从大神页面 523648189 成功下载 8 张 PNG 图片并更新 word.md 的完整流程。