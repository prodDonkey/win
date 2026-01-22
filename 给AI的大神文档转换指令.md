# 大神文档转换指令（简洁版）

请按以下步骤执行大神平台文档转换任务：

## 提供信息
- **页面ID**: [填入目标页面ID，如523648189]
- **Cookie**: JSESSIONID=[值]; sso_uid=[值]; sso_code=[值]; sso_company_code=[值]; kid=[值]
- **图床方案**: GitHub + jsDelivr CDN（默认推荐）

## 执行步骤

### 1. 获取页面内容
- 使用MCP工具`getPageContent`获取页面完整内容
- 获取子页面列表（通过`get_rest_api_content_search`或`/rest/api/content/<page_id>/child/page`）
- 保存原始数据为JSON文件

### 2. 转换为Markdown
- 提取`body.view.value`（HTML格式）
- 使用`html2text`转换为Markdown
- 保存为`page.md`，包含页面标题和内容

### 3. 下载图片附件
- 获取附件列表：`/rest/api/content/<page_id>/child/attachment`
- 批量下载所有图片到`images/`目录
- 记录下载结果

### 4. 上传到GitHub图床
- 将`images/`目录上传到GitHub仓库（如`username/repo`的`images/`目录）
- 生成jsDelivr CDN链接：`https://cdn.jsdelivr.net/gh/username/repo/images/文件名`

### 5. 更新Markdown链接
- 将`page.md`中的在线图片链接（格式：`![...](https://dashen.zhuanspirit.com/download/attachments/.../xxx.png)`）
- 替换为CDN链接：`![...](https://cdn.jsdelivr.net/gh/username/repo/images/xxx.png)`
- 保存为`page_final.md`

### 6. 输出文件
- `page_final.md`：处理后的Markdown文档
- `image_urls.json`：图片URL映射表（可选）
- 操作摘要日志

## 关键命令示例

```bash
# 获取附件列表
curl -s -H "Cookie: JSESSIONID=...; ..." \
  "https://dashen.zhuanspirit.com/rest/api/content/523648189/child/attachment" \
  -o attachments.json
```

```python
# 下载图片（Python脚本）
import requests
headers = {'Cookie': 'JSESSIONID=...; ...'}
# ... 下载逻辑
```

## 注意事项
1. 如果Cookie过期（403错误），需要重新获取
2. PowerShell中使用`curl.exe`而非`curl`别名
3. 图片文件名可能包含空格，需正确处理
4. GitHub上传需有相应权限（公开仓库）

---

**提示**：将上述`[ ]`中的内容替换为实际值后，可直接将此指令发送给AI助手执行。