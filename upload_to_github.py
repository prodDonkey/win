#!/usr/bin/env python3
"""
GitHub图床上传脚本（示例框架）
功能：将本地图片上传到GitHub仓库，生成jsDelivr CDN链接
注意：需要GitHub Token和仓库权限
"""

import os
import base64
import json
import argparse
from typing import Dict, List

import requests

class GitHubImageUploader:
    """GitHub图片上传器"""
    
    def __init__(self, token: str, owner: str, repo: str, branch: str = "main"):
        """
        初始化上传器
        
        Args:
            token: GitHub Personal Access Token
            owner: 仓库所有者（用户名或组织名）
            repo: 仓库名称
            branch: 目标分支（默认: main）
        """
        self.token = token
        self.owner = owner
        self.repo = repo
        self.branch = branch
        
        self.base_url = f"https://api.github.com/repos/{owner}/{repo}"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json"
        }
        
    def check_repo_access(self) -> bool:
        """检查仓库访问权限"""
        try:
            response = requests.get(f"{self.base_url}", headers=self.headers, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"检查仓库访问失败: {e}")
            return False
    
    def upload_image(self, local_path: str, remote_path: str, commit_message: str = None) -> str:
        """
        上传单个图片到GitHub
        
        Args:
            local_path: 本地图片文件路径
            remote_path: 远程路径（相对于仓库根目录）
            commit_message: 提交信息
            
        Returns:
            CDN链接（如果成功），否则返回None
        """
        if not os.path.exists(local_path):
            print(f"错误: 文件不存在: {local_path}")
            return None
        
        filename = os.path.basename(local_path)
        if not commit_message:
            commit_message = f"Upload image: {filename}"
        
        # 读取文件内容并Base64编码
        try:
            with open(local_path, 'rb') as f:
                content = base64.b64encode(f.read()).decode('utf-8')
        except Exception as e:
            print(f"读取文件失败: {local_path}, 错误: {e}")
            return None
        
        # 构建API请求数据
        data = {
            "message": commit_message,
            "content": content,
            "branch": self.branch
        }
        
        # 检查文件是否已存在（获取SHA）
        check_url = f"{self.base_url}/contents/{remote_path}"
        try:
            check_resp = requests.get(check_url, headers=self.headers, timeout=10)
            if check_resp.status_code == 200:
                # 文件已存在，需要SHA来更新
                existing_data = check_resp.json()
                data["sha"] = existing_data["sha"]
                print(f"文件已存在，将更新: {remote_path}")
        except Exception:
            # 文件不存在，正常上传
            pass
        
        # 上传文件
        try:
            response = requests.put(check_url, headers=self.headers, json=data, timeout=30)
            
            if response.status_code in [200, 201]:
                print(f"✓ 上传成功: {filename}")
                
                # 生成jsDelivr CDN链接
                cdn_url = f"https://cdn.jsdelivr.net/gh/{self.owner}/{self.repo}/{remote_path}"
                return cdn_url
            else:
                print(f"✗ 上传失败: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"上传请求失败: {e}")
            return None
    
    def upload_directory(self, local_dir: str, remote_dir: str = "images") -> Dict[str, str]:
        """
        上传整个目录到GitHub
        
        Args:
            local_dir: 本地目录路径
            remote_dir: 远程目录路径（相对于仓库根目录）
            
        Returns:
            图片文件名到CDN链接的映射字典
        """
        if not os.path.exists(local_dir):
            print(f"错误: 目录不存在: {local_dir}")
            return {}
        
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg'}
        image_files = []
        
        # 扫描目录中的图片文件
        for filename in os.listdir(local_dir):
            filepath = os.path.join(local_dir, filename)
            if os.path.isfile(filepath):
                ext = os.path.splitext(filename)[1].lower()
                if ext in image_extensions:
                    image_files.append((filename, filepath))
        
        if not image_files:
            print(f"错误: 目录中没有图片文件: {local_dir}")
            return {}
        
        print(f"找到 {len(image_files)} 个图片文件")
        print("开始上传到GitHub...")
        
        url_mapping = {}
        success_count = 0
        failed_count = 0
        
        for i, (filename, filepath) in enumerate(image_files, 1):
            remote_path = f"{remote_dir}/{filename}"
            print(f"[{i}/{len(image_files)}] 上传: {filename}")
            
            cdn_url = self.upload_image(filepath, remote_path)
            
            if cdn_url:
                url_mapping[filename] = cdn_url
                success_count += 1
            else:
                failed_count += 1
        
        print("-" * 50)
        print(f"上传完成: 成功 {success_count}, 失败 {failed_count}")
        
        return url_mapping
    
    def save_url_mapping(self, url_mapping: Dict[str, str], output_file: str = "image_urls.json"):
        """保存URL映射到JSON文件"""
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(url_mapping, f, ensure_ascii=False, indent=2)
        
        print(f"URL映射已保存到: {output_file}")
    
    def update_markdown_links(self, markdown_file: str, url_mapping: Dict[str, str], output_file: str = None):
        """
        更新Markdown文件中的图片链接
        
        Args:
            markdown_file: 原始Markdown文件路径
            url_mapping: 图片文件名到CDN链接的映射
            output_file: 输出文件路径（默认: 覆盖原文件）
        """
        if not os.path.exists(markdown_file):
            print(f"错误: Markdown文件不存在: {markdown_file}")
            return False
        
        if output_file is None:
            output_file = markdown_file
        
        try:
            with open(markdown_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 替换图片链接
            updated_count = 0
            for filename, cdn_url in url_mapping.items():
                # 匹配常见的图片链接格式
                patterns = [
                    f'!\\[.*?\\]\\(.*?{filename}.*?\\)',  # 包含文件名的链接
                    f'!\\[.*?\\]\\(.*?/{filename}.*?\\)', # 包含路径的文件名
                ]
                
                for pattern in patterns:
                    import re
                    # 这里需要实现具体的替换逻辑
                    # 由于链接格式可能多样，这里只提供框架
                    pass
            
            # 保存更新后的内容
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"Markdown链接已更新: {updated_count} 个链接")
            return True
            
        except Exception as e:
            print(f"更新Markdown文件失败: {e}")
            return False


def main():
    """主函数（示例）"""
    parser = argparse.ArgumentParser(description='GitHub图床上传脚本（示例）')
    parser.add_argument('--token', required=True, help='GitHub Personal Access Token')
    parser.add_argument('--owner', required=True, help='仓库所有者（用户名）')
    parser.add_argument('--repo', required=True, help='仓库名称')
    parser.add_argument('--images-dir', default='images', help='本地图片目录路径')
    parser.add_argument('--remote-dir', default='images', help='远程目录路径（相对于仓库根目录）')
    parser.add_argument('--branch', default='main', help='GitHub分支（默认: main）')
    
    args = parser.parse_args()
    
    print("GitHub图床上传脚本")
    print("=" * 50)
    
    # 初始化上传器
    uploader = GitHubImageUploader(
        token=args.token,
        owner=args.owner,
        repo=args.repo,
        branch=args.branch
    )
    
    # 检查访问权限
    print("检查仓库访问权限...")
    if not uploader.check_repo_access():
        print("错误: 无法访问GitHub仓库，请检查Token和仓库信息")
        return
    
    print("✓ 仓库访问正常")
    
    # 上传图片目录
    print(f"上传目录: {args.images_dir}")
    url_mapping = uploader.upload_directory(args.images_dir, args.remote_dir)
    
    if url_mapping:
        # 保存URL映射
        uploader.save_url_mapping(url_mapping, "image_urls.json")
        
        print("\n生成的CDN链接示例:")
        for filename, url in list(url_mapping.items())[:3]:  # 显示前3个
            print(f"  {filename}: {url}")
        
        if len(url_mapping) > 3:
            print(f"  ... 还有 {len(url_mapping) - 3} 个链接")
        
        print("\nMarkdown中使用示例:")
        print(f"  ![图片描述]({list(url_mapping.values())[0]})")
    else:
        print("错误: 没有成功上传任何图片")


if __name__ == '__main__':
    main()