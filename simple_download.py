#!/usr/bin/env python3
"""
极简版大神图片下载脚本
功能：从attachments.json读取附件列表，下载所有图片到images目录
"""

import json
import os
import sys
import time
from urllib.parse import urljoin

import requests

def download_images_from_attachments(json_file='attachments.json', output_dir='images', cookie=None):
    """
    从JSON文件读取附件列表并下载图片
    
    Args:
        json_file: 附件列表JSON文件路径
        output_dir: 图片输出目录
        cookie: Cookie字符串（可选，如果图片需要认证）
    """
    # 读取JSON文件
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"错误: 文件不存在: {json_file}")
        return False
    except json.JSONDecodeError as e:
        print(f"错误: JSON格式无效: {e}")
        return False
    
    # 获取附件列表
    attachments = data.get('results', [])
    if not attachments:
        print("错误: 附件列表为空")
        return False
    
    print(f"找到 {len(attachments)} 个附件")
    
    # 过滤图片附件
    image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg'}
    image_attachments = []
    
    for att in attachments:
        title = att.get('title', '').lower()
        if any(title.endswith(ext) for ext in image_extensions):
            image_attachments.append(att)
        elif att.get('extensions', {}).get('mediaType', '').startswith('image/'):
            image_attachments.append(att)
    
    if not image_attachments:
        print("错误: 没有找到图片附件")
        return False
    
    print(f"筛选出 {len(image_attachments)} 个图片附件")
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 设置会话
    session = requests.Session()
    if cookie:
        cookie_dict = {}
        for item in cookie.split(';'):
            item = item.strip()
            if '=' in item:
                key, value = item.split('=', 1)
                cookie_dict[key.strip()] = value.strip()
        session.cookies.update(cookie_dict)
        print("已设置Cookie认证")
    
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })
    
    # 下载统计
    success_count = 0
    failed_count = 0
    skipped_count = 0
    
    print(f"开始下载图片到: {output_dir}")
    print("-" * 50)
    
    for i, att in enumerate(image_attachments, 1):
        title = att.get('title', 'unknown')
        download_path = att.get('_links', {}).get('download', '')
        
        if not download_path:
            print(f"[{i}/{len(image_attachments)}] 警告: '{title}' 没有下载链接，跳过")
            failed_count += 1
            continue
        
        # 构建完整URL
        full_url = urljoin('https://dashen.zhuanspirit.com', download_path)
        
        # 处理文件名安全
        safe_filename = title
        illegal_chars = '<>:"/\\|?*'
        for char in illegal_chars:
            safe_filename = safe_filename.replace(char, '_')
        
        filepath = os.path.join(output_dir, safe_filename)
        
        # 检查文件是否已存在
        if os.path.exists(filepath):
            print(f"[{i}/{len(image_attachments)}] 文件已存在，跳过: {safe_filename}")
            skipped_count += 1
            continue
        
        print(f"[{i}/{len(image_attachments)}] 下载: {title}")
        
        try:
            # 下载文件
            response = session.get(full_url, stream=True, timeout=60)
            response.raise_for_status()
            
            # 获取文件大小
            total_size = int(response.headers.get('content-length', 0))
            
            # 写入文件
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
                                sys.stdout.write(f"\r   进度: {percent:.1f}%")
                                sys.stdout.flush()
            
            if total_size > 0:
                sys.stdout.write('\n')
            
            success_count += 1
            
            # 添加延迟，避免服务器压力
            if i < len(image_attachments):
                time.sleep(0.5)
                
        except Exception as e:
            print(f"\n   下载失败: {e}")
            # 删除可能已损坏的部分文件
            if os.path.exists(filepath):
                os.remove(filepath)
            failed_count += 1
    
    print("-" * 50)
    print(f"下载完成!")
    print(f"成功: {success_count}, 失败: {failed_count}, 跳过: {skipped_count}")
    
    return failed_count == 0

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='极简版大神图片下载脚本')
    parser.add_argument('--json-file', default='attachments.json', 
                       help='附件列表JSON文件路径（默认: attachments.json）')
    parser.add_argument('--output-dir', default='images', 
                       help='图片输出目录（默认: images）')
    parser.add_argument('--cookie', help='Cookie字符串（如果需要认证）')
    
    args = parser.parse_args()
    
    print("大神平台图片下载脚本")
    print("=" * 50)
    
    success = download_images_from_attachments(
        json_file=args.json_file,
        output_dir=args.output_dir,
        cookie=args.cookie
    )
    
    if success:
        print("所有图片下载成功!")
        sys.exit(0)
    else:
        print("部分图片下载失败，请检查错误信息")
        sys.exit(1)

if __name__ == '__main__':
    main()