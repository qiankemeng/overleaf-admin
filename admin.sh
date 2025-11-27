#!/bin/bash

set -e

# 加载环境变量
if [ -f .env ]; then
    source .env
fi

# 默认配置
MONGO_HOST=${MONGO_HOST:-mongodb}
MONGO_PORT=${MONGO_PORT:-27017}
MONGO_DB=${MONGO_DB:-sharelatex}
BACKUP_DIR=${BACKUP_DIR:-/backups}

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# MongoDB 连接字符串
get_mongo_uri() {
    if [ -n "$MONGO_USER" ] && [ -n "$MONGO_PASSWORD" ]; then
        echo "mongodb://${MONGO_USER}:${MONGO_PASSWORD}@${MONGO_HOST}:${MONGO_PORT}/${MONGO_DB}"
    else
        echo "mongodb://${MONGO_HOST}:${MONGO_PORT}/${MONGO_DB}"
    fi
}

# 备份数据库
backup_database() {
    log_info "开始备份数据库..."

    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="overleaf_backup_${TIMESTAMP}"
    BACKUP_PATH="/tmp/${BACKUP_FILE}"

    mkdir -p "$BACKUP_DIR"

    # 在 mongo 容器中执行备份
    log_info "在 mongo 容器中执行 mongodump..."
    if [ -n "$MONGO_USER" ] && [ -n "$MONGO_PASSWORD" ]; then
        docker exec mongo mongodump \
            --host=localhost --port=27017 \
            --username="$MONGO_USER" --password="$MONGO_PASSWORD" \
            --db="$MONGO_DB" --out="$BACKUP_PATH"
    else
        docker exec mongo mongodump \
            --host=localhost --port=27017 \
            --db="$MONGO_DB" --out="$BACKUP_PATH"
    fi

    # 压缩备份并复制到本地
    log_info "压缩备份文件..."
    docker exec mongo tar -czf "${BACKUP_PATH}.tar.gz" -C /tmp "${BACKUP_FILE}"

    # 将备份文件复制到宿主机
    docker cp mongo:"${BACKUP_PATH}.tar.gz" "${BACKUP_DIR}/${BACKUP_FILE}.tar.gz"

    # 清理 mongo 容器中的临时文件
    docker exec mongo rm -rf "${BACKUP_PATH}" "${BACKUP_PATH}.tar.gz"

    log_info "备份完成: ${BACKUP_DIR}/${BACKUP_FILE}.tar.gz"

    # 清理旧备份
    if [ -n "$BACKUP_RETENTION_DAYS" ]; then
        find "$BACKUP_DIR" -name "overleaf_backup_*.tar.gz" -mtime +${BACKUP_RETENTION_DAYS} -delete
        log_info "已清理 ${BACKUP_RETENTION_DAYS} 天前的旧备份"
    fi
}

# 恢复数据库
restore_database() {
    local backup_file=$1

    if [ -z "$backup_file" ]; then
        log_error "请指定备份文件"
        exit 1
    fi

    if [ ! -f "$backup_file" ]; then
        log_error "备份文件不存在: $backup_file"
        exit 1
    fi

    log_warn "警告: 此操作将覆盖现有数据库，是否继续? (yes/no)"
    read -r confirm

    if [ "$confirm" != "yes" ]; then
        log_info "操作已取消"
        exit 0
    fi

    log_info "开始恢复数据库..."

    RESTORE_TMP="/tmp/restore_$(date +%Y%m%d_%H%M%S)"

    # 将备份文件复制到 mongo 容器
    docker cp "$backup_file" mongo:"${RESTORE_TMP}.tar.gz"

    # 在 mongo 容器中解压
    docker exec mongo mkdir -p "$RESTORE_TMP"
    docker exec mongo tar -xzf "${RESTORE_TMP}.tar.gz" -C "$RESTORE_TMP"

    # 执行恢复
    if [ -n "$MONGO_USER" ] && [ -n "$MONGO_PASSWORD" ]; then
        docker exec mongo mongorestore \
            --host=localhost --port=27017 \
            --username="$MONGO_USER" --password="$MONGO_PASSWORD" \
            --db="$MONGO_DB" --drop "${RESTORE_TMP}/${MONGO_DB}"
    else
        docker exec mongo mongorestore \
            --host=localhost --port=27017 \
            --db="$MONGO_DB" --drop "${RESTORE_TMP}/overleaf_backup_*/${MONGO_DB}"
    fi

    # 清理临时文件
    docker exec mongo rm -rf "$RESTORE_TMP" "${RESTORE_TMP}.tar.gz"

    log_info "数据库恢复完成"
}

# 列出备份
list_backups() {
    log_info "可用备份列表:"
    ls -lh "${BACKUP_DIR}"/overleaf_backup_*.tar.gz 2>/dev/null || log_warn "未找到备份文件"
}

# 列出所有用户
list_users() {
    log_info "用户列表:"
    docker exec mongo mongosh "$MONGO_DB" --quiet --eval "
        db.users.find({}, {email: 1, isAdmin: 1, first_name: 1, last_name: 1}).forEach(function(user) {
            print(user.email + ' | Admin: ' + (user.isAdmin || false) + ' | Name: ' + (user.first_name || '') + ' ' + (user.last_name || ''));
        });
    "
}

# 创建管理员用户
create_admin() {
    local email=$1
    local password=$2

    if [ -z "$email" ]; then
        log_error "请提供邮箱地址"
        exit 1
    fi

    # 如果没有提供密码，生成随机密码
    if [ -z "$password" ]; then
        password=$(openssl rand -base64 12)
        log_info "生成的随机密码: $password"
    fi

    log_info "使用 Python 工具创建管理员用户..."
    python3 overleaf_admin.py users create "$email" --password "$password" --admin
}

# 删除用户
delete_user() {
    local email=$1

    if [ -z "$email" ]; then
        log_error "请提供邮箱地址"
        exit 1
    fi

    log_warn "确认删除用户: $email? (yes/no)"
    read -r confirm

    if [ "$confirm" != "yes" ]; then
        log_info "操作已取消"
        exit 0
    fi

    docker exec mongo mongosh "$MONGO_DB" --quiet --eval "
        var result = db.users.deleteOne({email: '$email'});
        if (result.deletedCount > 0) {
            print('用户已删除');
        } else {
            print('未找到用户');
        }
    "
}

# 列出项目
list_projects() {
    log_info "项目列表:"
    docker exec mongo mongosh "$MONGO_DB" --quiet --eval "
        db.projects.find({}, {name: 1, owner_ref: 1}).limit(20).forEach(function(proj) {
            var owner = db.users.findOne({_id: proj.owner_ref});
            print(proj.name + ' | Owner: ' + (owner ? owner.email : 'Unknown'));
        });
    "
}

# 显示统计信息
show_stats() {
    log_info "系统统计信息:"
    docker exec mongo mongosh "$MONGO_DB" --quiet --eval "
        print('用户总数: ' + db.users.countDocuments({}));
        print('项目总数: ' + db.projects.countDocuments({}));
        print('管理员数: ' + db.users.countDocuments({isAdmin: true}));
        print('');
        print('数据库大小:');
        printjson(db.stats());
    "
}

# 优化数据库
optimize_db() {
    log_info "优化数据库索引..."
    docker exec mongo mongosh "$MONGO_DB" --quiet --eval "
        db.users.reIndex();
        db.projects.reIndex();
        print('索引优化完成');
    "
}

# 清理过期数据
cleanup() {
    log_info "清理过期数据..."

    # 清理已删除的项目（假设有 deletedAt 字段）
    docker exec mongo mongosh "$MONGO_DB" --quiet --eval "
        var thirtyDaysAgo = new Date(Date.now() - 30*24*60*60*1000);
        var result = db.projects.deleteMany({
            deletedAt: {\$lt: thirtyDaysAgo}
        });
        print('清理了 ' + result.deletedCount + ' 个已删除项目');
    "
}

# 显示帮助
show_help() {
    cat << EOF
Overleaf CE Admin Tool

用法: $0 <command> [options]

备份相关:
  backup                    创建完整备份
  restore <file>           从备份恢复
  list-backups             列出所有备份

用户管理:
  list-users               列出所有用户
  create-admin <email>     创建管理员用户
  delete-user <email>      删除用户

项目管理:
  list-projects            列出项目

系统维护:
  cleanup                  清理过期数据
  optimize                 优化数据库索引
  stats                    显示统计信息

帮助:
  help                     显示此帮助信息

EOF
}

# 主函数
main() {
    case "${1:-help}" in
        backup)
            backup_database
            ;;
        restore)
            restore_database "$2"
            ;;
        list-backups)
            list_backups
            ;;
        list-users)
            list_users
            ;;
        create-admin)
            create_admin "$2"
            ;;
        delete-user)
            delete_user "$2"
            ;;
        list-projects)
            list_projects
            ;;
        stats)
            show_stats
            ;;
        optimize)
            optimize_db
            ;;
        cleanup)
            cleanup
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            log_error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
