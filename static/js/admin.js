// Overleaf CE Admin Panel JavaScript

// 显示提示消息
function showAlert(message, type = 'success') {
    const alertsDiv = document.getElementById('alerts');
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show alert-float`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    alertsDiv.appendChild(alert);

    setTimeout(() => {
        alert.remove();
    }, 5000);
}

// 导航菜单切换
document.querySelectorAll('.sidebar .nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        const section = link.getAttribute('data-section');
        showSection(section);

        // 更新活动状态
        document.querySelectorAll('.sidebar .nav-link').forEach(l => l.classList.remove('active'));
        link.classList.add('active');
    });
});

// 显示指定区域
function showSection(sectionId) {
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });
    document.getElementById(sectionId).classList.add('active');

    // 加载对应数据
    if (sectionId === 'dashboard') loadDashboard();
    else if (sectionId === 'users') loadUsers();
    else if (sectionId === 'projects') loadProjects();
    else if (sectionId === 'backup') loadBackups();
}

// 加载仪表盘
async function loadDashboard() {
    try {
        const response = await fetch('/api/stats');
        const result = await response.json();

        if (result.success) {
            const data = result.data;
            document.getElementById('users-total').textContent = data.users_total;
            document.getElementById('users-admin').textContent = data.users_admin;
            document.getElementById('projects-total').textContent = data.projects_total;
            document.getElementById('db-size').textContent = data.db_size_mb + ' MB';

            const systemInfo = document.getElementById('system-info');
            systemInfo.innerHTML = `
                <table class="table table-sm">
                    <tr><td><strong>集合数:</strong></td><td>${data.collections}</td></tr>
                    <tr><td><strong>数据库大小:</strong></td><td>${data.db_size_mb} MB</td></tr>
                    <tr><td><strong>索引大小:</strong></td><td>${data.index_size_mb} MB</td></tr>
                    <tr><td><strong>总用户:</strong></td><td>${data.users_total}</td></tr>
                    <tr><td><strong>总项目:</strong></td><td>${data.projects_total}</td></tr>
                </table>
            `;
        }
    } catch (error) {
        showAlert('加载统计信息失败: ' + error.message, 'danger');
    }
}

// 加载用户列表
async function loadUsers(adminOnly = false) {
    const container = document.getElementById('users-table-container');
    container.innerHTML = '<div class="loading show"><div class="spinner-border text-primary"></div><p>加载中...</p></div>';

    try {
        const response = await fetch(`/api/users?admin_only=${adminOnly}`);
        const result = await response.json();

        if (result.success) {
            const users = result.data;
            let html = '<div class="table-responsive"><table class="table table-hover">';
            html += '<thead><tr><th>邮箱</th><th>姓名</th><th>管理员</th><th>创建时间</th><th>操作</th></tr></thead><tbody>';

            users.forEach(user => {
                const adminBadge = user.isAdmin ? '<span class="badge bg-success">是</span>' : '<span class="badge bg-secondary">否</span>';
                const name = (user.first_name || '') + ' ' + (user.last_name || '');
                const created = user.createdAt ? new Date(user.createdAt).toLocaleDateString('zh-CN') : '-';

                html += `<tr>
                    <td>${user.email}</td>
                    <td>${name.trim() || '-'}</td>
                    <td>${adminBadge}</td>
                    <td>${created}</td>
                    <td>
                        <button class="btn btn-sm btn-warning btn-action" onclick="toggleAdmin('${user.email}', ${!user.isAdmin})" title="切换管理员">
                            <i class="bi bi-shield-${user.isAdmin ? 'slash' : 'check'}"></i>
                        </button>
                        <button class="btn btn-sm btn-info btn-action" onclick="showResetPassword('${user.email}')" title="重置密码">
                            <i class="bi bi-key"></i>
                        </button>
                        <button class="btn btn-sm btn-danger btn-action" onclick="deleteUser('${user.email}')" title="删除用户">
                            <i class="bi bi-trash"></i>
                        </button>
                    </td>
                </tr>`;
            });

            html += '</tbody></table></div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
        }
    } catch (error) {
        container.innerHTML = `<div class="alert alert-danger">加载失败: ${error.message}</div>`;
    }
}

// 创建用户
async function createUser() {
    const email = document.getElementById('user-email').value;
    const password = document.getElementById('user-password').value;
    const firstName = document.getElementById('user-firstname').value;
    const lastName = document.getElementById('user-lastname').value;
    const isAdmin = document.getElementById('user-isadmin').checked;

    if (!email || !password) {
        showAlert('请填写邮箱和密码', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/users', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                email, password, firstName, lastName, isAdmin
            })
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
            bootstrap.Modal.getInstance(document.getElementById('createUserModal')).hide();
            document.getElementById('createUserForm').reset();
            loadUsers();
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('创建失败: ' + error.message, 'danger');
    }
}

// 切换管理员权限
async function toggleAdmin(email, isAdmin) {
    if (!confirm(`确认${isAdmin ? '授予' : '撤销'} ${email} 的管理员权限?`)) return;

    try {
        const response = await fetch(`/api/users/${encodeURIComponent(email)}/admin`, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({isAdmin})
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
            loadUsers();
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('操作失败: ' + error.message, 'danger');
    }
}

// 显示重置密码对话框
function showResetPassword(email) {
    const newPassword = prompt(`为用户 ${email} 设置新密码:`);
    if (newPassword) {
        resetPassword(email, newPassword);
    }
}

// 重置密码
async function resetPassword(email, password) {
    try {
        const response = await fetch(`/api/users/${encodeURIComponent(email)}/password`, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({password})
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('重置失败: ' + error.message, 'danger');
    }
}

// 删除用户
async function deleteUser(email) {
    if (!confirm(`确认删除用户 ${email}？此操作不可恢复！`)) return;

    try {
        const response = await fetch(`/api/users/${encodeURIComponent(email)}`, {
            method: 'DELETE'
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
            loadUsers();
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('删除失败: ' + error.message, 'danger');
    }
}

// 加载项目列表
async function loadProjects() {
    const container = document.getElementById('projects-table-container');
    container.innerHTML = '<div class="loading show"><div class="spinner-border text-primary"></div><p>加载中...</p></div>';

    try {
        const response = await fetch('/api/projects');
        const result = await response.json();

        if (result.success) {
            const projects = result.data;
            let html = '<div class="table-responsive"><table class="table table-hover">';
            html += '<thead><tr><th>项目名称</th><th>所有者</th><th>协作者</th><th>最后更新</th><th>操作</th></tr></thead><tbody>';

            projects.forEach(proj => {
                const updated = proj.lastUpdated ? new Date(proj.lastUpdated).toLocaleString('zh-CN') : '-';
                const collaborators = proj.collaborators && proj.collaborators.length > 0
                    ? proj.collaborators.join(', ')
                    : '<span class="text-muted">无</span>';

                html += `<tr>
                    <td>${proj.name}</td>
                    <td>${proj.owner_email}</td>
                    <td>${collaborators}</td>
                    <td>${updated}</td>
                    <td>
                        <button class="btn btn-sm btn-primary btn-action" onclick="showAddCollaborator('${proj._id}', '${proj.name}')" title="添加协作者">
                            <i class="bi bi-person-plus"></i>
                        </button>
                        ${proj.collaborators && proj.collaborators.length > 0 ?
                            `<button class="btn btn-sm btn-warning btn-action" onclick="showManageCollaborators('${proj._id}', '${proj.name}', ${JSON.stringify(proj.collaborators).replace(/"/g, '&quot;')})" title="管理协作者">
                                <i class="bi bi-people"></i>
                            </button>` : ''}
                    </td>
                </tr>`;
            });

            html += '</tbody></table></div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
        }
    } catch (error) {
        container.innerHTML = `<div class="alert alert-danger">加载失败: ${error.message}</div>`;
    }
}

// 显示添加协作者对话框
function showAddCollaborator(projectId, projectName) {
    const email = prompt(`为项目 "${projectName}" 添加协作者\n\n请输入用户邮箱:`);
    if (email) {
        addCollaborator(projectId, email);
    }
}

// 添加协作者
async function addCollaborator(projectId, email) {
    try {
        const response = await fetch(`/api/projects/${projectId}/collaborators`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email})
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
            loadProjects();
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('添加失败: ' + error.message, 'danger');
    }
}

// 显示管理协作者对话框
function showManageCollaborators(projectId, projectName, collaborators) {
    if (collaborators.length === 0) {
        showAlert('该项目暂无协作者', 'info');
        return;
    }

    const collabList = collaborators.join('\n');
    const email = prompt(`项目 "${projectName}" 的协作者:\n${collabList}\n\n输入要移除的协作者邮箱:`);

    if (email && collaborators.includes(email)) {
        removeCollaborator(projectId, email);
    } else if (email) {
        showAlert('该用户不是此项目的协作者', 'warning');
    }
}

// 移除协作者
async function removeCollaborator(projectId, email) {
    if (!confirm(`确认移除 ${email} 的协作权限？`)) return;

    try {
        const response = await fetch(`/api/projects/${projectId}/collaborators/${encodeURIComponent(email)}`, {
            method: 'DELETE'
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
            loadProjects();
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('移除失败: ' + error.message, 'danger');
    }
}

// 创建备份
async function createBackupNow() {
    if (!confirm('确认创建数据库备份？此操作可能需要几分钟。')) return;

    showAlert('正在创建备份，请稍候...', 'info');

    try {
        const response = await fetch('/api/backup', {method: 'POST'});
        const result = await response.json();

        if (result.success) {
            showAlert(result.message + (result.backup_file ? ': ' + result.backup_file : ''), 'success');
            if (document.getElementById('backup').classList.contains('active')) {
                loadBackups();
            }
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('备份失败: ' + error.message, 'danger');
    }
}

// 加载备份列表
async function loadBackups() {
    const container = document.getElementById('backups-table-container');
    container.innerHTML = '<div class="loading show"><div class="spinner-border text-primary"></div><p>加载中...</p></div>';

    try {
        const response = await fetch('/api/backups');
        const result = await response.json();

        if (result.success) {
            const backups = result.data;

            if (backups.length === 0) {
                container.innerHTML = '<div class="alert alert-info">暂无备份文件</div>';
                return;
            }

            let html = '<div class="table-responsive"><table class="table table-hover">';
            html += '<thead><tr><th>文件名</th><th>大小</th><th>创建时间</th><th>操作</th></tr></thead><tbody>';

            backups.forEach(backup => {
                const created = new Date(backup.created).toLocaleString('zh-CN');
                html += `<tr>
                    <td><code>${backup.filename}</code></td>
                    <td>${backup.size_mb} MB</td>
                    <td>${created}</td>
                    <td>
                        <a href="/api/backups/${backup.filename}" class="btn btn-sm btn-primary btn-action" download>
                            <i class="bi bi-download"></i> 下载
                        </a>
                    </td>
                </tr>`;
            });

            html += '</tbody></table></div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
        }
    } catch (error) {
        container.innerHTML = `<div class="alert alert-danger">加载失败: ${error.message}</div>`;
    }
}

// 优化数据库
async function optimizeDatabase() {
    if (!confirm('确认优化数据库？此操作可能需要几分钟。')) return;

    showAlert('正在优化数据库，请稍候...', 'info');

    try {
        const response = await fetch('/api/optimize', {method: 'POST'});
        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('优化失败: ' + error.message, 'danger');
    }
}

// 清理数据
async function cleanupData() {
    const days = document.getElementById('cleanup-days').value;

    if (!confirm(`确认清理 ${days} 天前的过期数据？`)) return;

    showAlert('正在清理数据，请稍候...', 'info');

    try {
        const response = await fetch('/api/cleanup', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({days: parseInt(days)})
        });

        const result = await response.json();

        if (result.success) {
            showAlert(result.message, 'success');
        } else {
            showAlert(result.error, 'danger');
        }
    } catch (error) {
        showAlert('清理失败: ' + error.message, 'danger');
    }
}

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});
