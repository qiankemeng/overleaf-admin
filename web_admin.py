#!/usr/bin/env python3
"""
Overleaf CE Web Admin Interface
基于 Flask 的 Web 管理界面
"""

import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from overleaf_admin import OverleafAdmin
import subprocess

app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24)

# 初始化管理工具
admin = OverleafAdmin()


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取系统统计信息"""
    try:
        stats = {
            'users_total': admin.db.users.count_documents({}),
            'users_admin': admin.db.users.count_documents({'isAdmin': True}),
            'projects_total': admin.db.projects.count_documents({}),
            'db_stats': admin.db.command('dbStats')
        }

        return jsonify({
            'success': True,
            'data': {
                'users_total': stats['users_total'],
                'users_admin': stats['users_admin'],
                'projects_total': stats['projects_total'],
                'db_size_mb': round(stats['db_stats']['dataSize'] / 1024 / 1024, 2),
                'index_size_mb': round(stats['db_stats']['indexSize'] / 1024 / 1024, 2),
                'collections': stats['db_stats']['collections']
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/users', methods=['GET'])
def list_users():
    """列出所有用户"""
    try:
        admin_only = request.args.get('admin_only', 'false').lower() == 'true'
        limit = int(request.args.get('limit', 100))

        query = {'isAdmin': True} if admin_only else {}
        users = list(admin.db.users.find(query, {
            'email': 1,
            'isAdmin': 1,
            'first_name': 1,
            'last_name': 1,
            'createdAt': 1
        }).limit(limit))

        # 转换 ObjectId 和日期
        for user in users:
            user['_id'] = str(user['_id'])
            if 'createdAt' in user:
                user['createdAt'] = user['createdAt'].isoformat() if hasattr(user['createdAt'], 'isoformat') else str(user['createdAt'])

        return jsonify({'success': True, 'data': users})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/users', methods=['POST'])
def create_user():
    """创建新用户"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        is_admin = data.get('isAdmin', False)
        first_name = data.get('firstName', '')
        last_name = data.get('lastName', '')

        if not email or not password:
            return jsonify({'success': False, 'error': '邮箱和密码是必填项'}), 400

        success = admin.create_user(email, password, is_admin, first_name, last_name)

        if success:
            return jsonify({'success': True, 'message': f'用户 {email} 创建成功'})
        else:
            return jsonify({'success': False, 'error': '用户已存在'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/users/<email>/admin', methods=['PUT'])
def update_user_admin(email):
    """更新用户管理员状态"""
    try:
        data = request.get_json()
        is_admin = data.get('isAdmin', False)

        success = admin.update_user_admin(email, is_admin)

        if success:
            status = '管理员' if is_admin else '普通用户'
            return jsonify({'success': True, 'message': f'已将 {email} 设置为{status}'})
        else:
            return jsonify({'success': False, 'error': '未找到用户或状态未变更'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/users/<email>/password', methods=['PUT'])
def reset_password(email):
    """重置用户密码"""
    try:
        data = request.get_json()
        new_password = data.get('password')

        if not new_password:
            return jsonify({'success': False, 'error': '密码不能为空'}), 400

        success = admin.reset_password(email, new_password)

        if success:
            return jsonify({'success': True, 'message': f'密码重置成功: {email}'})
        else:
            return jsonify({'success': False, 'error': '未找到用户'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/users/<email>', methods=['DELETE'])
def delete_user(email):
    """删除用户"""
    try:
        result = admin.db.users.delete_one({'email': email})

        if result.deleted_count > 0:
            return jsonify({'success': True, 'message': f'用户 {email} 已删除'})
        else:
            return jsonify({'success': False, 'error': '未找到用户'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/projects', methods=['GET'])
def list_projects():
    """列出项目"""
    try:
        owner_email = request.args.get('owner')
        limit = int(request.args.get('limit', 50))

        query = {}
        if owner_email:
            user = admin.db.users.find_one({'email': owner_email})
            if user:
                query['owner_ref'] = user['_id']

        projects = list(admin.db.projects.find(query, {
            'name': 1,
            'owner_ref': 1,
            'lastUpdated': 1,
            'collaberator_refs': 1
        }).limit(limit))

        # 获取所有者和协作者信息
        for proj in projects:
            proj['_id'] = str(proj['_id'])
            owner = admin.db.users.find_one({'_id': proj['owner_ref']})
            proj['owner_email'] = owner['email'] if owner else 'Unknown'
            proj['owner_ref'] = str(proj['owner_ref'])

            # 获取协作者列表
            collab_refs = proj.get('collaberator_refs', [])
            collaborators = []
            for collab_id in collab_refs:
                collab_user = admin.db.users.find_one({'_id': collab_id})
                if collab_user:
                    collaborators.append(collab_user['email'])
            proj['collaborators'] = collaborators

            # 移除原始的 ObjectId 数组，避免序列化错误
            if 'collaberator_refs' in proj:
                del proj['collaberator_refs']

            if 'lastUpdated' in proj:
                proj['lastUpdated'] = proj['lastUpdated'].isoformat() if hasattr(proj['lastUpdated'], 'isoformat') else str(proj['lastUpdated'])

        return jsonify({'success': True, 'data': projects})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/projects/<project_id>/collaborators', methods=['POST'])
def add_collaborator(project_id):
    """添加项目协作者"""
    try:
        from bson import ObjectId

        data = request.get_json()
        email = data.get('email')

        if not email:
            return jsonify({'success': False, 'error': '请提供用户邮箱'}), 400

        # 查找用户
        user = admin.db.users.find_one({'email': email})
        if not user:
            return jsonify({'success': False, 'error': '用户不存在'}), 404

        # 添加协作者
        result = admin.db.projects.update_one(
            {'_id': ObjectId(project_id)},
            {'$addToSet': {'collaberator_refs': user['_id']}}
        )

        if result.modified_count > 0 or result.matched_count > 0:
            return jsonify({'success': True, 'message': f'已添加 {email} 为协作者'})
        else:
            return jsonify({'success': False, 'error': '项目不存在'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/projects/<project_id>/collaborators/<email>', methods=['DELETE'])
def remove_collaborator(project_id, email):
    """移除项目协作者"""
    try:
        from bson import ObjectId

        # 查找用户
        user = admin.db.users.find_one({'email': email})
        if not user:
            return jsonify({'success': False, 'error': '用户不存在'}), 404

        # 移除协作者
        result = admin.db.projects.update_one(
            {'_id': ObjectId(project_id)},
            {'$pull': {'collaberator_refs': user['_id']}}
        )

        if result.modified_count > 0:
            return jsonify({'success': True, 'message': f'已移除 {email} 的协作权限'})
        else:
            return jsonify({'success': False, 'error': '项目不存在或用户不是协作者'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/backup', methods=['POST'])
def create_backup():
    """创建数据库备份"""
    try:
        result = subprocess.run(
            ['./admin.sh', 'backup'],
            capture_output=True,
            text=True,
            timeout=300
        )

        if result.returncode == 0:
            # 提取备份文件名
            output = result.stdout + result.stderr
            backup_file = None
            for line in output.split('\n'):
                if 'backup完成' in line or 'backups/' in line:
                    import re
                    match = re.search(r'overleaf_backup_\d+_\d+\.tar\.gz', line)
                    if match:
                        backup_file = match.group()
                        break

            return jsonify({
                'success': True,
                'message': '备份创建成功',
                'backup_file': backup_file
            })
        else:
            return jsonify({
                'success': False,
                'error': result.stderr or '备份失败'
            }), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/backups', methods=['GET'])
def list_backups():
    """列出所有备份"""
    try:
        backup_dir = os.getenv('BACKUP_DIR', '/backups')
        backups = []

        if os.path.exists(backup_dir):
            for filename in os.listdir(backup_dir):
                if filename.startswith('overleaf_backup_') and filename.endswith('.tar.gz'):
                    filepath = os.path.join(backup_dir, filename)
                    stat = os.stat(filepath)
                    backups.append({
                        'filename': filename,
                        'size': stat.st_size,
                        'size_mb': round(stat.st_size / 1024 / 1024, 2),
                        'created': datetime.fromtimestamp(stat.st_mtime).isoformat()
                    })

        # 按创建时间倒序排序
        backups.sort(key=lambda x: x['created'], reverse=True)

        return jsonify({'success': True, 'data': backups})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/backups/<filename>', methods=['GET'])
def download_backup(filename):
    """下载备份文件"""
    try:
        backup_dir = os.getenv('BACKUP_DIR', '/backups')
        filepath = os.path.join(backup_dir, filename)

        if not os.path.exists(filepath):
            return jsonify({'success': False, 'error': '备份文件不存在'}), 404

        return send_file(filepath, as_attachment=True)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/cleanup', methods=['POST'])
def cleanup():
    """清理过期数据"""
    try:
        data = request.get_json()
        days = data.get('days', 30)

        admin.cleanup_deleted_projects(days)

        return jsonify({
            'success': True,
            'message': f'已清理 {days} 天前的过期数据'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/optimize', methods=['POST'])
def optimize():
    """优化数据库"""
    try:
        result = subprocess.run(
            ['./admin.sh', 'optimize'],
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode == 0:
            return jsonify({'success': True, 'message': '数据库优化完成'})
        else:
            return jsonify({
                'success': False,
                'error': result.stderr or '优化失败'
            }), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/health')
def health():
    """健康检查"""
    try:
        # 测试数据库连接
        admin.db.command('ping')
        return jsonify({'status': 'healthy', 'mongodb': 'connected'})
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8801, debug=False)
