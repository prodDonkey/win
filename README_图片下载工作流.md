# 大神平台图片下载工作流

本工作流提供了一套完整的Python脚本，用于从"大神"平台（dashen.zhuanspirit.com，基于Confluence）下载页面中的图片附件，并支持上传到图床。

## 文件说明

### 核心脚本
- **`dashen_image_downloader.py`**：主下载脚本，支持从API获取附件列表或从现有JSON文件读取，并批量下载图片。

### 辅助文件
- **`attachments.json`**：已获取的附件列表（包含8个PNG图片的元数据）。
- **`images/`**：已下载的图片目录（包含8个PNG文件）。

### 配置与说明
- **`大神文档完整转换Prompt.md`**：完整的操作流程文档。
- **`给AI的大神文档转换指令.md`**：简洁的AI指令模板。
- **`大神文档转MD规范.md`**：基础操作规范。

## 快速开始

### 前提条件
1. **Python 3.6+** 环境
2. 安装依赖：`pip install requests`

### 安装依赖
```bash
pip install requests
```

### 使用方法

#### 方式一：从现有attachments.json下载图片（推荐）
如果您已经有`attachments.json`文件：
```bash
python dashen_image_downloader.py --attachments-file attachments.json --output-dir images
```

#### 方式二：从API获取附件列表并下载图片
如果您需要从大神平台直接获取：
```bash
python dashen_image_downloader.py --page-id 523648189 \
  --cookie "JSESSIONID=7D97BAB042A37F415E365FD498005977; sso_uid=619736275; sso_code=btsv3xZ_b5uf-VgdM8pkYBumr51lIPGah05meqkli1E; sso_company_code=0; kid=1810528196366438401" \
  --output-dir images
```

#### 方式三：仅获取附件列表（不下载图片）
```bash
python dashen_image_downloader.py --page-id 523648189 \
  --cookie "..." --save-only --output-file attachments.json
```

## 命令行参数详解

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--page-id` | 大神页面ID | - |
| `--attachments-file` | 已有的附件列表JSON文件路径 | - |
| `--cookie` | 认证Cookie字符串 | - |
| `--output-dir` | 图片输出目录 | `images` |
| `--output-file` | 附件列表保存路径 | `attachments.json` |
| `--overwrite` | 覆盖已存在的文件 | `False` |
| `--save-only` | 仅保存附件列表，不下载图片 | `False` |
| `--delay` | 下载间隔延迟（秒） | `0.5` |
| `--no-image-filter` | 下载所有附件（不限于图片） | `False` |

## 工作流程示例

### 完整工作流：从页面获取到图片下载
```bash
# 1. 获取附件列表并保存
python dashen_image_downloader.py --page-id 523648189 --cookie "..." --save-only

# 2. 下载图片到本地
python dashen_image_downloader.py --attachments-file attachments.json --output-dir images

# 3. 检查下载结果
ls -la images/
```

### 断点续传（跳过已下载文件）
```bash
# 默认行为：跳过已存在的文件
python dashen_image_downloader.py --attachments-file attachments.json --output-dir images

# 强制重新下载（覆盖）
python dashen_image_downloader.py --attachments-file attachments.json --output-dir images --overwrite
```

## 高级功能

### 1. 自定义输出目录
```bash
python dashen_image_downloader.py --attachments-file attachments.json --output-dir my_images
```

### 2. 调整下载速度
```bash
# 快速下载（无延迟）
python dashen_image_downloader.py --attachments-file attachments.json --delay 0

# 慢速下载（避免服务器压力）
python dashen_image_downloader.py --attachments-file attachments.json --delay 1.0
```

### 3. 下载所有类型附件
```bash
python dashen_image_downloader.py --attachments-file attachments.json --no-image-filter
```

## 错误处理

### 常见错误及解决方案

1. **Cookie过期（403错误）**
   ```
   错误: Cookie可能已过期或无效，请重新获取
   ```
   **解决方案**：重新登录大神平台，从浏览器开发者工具复制最新的Cookie。

2. **网络连接超时**
   ```
   下载失败: 连接超时
   ```
   **解决方案**：
   - 检查网络连接
   - 增加超时时间（修改脚本中的`timeout`参数）
   - 使用代理（在脚本中配置）

3. **文件已存在**
   ```
   文件已存在，跳过: image2024-4-17_10-49-28.png
   ```
   **解决方案**：
   - 使用`--overwrite`参数强制覆盖
   - 手动删除已存在的文件

4. **Python依赖错误**
   ```
   ModuleNotFoundError: No module named 'requests'
   ```
   **解决方案**：运行`pip install requests`

## 后续步骤：图床部署

### 方案推荐：GitHub + jsDelivr CDN
1. **上传到GitHub**：将`images/`目录上传到GitHub仓库
2. **生成CDN链接**：格式：`https://cdn.jsdelivr.net/gh/用户名/仓库名/images/文件名`
3. **更新Markdown**：替换`word.md`中的图片链接为CDN链接

### 自动化脚本（待实现）
计划创建`upload_to_github.py`脚本，实现：
- 自动上传图片到GitHub仓库
- 生成CDN链接映射表
- 批量更新Markdown文件中的链接

## 注意事项

1. **Cookie安全**：不要将Cookie提交到版本控制系统
2. **文件大小**：大神平台附件可能有大小限制，大文件下载需注意
3. **服务器压力**：适当设置下载延迟，避免对服务器造成过大压力
4. **错误重试**：脚本支持部分错误重试，但网络故障时可能需要手动重试

## 更新日志

- **2025-01-22**：创建完整工作流脚本，支持API获取和文件读取两种方式
- **2025-01-22**：添加断点续传、进度显示、错误处理功能
- **2025-01-22**：优化文件名安全处理，支持特殊字符转义

## 技术支持

如遇到问题，请检查：
1. Python版本是否为3.6+
2. `requests`库是否已安装
3. Cookie是否有效且未过期
4. 网络连接是否正常

如需进一步帮助，请提供：
- 错误信息截图
- 使用的命令
- Python版本信息