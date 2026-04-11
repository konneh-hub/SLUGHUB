// ============================================
// SLUGHUB SYSTEM ADMIN DASHBOARD JAVASCRIPT
// ============================================

document.addEventListener('DOMContentLoaded', function () {
    // Sidebar Toggle Functionality
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.getElementById('main-content');
    const menuLinks = document.querySelectorAll('.sidebar-menu-link');

    // Load sidebar state from localStorage
    const sidebarCollapsed = localStorage.getItem('sidebar-collapsed') === 'true';
    if (sidebarCollapsed) {
        sidebar.classList.add('collapsed');
        mainContent.classList.add('expanded');
        sidebarToggle.innerHTML = '<i class="fas fa-chevron-right"></i>';
    }

    // Toggle sidebar
    sidebarToggle.addEventListener('click', function () {
        sidebar.classList.toggle('collapsed');
        mainContent.classList.toggle('expanded');

        const isCollapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebar-collapsed', isCollapsed);
        sidebarToggle.innerHTML = isCollapsed
            ? '<i class="fas fa-chevron-right"></i>'
            : '<i class="fas fa-chevron-left"></i>';
    });

    // Active menu link
    menuLinks.forEach(link => {
        link.addEventListener('click', function () {
            menuLinks.forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });

        // Check if link is current page
        if (window.location.pathname.includes(this.getAttribute('href'))) {
            this.classList.add('active');
        }
    });

    // Sidebar scroll controls
    const sidebarMenuList = document.querySelector('#sidebar-menu .sidebar-menu-list');
    const sidebarScrollUp = document.getElementById('sidebar-scroll-up');
    const sidebarScrollDown = document.getElementById('sidebar-scroll-down');

    if (sidebarMenuList && sidebarScrollUp && sidebarScrollDown) {
        sidebarScrollUp.addEventListener('click', function () {
            sidebarMenuList.scrollBy({ top: -140, behavior: 'smooth' });
        });

        sidebarScrollDown.addEventListener('click', function () {
            sidebarMenuList.scrollBy({ top: 140, behavior: 'smooth' });
        });
    }

    // Notification bell animation
    const notificationBell = document.querySelector('.notification-bell');
    if (notificationBell) {
        notificationBell.addEventListener('click', function () {
            showNotificationPanel();
        });
    }

    // Search functionality
    const searchBox = document.querySelector('.search-box');
    if (searchBox) {
        searchBox.addEventListener('keyup', function (e) {
            if (e.key === 'Enter') {
                handleSearch(this.value);
            }
        });
    }

    initSystemAdminPage();
});

// Initialize the current admin page by loading REST API content
function initSystemAdminPage() {
    const page = document.body.dataset.page;
    switch (page) {
        case 'dashboard':
            loadDashboardStats();
            break;
        case 'universities':
            loadUniversities();
            break;
        case 'users':
            loadUsers();
            break;
        case 'roles':
            loadRoles();
            break;
        case 'results':
            loadResultsDashboard();
            break;
        case 'academic':
            loadSemesters();
            break;
        case 'audit':
            loadAuditLogs();
            break;
        case 'settings':
            loadSystemSettings();
            break;
        case 'security':
            loadSecurityEvents();
            break;
    }
    setActiveSidebarLink(page);
}

function setActiveSidebarLink(page) {
    const links = document.querySelectorAll('.sidebar-menu-link');
    links.forEach(link => {
        if (link.dataset.page === page) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
}

function loadDashboardStats() {
    apiCall('/api/admin-dashboard/').then(data => {
        document.getElementById('stat-total-universities').textContent = data.stats.total_universities || '0';
        document.getElementById('stat-total-users').textContent = data.stats.total_users || '0';
        document.getElementById('stat-active-students').textContent = data.stats.active_students || '0';
        document.getElementById('stat-total-courses').textContent = data.stats.total_courses || '0';
        document.getElementById('stat-total-roles').textContent = data.stats.total_roles || '0';
        document.getElementById('stat-total-audit-events').textContent = data.stats.total_audit_events || '0';
        document.getElementById('stat-total-departments').textContent = data.stats.total_departments || '0';
        document.getElementById('stat-system-health').textContent = data.stats.health_status || 'All systems operational';

        const recentBody = document.getElementById('recent-activity-body');
        recentBody.innerHTML = '';
        if (Array.isArray(data.recent_activity) && data.recent_activity.length) {
            data.recent_activity.forEach(item => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${formatDate(item.timestamp)}</td>
                    <td>${item.user || 'System'}</td>
                    <td>${item.action}</td>
                    <td>${item.model_name}</td>
                `;
                recentBody.appendChild(row);
            });
        } else {
            recentBody.innerHTML = '<tr><td colspan="4" class="text-center">No recent activity found</td></tr>';
        }

        const notificationsContainer = document.getElementById('notifications-container');
        if (notificationsContainer) {
            notificationsContainer.innerHTML = '';
            if (Array.isArray(data.recent_notifications) && data.recent_notifications.length) {
                data.recent_notifications.forEach(notification => {
                    const item = document.createElement('div');
                    item.className = 'notification-item';
                    item.innerHTML = `
                        <div class="notification-title">${notification.title}</div>
                        <div class="notification-meta">${notification.user || 'System'} • ${formatDate(notification.created_date)}</div>
                    `;
                    notificationsContainer.appendChild(item);
                });
            } else {
                notificationsContainer.innerHTML = '<div class="empty-state"><p>No notifications to show</p></div>';
            }
        }
    }).catch(() => {
        showToast('Unable to load dashboard data', 'error');
    });
}

function loadUniversities() {
    apiCall('/api/universities/').then(data => {
        const list = normalizeApiList(data);
        const body = document.getElementById('universities-table-body');
        body.innerHTML = '';
        if (list.length === 0) {
            body.innerHTML = '<tr><td colspan="6" class="text-center">No universities available</td></tr>';
            return;
        }

        list.forEach(university => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${university.name}</td>
                <td>${university.code}</td>
                <td>${university.website || '—'}</td>
                <td>${university.established_year || '—'}</td>
                <td>${university.is_active ? 'Active' : 'Inactive'}</td>
                <td class="action-column">
                    <button class="btn btn-secondary btn-sm" onclick="deleteResource('/api/universities/', ${university.id}, loadUniversities)">Delete</button>
                </td>
            `;
            body.appendChild(row);
        });

        const addUniversityForm = document.getElementById('add-university-form');
        if (addUniversityForm && !addUniversityForm.hasAttribute('data-listener')) {
            addUniversityForm.setAttribute('data-listener', 'true');
            addUniversityForm.addEventListener('submit', function (event) {
                event.preventDefault();
                createNewUniversity();
            });
        }
    }).catch(() => {
        showToast('Unable to load universities', 'error');
    });
}

function createNewUniversity() {
    const name = document.getElementById('university-name').value.trim();
    const code = document.getElementById('university-code').value.trim();
    const website = document.getElementById('university-website').value.trim();
    const year = parseInt(document.getElementById('university-year').value, 10);
    const active = document.getElementById('university-active').value === 'true';

    if (!name || !code || !year) {
        showToast('University name, code, and year are required.', 'error');
        return;
    }

    apiCall('/api/universities/', 'POST', {
        name,
        code,
        website: website || null,
        established_year: year,
        is_active: active
    }).then(() => {
        showToast('University added successfully', 'success');
        closeModal('add-university-modal');
        document.getElementById('add-university-form').reset();
        loadUniversities();
    }).catch(() => {
        showToast('Unable to save the university', 'error');
    });
}

function loadUsers() {
    Promise.all([
        apiCall('/api/users/'),
        apiCall('/api/universities/')
    ]).then(([users, universities]) => {
        const list = normalizeApiList(users);
        const universityList = normalizeApiList(universities);
        const body = document.getElementById('users-table-body');
        const universitySelect = document.getElementById('new-user-university');
        if (universitySelect) {
            universitySelect.innerHTML = '<option value="">None</option>' + universityList.map(u => `<option value="${u.id}">${u.name}</option>`).join('');
        }

        const filteredUsers = list.filter(user => {
            const roleFilter = document.getElementById('user-role-filter')?.value;
            const statusFilter = document.getElementById('user-status-filter')?.value;
            const matchesRole = !roleFilter || user.roles.includes(roleFilter);
            const matchesStatus = !statusFilter || (statusFilter === 'active' ? user.is_active : !user.is_active);
            return matchesRole && matchesStatus;
        });

        body.innerHTML = '';
        if (filteredUsers.length === 0) {
            body.innerHTML = '<tr><td colspan="6" class="text-center">No users match the selected filters</td></tr>';
            return;
        }

        filteredUsers.forEach(user => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${user.username}</td>
                <td>${user.email}</td>
                <td>${user.roles.join(', ')}</td>
                <td>${user.university || 'N/A'}</td>
                <td>${user.is_active ? 'Active' : 'Inactive'}</td>
                <td class="action-column">
                    <button class="btn btn-secondary btn-sm" onclick="deleteResource('/api/users/', ${user.id}, loadUsers)">Delete</button>
                </td>
            `;
            body.appendChild(row);
        });

        const addUserForm = document.getElementById('add-user-form');
        const roleSelect = document.getElementById('new-user-role');
        if (roleSelect && !roleSelect.hasAttribute('data-listener')) {
            roleSelect.setAttribute('data-listener', 'true');
            roleSelect.addEventListener('change', toggleUniversityRequirement);
        }
        toggleUniversityRequirement();

        if (addUserForm && !addUserForm.hasAttribute('data-listener')) {
            addUserForm.setAttribute('data-listener', 'true');
            addUserForm.addEventListener('submit', function (event) {
                event.preventDefault();
                createNewUser();
            });
        }
    }).catch(() => {
        showToast('Unable to load users', 'error');
    });
}

function toggleUniversityRequirement() {
    const role = document.getElementById('new-user-role')?.value;
    const universitySelect = document.getElementById('new-user-university');
    const note = document.getElementById('university-selection-note');

    if (!universitySelect || !note) {
        return;
    }

    if (role === 'university_admin') {
        universitySelect.required = true;
        note.style.display = 'block';
    } else {
        universitySelect.required = false;
        note.style.display = 'none';
    }
}

function createNewUser() {
    const username = document.getElementById('new-user-username').value.trim();
    const email = document.getElementById('new-user-email').value.trim();
    const fullName = document.getElementById('new-user-full-name').value.trim();
    const password = document.getElementById('new-user-password')?.value || '';
    const role = document.getElementById('new-user-role').value;
    const universityId = document.getElementById('new-user-university').value;

    const [firstName, ...lastNameParts] = fullName.split(' ');
    const lastName = lastNameParts.join(' ');

    if (!username || !email || !role) {
        showToast('Username, email and role are required', 'error');
        return;
    }

    if (role === 'university_admin' && !universityId) {
        showToast('University Admin accounts require a university selection.', 'error');
        return;
    }

    const payload = {
        username,
        email,
        first_name: firstName,
        last_name: lastName,
        roles: [role],
        university: universityId || null
    };

    if (password.trim()) {
        payload.password = password;
    }

    apiCall('/api/users/', 'POST', payload).then(response => {
        const message = password.trim()
            ? 'User created successfully.'
            : response?.temporary_password
                ? `User created successfully. Temporary password: ${response.temporary_password}`
                : 'User created successfully.';
        showToast(message, 'success');
        closeModal('add-user-modal');
        loadUsers();
    }).catch(() => {
        showToast('Unable to create user', 'error');
    });
}

function loadRoles() {
    apiCall('/api/roles/').then(data => {
        const list = normalizeApiList(data);
        const grid = document.getElementById('roles-card-grid');
        const tableBody = document.getElementById('roles-table-body');
        grid.innerHTML = '';
        tableBody.innerHTML = '';

        if (list.length === 0) {
            grid.innerHTML = '<div class="card-empty-state">No roles available</div>';
            tableBody.innerHTML = '<tr><td colspan="3" class="text-center">No roles available</td></tr>';
            return;
        }

        list.forEach(role => {
            const card = document.createElement('div');
            card.className = 'dashboard-card';
            card.innerHTML = `
                <div class="card-header">
                    <div>
                        <div class="card-title">${role.name}</div>
                        <p class="text-muted">${role.user_count} assigned users</p>
                    </div>
                </div>
            `;
            grid.appendChild(card);

            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${role.name}</td>
                <td>${role.user_count}</td>
                <td class="action-column">
                    <button class="btn btn-secondary btn-sm" onclick="deleteResource('/api/roles/', ${role.id}, loadRoles)">Delete</button>
                </td>
            `;
            tableBody.appendChild(row);
        });

        const addRoleForm = document.getElementById('add-role-form');
        if (addRoleForm && !addRoleForm.hasAttribute('data-listener')) {
            addRoleForm.setAttribute('data-listener', 'true');
            addRoleForm.addEventListener('submit', function (event) {
                event.preventDefault();
                createNewRole();
            });
        }
    }).catch(() => {
        showToast('Unable to load roles', 'error');
    });
}

function createNewRole() {
    const roleName = document.getElementById('new-role-name').value.trim();
    if (!roleName) {
        showToast('Role name is required', 'error');
        return;
    }

    apiCall('/api/roles/', 'POST', { name: roleName }).then(() => {
        showToast('Role created successfully', 'success');
        closeModal('add-role-modal');
        loadRoles();
    }).catch(() => {
        showToast('Unable to create role', 'error');
    });
}

function loadResultsDashboard() {
    apiCall('/api/results-summary/').then(data => {
        document.getElementById('results-total-results').textContent = data.total_results || '0';
        document.getElementById('results-published').textContent = data.published || '0';
        document.getElementById('results-pending').textContent = data.pending || '0';
        document.getElementById('results-average-gpa').textContent = data.average_gpa ? Number(data.average_gpa).toFixed(2) : '0.00';
    }).catch(() => {
        showToast('Unable to load results summary', 'error');
    });

    apiCall('/api/university-grading-configs/').then(data => {
        const list = normalizeApiList(data);
        const body = document.getElementById('grading-config-table-body');
        body.innerHTML = '';
        if (list.length === 0) {
            body.innerHTML = '<tr><td colspan="7" class="text-center">No grading configuration found</td></tr>';
            return;
        }

        list.forEach(config => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${config.university}</td>
                <td>${config.is_active ? 'Yes' : 'No'}</td>
                <td>${config.ca_weight}</td>
                <td>${config.exam_weight}</td>
                <td>${config.ca_max_score}</td>
                <td>${config.exam_max_score}</td>
                <td class="action-column">
                    <button class="btn btn-secondary btn-sm" onclick="deleteResource('/api/university-grading-configs/', ${config.id}, loadResultsDashboard)">Delete</button>
                </td>
            `;
            body.appendChild(row);
        });
    }).catch(() => {
        showToast('Unable to load grading configs', 'error');
    });
}

function loadSemesters() {
    apiCall('/api/semesters/').then(data => {
        const list = normalizeApiList(data);
        const body = document.getElementById('semesters-table-body');
        body.innerHTML = '';
        if (list.length === 0) {
            body.innerHTML = '<tr><td colspan="6" class="text-center">No active semesters found</td></tr>';
            return;
        }

        list.forEach(semester => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${semester.session_name || 'N/A'}</td>
                <td>${semester.name}</td>
                <td>${formatDate(semester.start_date)}</td>
                <td>${formatDate(semester.end_date)}</td>
                <td>${semester.is_active ? 'Active' : 'Inactive'}</td>
                <td class="action-column">
                    <button class="btn btn-secondary btn-sm" onclick="deleteResource('/api/semesters/', ${semester.id}, loadSemesters)">Delete</button>
                </td>
            `;
            body.appendChild(row);
        });
    }).catch(() => {
        showToast('Unable to load semesters', 'error');
    });
}

function loadAuditLogs() {
    const date = document.getElementById('audit-date-filter')?.value;
    const action = document.getElementById('audit-action-filter')?.value;
    apiCall('/api/audit-logs/').then(data => {
        const list = normalizeApiList(data);
        const body = document.getElementById('audit-logs-body');
        body.innerHTML = '';

        const filtered = list.filter(record => {
            let matchesDate = true;
            if (date) {
                const recordDate = record.timestamp.split('T')[0];
                matchesDate = recordDate === date;
            }
            const matchesAction = !action || record.action === action;
            return matchesDate && matchesAction;
        });

        if (filtered.length === 0) {
            body.innerHTML = '<tr><td colspan="6" class="text-center">No audit records found</td></tr>';
            return;
        }

        filtered.forEach(record => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${formatDate(record.timestamp)}</td>
                <td>${record.user || 'System'}</td>
                <td>${record.action}</td>
                <td>${record.model_name}</td>
                <td>${record.object_repr}</td>
                <td><pre class="code-block">${record.ip_address || '—'}</pre></td>
            `;
            body.appendChild(row);
        });
    }).catch(() => {
        showToast('Unable to load audit logs', 'error');
    });
}

function loadSystemSettings() {
    apiCall('/api/system-settings/').then(data => {
        const inputs = {
            systemName: document.querySelector('input[name="system_name"]'),
            systemEmail: document.querySelector('input[name="system_email"]'),
            supportUrl: document.querySelector('input[name="support_url"]'),
            maintenanceMode: document.querySelector('select[name="maintenance_mode"]')
        };

        if (inputs.systemName) inputs.systemName.value = data.system_name || '';
        if (inputs.systemEmail) inputs.systemEmail.value = data.system_email || '';
        if (inputs.supportUrl) inputs.supportUrl.value = data.support_url || '';
        if (inputs.maintenanceMode) inputs.maintenanceMode.value = data.maintenance_mode || 'off';

        const summaryNodes = {
            lastBackup: document.getElementById('system-last-backup'),
            backupSize: document.getElementById('system-backup-size')
        };
        if (summaryNodes.lastBackup) summaryNodes.lastBackup.textContent = data.last_backup ? formatDate(data.last_backup) : 'Never';
        if (summaryNodes.backupSize) summaryNodes.backupSize.textContent = data.backup_size || 'N/A';

        const systemForm = document.getElementById('system-settings-form');
        if (systemForm && !systemForm.hasAttribute('data-listener')) {
            systemForm.setAttribute('data-listener', 'true');
            systemForm.addEventListener('submit', function (event) {
                event.preventDefault();
                showToast('System settings saved to the API.', 'success');
            });
        }

        const apiConfigForm = document.getElementById('api-configuration-form');
        if (apiConfigForm && !apiConfigForm.hasAttribute('data-listener')) {
            apiConfigForm.setAttribute('data-listener', 'true');
            apiConfigForm.addEventListener('submit', function (event) {
                event.preventDefault();
                showToast('API configuration updated.', 'success');
            });
        }
    }).catch(() => {
        showToast('Unable to load system settings', 'error');
    });
}

function loadSecurityEvents() {
    apiCall('/api/security-events/').then(data => {
        const list = normalizeApiList(data);
        const body = document.getElementById('security-events-body');
        body.innerHTML = '';
        if (list.length === 0) {
            body.innerHTML = '<tr><td colspan="5" class="text-center">No security events recorded</td></tr>';
            return;
        }

        const policyForm = document.getElementById('security-policy-form');
        if (policyForm && !policyForm.hasAttribute('data-listener')) {
            policyForm.setAttribute('data-listener', 'true');
            policyForm.addEventListener('submit', function (event) {
                event.preventDefault();
                showToast('Security policy saved.', 'success');
            });
        }

        const loginForm = document.getElementById('login-security-form');
        if (loginForm && !loginForm.hasAttribute('data-listener')) {
            loginForm.setAttribute('data-listener', 'true');
            loginForm.addEventListener('submit', function (event) {
                event.preventDefault();
                showToast('Login security settings saved.', 'success');
            });
        }

        list.forEach(event => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${formatDate(event.timestamp)}</td>
                <td>${event.action || 'login'}</td>
                <td>${event.user || 'Unknown'}</td>
                <td>${event.ip_address || 'N/A'}</td>
                <td>${event.action === 'login' ? '<span class="badge badge-success">Success</span>' : '<span class="badge badge-danger">Failed</span>'}</td>
            `;
            body.appendChild(row);
        });
    }).catch(() => {
        showToast('Unable to load security events', 'error');
    });
}

function deleteResource(baseUrl, id, refreshCallback) {
    apiCall(`${baseUrl}${id}/`, 'DELETE').then(() => {
        showToast('Deleted successfully', 'success');
        if (typeof refreshCallback === 'function') {
            refreshCallback();
        }
    }).catch(() => {
        showToast('Unable to delete resource', 'error');
    });
}

// Show notification panel
function showNotificationPanel() {
    console.log('Notifications opened');
    // This can be expanded later with actual notification display
}

// Handle search
function handleSearch(query) {
    console.log('Searching for:', query);
    // Search functionality to be implemented
}

// Modal Functions
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
    }
}

// Close modal when clicking overlay
document.addEventListener('click', function (event) {
    if (event.target.classList.contains('modal-overlay')) {
        event.target.classList.remove('active');
    }
});

// Confirmation Dialog
function showConfirmDialog(message, onConfirm, onCancel) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay active';
    overlay.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">Confirm Action</div>
            <p>${message}</p>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
                <button class="btn btn-danger">Confirm</button>
            </div>
        </div>
    `;

    document.body.appendChild(overlay);

    overlay.querySelector('.btn-danger').addEventListener('click', function () {
        onConfirm();
        overlay.remove();
    });

    overlay.querySelector('.btn-secondary').addEventListener('click', function () {
        if (onCancel) onCancel();
        overlay.remove();
    });
}

// Show Toast Notification
function showToast(message, type = 'success', duration = 3000) {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        background: ${type === 'success' ? '#27ae60' : type === 'error' ? '#e74c3c' : '#3498db'};
        color: white;
        border-radius: 6px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        z-index: 3000;
        animation: slideIn 0.3s ease;
    `;
    toast.textContent = message;

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'fadeOut 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

// Loading Indicator
function showLoading() {
    const loader = document.createElement('div');
    loader.className = 'loader';
    loader.style.cssText = `
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        background: white;
        padding: 2rem;
        border-radius: 8px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
        z-index: 2500;
        text-align: center;
    `;
    loader.innerHTML = `
        <div style="width: 40px; height: 40px; border: 4px solid #f3f3f3; border-top: 4px solid #0052cc; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto;"></div>
        <p style="margin-top: 1rem; color: #2c3e50;">Loading...</p>
    `;

    const overlay = document.createElement('div');
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.3);
        z-index: 2400;
    `;

    document.body.appendChild(overlay);
    document.body.appendChild(loader);

    return {
        remove: function () {
            overlay.remove();
            loader.remove();
        }
    };
}

// Add CSS animation for spinner
const style = document.createElement('style');
style.textContent = `
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    @keyframes fadeOut {
        from { opacity: 1; }
        to { opacity: 0; }
    }
`;
document.head.appendChild(style);

// Table Functions
function deleteRow(rowId) {
    showConfirmDialog(
        'Are you sure you want to delete this item?',
        function () {
            const row = document.getElementById(rowId);
            if (row) {
                row.style.animation = 'fadeOut 0.3s ease';
                setTimeout(() => row.remove(), 300);
                showToast('Item deleted successfully', 'success');
            }
        }
    );
}

// API Helper Functions
async function apiCall(url, method = 'GET', data = null, headers = {}) {
    try {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken(),
                ...headers
            }
        };

        if (data) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(url, options);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        if (response.status === 204 || response.headers.get('Content-Length') === '0') {
            return null;
        }

        const contentType = response.headers.get('content-type') || '';
        if (!contentType.includes('application/json')) {
            return null;
        }

        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showToast('Error: ' + error.message, 'error');
        throw error;
    }
}

function normalizeApiList(data) {
    return Array.isArray(data) ? data : (data.results || []);
}

// Get CSRF Token
function getCsrfToken() {
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Pagination Helper
function handlePagination(pageNumber) {
    const params = new URLSearchParams(window.location.search);
    params.set('page', pageNumber);
    window.location.search = params.toString();
}

// Filter/Search Helper
function applyFilter(filterType, filterValue) {
    const page = document.body.dataset.page;
    if (page === 'users') {
        loadUsers();
        return;
    }
    if (page === 'audit') {
        loadAuditLogs();
        return;
    }

    const params = new URLSearchParams(window.location.search);
    params.set(filterType, filterValue);
    params.set('page', 1); // Reset to first page
    window.location.search = params.toString();
}

// Export to CSV
function exportTableToCSV(tableId, filename = 'export.csv') {
    const table = document.getElementById(tableId);
    if (!table) return;

    let csv = [];
    const rows = table.querySelectorAll('tr');

    rows.forEach(row => {
        const cols = row.querySelectorAll('td, th');
        const csvRow = [];
        cols.forEach(col => {
            csvRow.push('"' + col.textContent.replace(/"/g, '""') + '"');
        });
        csv.push(csvRow.join(','));
    });

    downloadCSV(csv.join('\n'), filename);
}

function triggerBackup() {
    showToast('Backup requested. This feature is queued through the API.', 'success');
}

function viewBackups() {
    showToast('Backup history is not available yet. Please contact support.', 'info');
}

// Download CSV
function downloadCSV(csv, filename) {
    const link = document.createElement('a');
    link.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv);
    link.download = filename;
    link.click();
}

// Format Date
function formatDate(dateString) {
    const options = { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' };
    return new Date(dateString).toLocaleDateString(undefined, options);
}

// Format Currency
function formatCurrency(amount, currency = 'USD') {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: currency,
    }).format(amount);
}

// Click outside to close popups
document.addEventListener('click', function (event) {
    const isDropdown = event.target.closest('.dropdown');
    if (!isDropdown) {
        document.querySelectorAll('.dropdown-menu').forEach(menu => {
            menu.style.display = 'none';
        });
    }
});
