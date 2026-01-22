#!/usr/bin/env python3
"""
大神（Confluence）平台图片下载工作流脚本
功能：
1. 从API获取指定页面的附件列表
2. 从已有的attachments.json文件读取附件列表
3. 批量下载图片文件到本地目录
4. 支持断点续传（跳过已下载文件）
5. 显示下载进度和统计信息
"""

import json
import os
import sys
import time
import argparse
from urllib.parse import urljoin
from typing import List, Dict, Optional

import requests

class DashenImageDownloader:
    """大神平台图片下载器"""
    
    def __init__(self, base_url: str = "https://dashen.zhuanspirit.com"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def set_cookie(self, cookie_str: str):
        """设置Cookie用于认证"""
        cookie_dict = {}
        for item in cookie_str.split(';'):
            item = item.strip()
            if '=' in item:
                key, value = item.split('=', 1)
                cookie_dict[key.strip()] = value.strip()
        
        self.session.cookies.update(cookie_dict)
        print(f"已设置 {len(cookie_dict)} 个Cookie字段")
    
    def fetch_attachments_from_api(self, page_id: str) -> List[Dict]:
        """从API获取附件列表"""
        url = f"{self.base_url}/rest/api/content/{page_id}/child/attachment"
        print(f"正在获取附件列表: {url}")
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            attachments = data.get('results', [])
            
            print(f"获取到 {len(attachments)} 个附件")
            return attachments
            
        except requests.exceptions.RequestException as e:
            print(f"API请求失败: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"HTTP状态码: {e.response.status_code}")
                if e.response.status_code == 403:
                    print("错误: Cookie可能已过期或无效，请重新获取")
            return []
    
    def read_attachments_from_file(self, filepath: str) -> List[Dict]:
        """从JSON文件读取附件列表"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            attachments = data.get('results', [])
            print(f"从文件读取到 {len(attachments)} 个附件")
            return attachments
            
        except FileNotFoundError:
            print(f"错误: 文件不存在: {filepath}")
            return []
        except json.JSONDecodeError as e:
            print(f"错误: JSON格式无效: {e}")
            return []
    
    def filter_image_attachments(self, attachments: List[Dict]) -> List[Dict]:
        """过滤出图片附件"""
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg'}
        image_attachments = []
        
        for att in attachments:
            title = att.get('title', '').lower()
            # 检查文件扩展名或MIME类型
            if any(title.endswith(ext) for ext in image_extensions):
                image_attachments.append(att)
            elif att.get('extensions', {}).get('mediaType', '').startswith('image/'):
                image_attachments.append(att)
        
        print(f"筛选出 {len(image_attachments)} 个图片附件")
        return image_attachments
    
    def download_image(self, attachment: Dict, output_dir: str, overwrite: bool = False) -> bool:
        """下载单个图片文件"""
        title = attachment.get('title', 'unknown')
        download_path = attachment.get('_links', {}).get('download', '')
        
        if not download_path:
            print(f"警告: 附件 '{title}' 没有下载链接，跳过")
            return False
        
        # 构建完整URL
        full_url = urljoin(self.base_url, download_path)
        
        # 处理文件名中的非法字符
        safe_filename = self._make_filename_safe(title)
        filepath = os.path.join(output_dir, safe_filename)
        
        # 检查文件是否已存在
        if os.path.exists(filepath) and not overwrite:
            print(f"文件已存在，跳过: {safe_filename}")
            return True
        
        print(f"下载: {title} → {safe_filename}")
        
        try:
            response = self.session.get(full_url, stream=True, timeout=60)
            response.raise_for_status()
            
            # 获取文件大小（如果服务器提供了Content-Length）
            total_size = int(response.headers.get('content-length', 0))
            
            # 下载文件
            with open(filepath, 'wb') as f:
                if total_size == 0:
                    f.write(response.content)
                else:
                    downloaded = 0
                    chunk_size = 8192
                    
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            
                            # 显示进度
                            if total_size > 0:
                                percent = (downloaded / total_size) * 100
                                sys.stdout.write(f"\r  进度: {percent:.1f}% ({downloaded}/{total_size} bytes)")
                                sys.stdout.flush()
            
            if total_size > 0:
                print()  # 换行
            
            # 验证文件大小
            actual_size = os.path.getsize(filepath)
            file_size = attachment.get('extensions', {}).get('fileSize', 0)
            
            if file_size > 0 and actual_size != file_size:
                print(f"警告: 文件大小不匹配，预期: {file_size}, 实际: {actual_size}")
            
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"下载失败: {title}, 错误: {e}")
            # 删除可能已损坏的部分文件
            if os.path.exists(filepath):
                os.remove(filepath)
            return False
    
    def _make_filename_safe(self, filename: str) -> str:
        """使文件名安全（移除非法字符）"""
        # Windows文件系统非法字符
        illegal_chars = '<>:"/\\|?*'
        for char in illegal_chars:
            filename = filename.replace(char, '_')
        
        # 限制文件名长度
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200 - len(ext)] + ext
        
        return filename
    
    def download_all_images(self, attachments: List[Dict], output_dir: str, 
                           overwrite: bool = False, delay: float = 0.5) -> Dict:
        """下载所有图片文件"""
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 过滤图片附件
        image_attachments = self.filter_image_attachments(attachments)
        
        if not image_attachments:
            print("错误: 没有找到图片附件")
            return {'success': 0, 'failed': 0, 'skipped': 0, 'total': 0}
        
        print(f"开始下载 {len(image_attachments)} 个图片文件到: {output_dir}")
        print("-" * 50)
        
        stats = {'success': 0, 'failed': 0, 'skipped': 0, 'total': len(image_attachments)}
        
        for i, attachment in enumerate(image_attachments, 1):
            title = attachment.get('title', 'unknown')
            print(f"[{i}/{stats['total']}] ", end='')
            
            result = self.download_image(attachment, output_dir, overwrite)
            
            if result:
                stats['success'] += 1
            else:
                stats['failed'] += 1
            
            # 添加延迟，避免服务器压力过大
            if i < len(image_attachments) and delay > 0:
                time.sleep(delay)
        
        print("-" * 50)
        print(f"下载完成: 成功 {stats['success']}, 失败 {stats['failed']}, 跳过 {stats['skipped']}")
        
        return stats
    
    def save_attachments_to_file(self, attachments: List[Dict], filepath: str):
        """保存附件列表到JSON文件"""
        data = {
            'results': attachments,
            'timestamp': time.time(),
            'total': len(attachments)
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"附件列表已保存到: {filepath}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='大神（Confluence）平台图片下载工作流',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 从API获取附件列表并下载图片
  python dashen_image_downloader.py --page-id 523648189 \\
    --cookie "JSESSIONID=...; sso_uid=...; sso_code=...; sso_company_code=...; kid=..." \\
    --output-dir images
  
  # 从已有文件读取附件列表并下载图片
  python dashen_image_downloader.py --attachments-file attachments.json \\
    --output-dir images
  
  # 从API获取附件列表并保存到文件，但不下载图片
  python dashen_image_downloader.py --page-id 523648189 \\
    --cookie "..." --save-only --output-file attachments.json
        """
    )
    
    # 输入源选项（互斥）
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument('--page-id', help='大神页面ID')
    source_group.add_argument('--attachments-file', help='已有的附件列表JSON文件路径')
    
    # Cookie选项（当使用--page-id时推荐提供）
    parser.add_argument('--cookie', help='认证Cookie字符串（格式: key1=value1; key2=value2）')
    
    # 输出选项
    parser.add_argument('--output-dir', default='images', help='图片输出目录（默认: images）')
    parser.add_argument('--output-file', default='attachments.json', 
                       help='附件列表保存路径（默认: attachments.json）')
    
    # 行为选项
    parser.add_argument('--overwrite', action='store_true', 
                       help='覆盖已存在的文件（默认: 跳过已存在文件）')
    parser.add_argument('--save-only', action='store_true', 
                       help='仅保存附件列表到文件，不下载图片')
    parser.add_argument('--delay', type=float, default=0.5,
                       help='下载间隔延迟（秒，默认: 0.5）')
    parser.add_argument('--no-image-filter', action='store_true',
                       help='不筛选图片附件，下载所有附件（默认: 仅下载图片）')
    
    args = parser.parse_args()
    
    # 创建下载器实例
    downloader = DashenImageDownloader()
    
    # 获取附件列表
    attachments = []
    
    if args.page_id:
        # 从API获取
        if args.cookie:
            downloader.set_cookie(args.cookie)
        else:
            print("警告: 未提供Cookie，可能无法访问需要认证的页面")
        
        attachments = downloader.fetch_attachments_from_api(args.page_id)
        
        # 保存到文件
        if attachments:
            downloader.save_attachments_to_file(attachments, args.output_file)
    
    elif args.attachments_file:
        # 从文件读取
        attachments = downloader.read_attachments_from_file(args.attachments_file)
    
    if not attachments:
        print("错误: 无法获取附件列表，程序退出")
        sys.exit(1)
    
    # 是否下载图片
    if not args.save_only:
        if args.no_image_filter:
            # 下载所有附件
            image_attachments = attachments
        else:
            # 仅下载图片附件
            image_attachments = downloader.filter_image_attachments(attachments)
        
        if image_attachments:
            stats = downloader.download_all_images(
                image_attachments, 
                args.output_dir, 
                args.overwrite, 
                args.delay
            )
            
            if stats['failed'] > 0:
                print(f"警告: 有 {stats['failed']} 个文件下载失败")
                sys.exit(2)
        else:
            print("错误: 没有找到可下载的文件")
            sys.exit(1)
    
    print("任务完成!")


if __name__ == '__main__':
    main()