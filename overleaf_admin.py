#!/usr/bin/env python3
"""
Overleaf CE Admin Tool - Python版本
提供更高级的管理功能
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import pymongo
from pymongo import MongoClient
import bcrypt


class OverleafAdmin:
    def __init__(self):
        self.mongo_host = os.getenv('MONGO_HOST', 'mongodb')
        self.mongo_port = int(os.getenv('MONGO_PORT', '27017'))
        self.mongo_db = os.getenv('MONGO_DB', 'sharelatex')
        self.mongo_user = os.getenv('MONGO_USER')
        self.mongo_password = os.getenv('MONGO_PASSWORD')

        self.client = self._connect()
        self.db = self.client[self.mongo_db]

    def _connect(self) -> MongoClient:
        """连接到 MongoDB"""
        try:
            if self.mongo_user and self.mongo_password:
                uri = f"mongodb://{self.mongo_user}:{self.mongo_password}@{self.mongo_host}:{self.mongo_port}/"
            else:
                uri = f"mongodb://{self.mongo_host}:{self.mongo_port}/"

            client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            # 测试连接
            client.server_info()
            print(f"✓ 成功连接到 MongoDB: {self.mongo_host}:{self.mongo_port}")
            return client
        except Exception as e:
            print(f"✗ 连接 MongoDB 失败: {e}")
            sys.exit(1)

    def list_users(self, admin_only: bool = False, limit: int = 50):
        """列出用户"""
        query = {'isAdmin': True} if admin_only else {}
        users = self.db.users.find(query).limit(limit)

        print(f"\n{'='*80}")
        print(f"{'邮箱':<40} {'管理员':<10} {'姓名':<30}")
        print(f"{'='*80}")

        for user in users:
            email = user.get('email', 'N/A')
            is_admin = '是' if user.get('isAdmin', False) else '否'
            first_name = user.get('first_name', '')
            last_name = user.get('last_name', '')
            name = f"{first_name} {last_name}".strip() or 'N/A'

            print(f"{email:<40} {is_admin:<10} {name:<30}")

        print(f"{'='*80}\n")

    def create_user(self, email: str, password: str, is_admin: bool = False,
                   first_name: str = '', last_name: str = ''):
        """创建用户"""
        # 检查用户是否存在
        if self.db.users.find_one({'email': email}):
            print(f"✗ 用户已存在: {email}")
            return False

        # 哈希密码
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        user_doc = {
            'email': email,
            'hashedPassword': hashed_password.decode('utf-8'),
            'isAdmin': is_admin,
            'first_name': first_name,
            'last_name': last_name,
            'createdAt': datetime.utcnow(),
            'emails': [{'email': email, 'createdAt': datetime.utcnow()}]
        }

        result = self.db.users.insert_one(user_doc)
        print(f"✓ 用户创建成功: {email} (ID: {result.inserted_id})")
        return True

    def update_user_admin(self, email: str, is_admin: bool):
        """更新用户管理员状态"""
        result = self.db.users.update_one(
            {'email': email},
            {'$set': {'isAdmin': is_admin}}
        )

        if result.modified_count > 0:
            status = '管理员' if is_admin else '普通用户'
            print(f"✓ 已将 {email} 设置为{status}")
            return True
        else:
            print(f"✗ 未找到用户或状态未变更: {email}")
            return False

    def reset_password(self, email: str, new_password: str):
        """重置用户密码"""
        hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())

        result = self.db.users.update_one(
            {'email': email},
            {'$set': {'hashedPassword': hashed_password.decode('utf-8')}}
        )

        if result.modified_count > 0:
            print(f"✓ 密码重置成功: {email}")
            return True
        else:
            print(f"✗ 未找到用户: {email}")
            return False

    def list_projects(self, owner_email: Optional[str] = None, limit: int = 50):
        """列出项目"""
        query = {}

        if owner_email:
            user = self.db.users.find_one({'email': owner_email})
            if not user:
                print(f"✗ 未找到用户: {owner_email}")
                return
            query['owner_ref'] = user['_id']

        projects = self.db.projects.find(query).limit(limit)

        print(f"\n{'='*100}")
        print(f"{'项目名称':<40} {'所有者':<35} {'创建时间':<25}")
        print(f"{'='*100}")

        for proj in projects:
            name = proj.get('name', 'Untitled')
            owner_id = proj.get('owner_ref')
            created = proj.get('_id').generation_time.strftime('%Y-%m-%d %H:%M:%S') if proj.get('_id') else 'N/A'

            owner_email = 'Unknown'
            if owner_id:
                owner = self.db.users.find_one({'_id': owner_id})
                if owner:
                    owner_email = owner.get('email', 'Unknown')

            print(f"{name:<40} {owner_email:<35} {created:<25}")

        print(f"{'='*100}\n")

    def get_stats(self):
        """获取统计信息"""
        stats = {
            'users_total': self.db.users.count_documents({}),
            'users_admin': self.db.users.count_documents({'isAdmin': True}),
            'projects_total': self.db.projects.count_documents({}),
            'db_stats': self.db.command('dbStats')
        }

        print(f"\n{'='*60}")
        print("系统统计信息")
        print(f"{'='*60}")
        print(f"用户总数:     {stats['users_total']}")
        print(f"管理员数:     {stats['users_admin']}")
        print(f"项目总数:     {stats['projects_total']}")
        print(f"\n数据库大小:   {stats['db_stats']['dataSize'] / 1024 / 1024:.2f} MB")
        print(f"索引大小:     {stats['db_stats']['indexSize'] / 1024 / 1024:.2f} MB")
        print(f"集合数:       {stats['db_stats']['collections']}")
        print(f"{'='*60}\n")

    def cleanup_deleted_projects(self, days: int = 30):
        """清理已删除的项目"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        result = self.db.projects.delete_many({
            'deletedAt': {'$exists': True, '$lt': cutoff_date}
        })

        print(f"✓ 清理了 {result.deleted_count} 个超过 {days} 天的已删除项目")

    def find_large_projects(self, size_mb: float = 100, limit: int = 20):
        """查找大型项目"""
        print(f"\n查找大于 {size_mb}MB 的项目...\n")

        # 这需要聚合查询，统计每个项目的文件大小
        pipeline = [
            {
                '$lookup': {
                    'from': 'docs',
                    'localField': '_id',
                    'foreignField': 'project_id',
                    'as': 'docs'
                }
            },
            {
                '$project': {
                    'name': 1,
                    'owner_ref': 1,
                    'totalSize': {'$sum': '$docs.size'}
                }
            },
            {
                '$match': {
                    'totalSize': {'$gt': size_mb * 1024 * 1024}
                }
            },
            {'$sort': {'totalSize': -1}},
            {'$limit': limit}
        ]

        results = list(self.db.projects.aggregate(pipeline))

        if not results:
            print("未找到符合条件的项目")
            return

        print(f"{'项目名称':<40} {'所有者':<35} {'大小':<15}")
        print(f"{'='*90}")

        for proj in results:
            name = proj.get('name', 'Untitled')
            owner_id = proj.get('owner_ref')
            size = proj.get('totalSize', 0) / 1024 / 1024

            owner_email = 'Unknown'
            if owner_id:
                owner = self.db.users.find_one({'_id': owner_id})
                if owner:
                    owner_email = owner.get('email', 'Unknown')

            print(f"{name:<40} {owner_email:<35} {size:>10.2f} MB")

        print(f"{'='*90}\n")

    def close(self):
        """关闭数据库连接"""
        self.client.close()


def main():
    parser = argparse.ArgumentParser(description='Overleaf CE Admin Tool')
    subparsers = parser.add_subparsers(dest='command', help='命令')

    # 用户管理
    user_parser = subparsers.add_parser('users', help='用户管理')
    user_subparsers = user_parser.add_subparsers(dest='subcommand')

    list_users_parser = user_subparsers.add_parser('list', help='列出用户')
    list_users_parser.add_argument('--admin-only', action='store_true', help='仅显示管理员')
    list_users_parser.add_argument('--limit', type=int, default=50, help='限制数量')

    create_user_parser = user_subparsers.add_parser('create', help='创建用户')
    create_user_parser.add_argument('email', help='邮箱地址')
    create_user_parser.add_argument('--password', required=True, help='密码')
    create_user_parser.add_argument('--admin', action='store_true', help='设置为管理员')
    create_user_parser.add_argument('--first-name', default='', help='名')
    create_user_parser.add_argument('--last-name', default='', help='姓')

    admin_parser = user_subparsers.add_parser('set-admin', help='设置管理员')
    admin_parser.add_argument('email', help='邮箱地址')
    admin_parser.add_argument('--enable', action='store_true', help='启用管理员权限')
    admin_parser.add_argument('--disable', action='store_true', help='禁用管理员权限')

    reset_password_parser = user_subparsers.add_parser('reset-password', help='重置密码')
    reset_password_parser.add_argument('email', help='邮箱地址')
    reset_password_parser.add_argument('--password', required=True, help='新密码')

    # 项目管理
    project_parser = subparsers.add_parser('projects', help='项目管理')
    project_subparsers = project_parser.add_subparsers(dest='subcommand')

    list_projects_parser = project_subparsers.add_parser('list', help='列出项目')
    list_projects_parser.add_argument('--owner', help='按所有者邮箱筛选')
    list_projects_parser.add_argument('--limit', type=int, default=50, help='限制数量')

    large_projects_parser = project_subparsers.add_parser('large', help='查找大型项目')
    large_projects_parser.add_argument('--size', type=float, default=100, help='最小大小(MB)')
    large_projects_parser.add_argument('--limit', type=int, default=20, help='限制数量')

    # 系统维护
    system_parser = subparsers.add_parser('system', help='系统维护')
    system_subparsers = system_parser.add_subparsers(dest='subcommand')

    system_subparsers.add_parser('stats', help='显示统计信息')

    cleanup_parser = system_subparsers.add_parser('cleanup', help='清理数据')
    cleanup_parser.add_argument('--days', type=int, default=30, help='清理多少天前的数据')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # 创建管理实例
    admin = OverleafAdmin()

    try:
        if args.command == 'users':
            if args.subcommand == 'list':
                admin.list_users(admin_only=args.admin_only, limit=args.limit)
            elif args.subcommand == 'create':
                admin.create_user(args.email, args.password, args.admin,
                                args.first_name, args.last_name)
            elif args.subcommand == 'set-admin':
                if args.enable:
                    admin.update_user_admin(args.email, True)
                elif args.disable:
                    admin.update_user_admin(args.email, False)
                else:
                    print("请指定 --enable 或 --disable")
            elif args.subcommand == 'reset-password':
                admin.reset_password(args.email, args.password)
            else:
                user_parser.print_help()

        elif args.command == 'projects':
            if args.subcommand == 'list':
                admin.list_projects(owner_email=args.owner, limit=args.limit)
            elif args.subcommand == 'large':
                admin.find_large_projects(size_mb=args.size, limit=args.limit)
            else:
                project_parser.print_help()

        elif args.command == 'system':
            if args.subcommand == 'stats':
                admin.get_stats()
            elif args.subcommand == 'cleanup':
                admin.cleanup_deleted_projects(days=args.days)
            else:
                system_parser.print_help()

    finally:
        admin.close()


if __name__ == '__main__':
    main()
