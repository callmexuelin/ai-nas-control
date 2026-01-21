/**
 * AI-NAS 升级界面 JavaScript
 * 参照监控模块风格，简洁专业
 */

let currentStatus = 'idle';

// 日志函数
function log(message, type = 'info') {
    const logContent = document.getElementById('log-content');
    const timestamp = new Date().toLocaleTimeString();
    
    const logEntry = document.createElement('div');
    logEntry.className = 'log-entry';
    
    const timestampSpan = document.createElement('span');
    timestampSpan.className = 'log-timestamp';
    timestampSpan.textContent = `[${timestamp}]`;
    
    const messageSpan = document.createElement('span');
    messageSpan.className = `log-${type}`;
    messageSpan.textContent = ` ${message}`;
    
    logEntry.appendChild(timestampSpan);
    logEntry.appendChild(messageSpan);
    logContent.appendChild(logEntry);
    
    // 自动滚动到底部
    logContent.scrollTop = logContent.scrollHeight;
}

// 显示AI-NAS日志
function displayAiNasLog(logData) {
    const logContent = document.getElementById('log-content');
    
    const logEntry = document.createElement('div');
    logEntry.className = 'log-entry';
    
    const timestampSpan = document.createElement('span');
    timestampSpan.className = 'log-timestamp';
    timestampSpan.textContent = `[${logData.timestamp || new Date().toLocaleTimeString()}]`;
    
    const messageSpan = document.createElement('span');
    messageSpan.className = `log-${logData.type || 'info'}`;
    messageSpan.textContent = ` ${logData.message}`;
    
    logEntry.appendChild(timestampSpan);
    logEntry.appendChild(messageSpan);
    logContent.appendChild(logEntry);
    
    // 自动滚动到底部
    logContent.scrollTop = logContent.scrollHeight;
}

// 获取AI-NAS日志
async function loadAiNasLogs() {
    try {
        // 添加时间戳参数防止缓存
        const timestamp = new Date().getTime();
        const response = await fetch(`/api/ai-nas-logs?t=${timestamp}`);
        const data = await response.json();
        
        if (data.logs && Array.isArray(data.logs)) {
            // 清空现有日志
            document.getElementById('log-content').innerHTML = '';
            
            // 显示AI-NAS日志
            data.logs.forEach(logData => {
                if (typeof logData === 'string') {
                    // 如果是字符串格式的日志
                    log(logData, 'info');
                } else {
                    // 如果是对象格式的日志
                    displayAiNasLog(logData);
                }
            });
            
            // 添加日志统计信息
            if (data.total_lines && data.recent_lines) {
                log(`显示最近 ${data.recent_lines} 条日志，共 ${data.total_lines} 条`, 'info');
            }
        } else {
            log('AI-NAS日志数据格式错误', 'error');
        }
    } catch (error) {
        log(`获取AI-NAS日志失败: ${error.message}`, 'error');
    }
}

// 清空日志
function clearLog() {
    document.getElementById('log-content').innerHTML = '';
    log('日志已清空，重新加载AI-NAS日志', 'info');
    // 重新加载AI-NAS日志
    setTimeout(() => {
        loadAiNasLogs();
    }, 500);
}

// 更新状态指示器
function updateStatusIndicator(status, text) {
    const statusElement = document.getElementById('current-status');
    statusElement.className = `status-indicator status-${status}`;
    statusElement.textContent = text;
}

// 更新系统信息
async function updateSystemInfo() {
    try {
        const response = await fetch('/api/system-info');
        const data = await response.json();
        
        // 更新运行时间
        const uptimeElement = document.getElementById('system-uptime');
        if (uptimeElement) {
            uptimeElement.textContent = data.uptime || '未知';
        }
        
        // 更新服务状态
        const serviceStatusElement = document.getElementById('service-status');
        if (serviceStatusElement) {
            serviceStatusElement.textContent = data.service_status || '检查中';
        }
        
        // 更新最后升级
        const lastUpgradeElement = document.getElementById('last-upgrade');
        if (lastUpgradeElement) {
            lastUpgradeElement.textContent = data.last_upgrade || '无记录';
        }
        
        // 更新升级次数
        const upgradeCountElement = document.getElementById('upgrade-count');
        if (upgradeCountElement) {
            upgradeCountElement.textContent = data.upgrade_count || '0';
        }
    } catch (error) {
        console.error('获取系统信息失败:', error);
        // 设置默认值
        document.getElementById('system-uptime').textContent = '未知';
        document.getElementById('service-status').textContent = '检查中';
    }
}

// 更新状态
function updateStatus(status, data = {}) {
    currentStatus = status;
    
    switch(status) {
        case 'idle':
            updateStatusIndicator('idle', '就绪');
            document.getElementById('current-version').textContent = data.current_version || '加载中...';
            document.getElementById('latest-version').textContent = data.latest_version || '检查中...';
            break;
            
        case 'checking':
            updateStatusIndicator('checking', '正在检查更新...');
            // 只在用户主动检查时记录日志，不记录定期检查
            if (data.user_initiated) {
                log('开始检查更新', 'info');
            }
            break;
            
        case 'update_available':
            updateStatusIndicator('update-available', '发现新版本');
            // 启用升级按钮
            const upgradeBtn = document.getElementById('upgrade-btn');
            upgradeBtn.disabled = false;
            upgradeBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始升级';
            log(`发现新版本: ${data.latest_version}`, 'info');
            break;
            
        case 'no_update':
            updateStatusIndicator('success', '已是最新版本');
            // 禁用升级按钮
            const upgradeBtnDisabled = document.getElementById('upgrade-btn');
            upgradeBtnDisabled.disabled = true;
            upgradeBtnDisabled.innerHTML = '<i class="fas fa-rocket"></i> 开始升级';
            // 只在用户主动检查时记录日志
            if (data.user_initiated) {
                log('已是最新版本', 'info');
            }
            break;
            
        case 'downloading':
            updateStatusIndicator('upgrading', '正在下载...');
            log('开始下载升级包', 'info');
            break;
            
        case 'installing':
            updateStatusIndicator('upgrading', '正在安装...');
            log('开始安装新版本', 'info');
            break;
            
        case 'completed':
            updateStatusIndicator('success', '升级完成');
            log('升级完成', 'info');
            setTimeout(() => {
                location.reload();
            }, 2000);
            break;
            
        case 'error':
            updateStatusIndicator('error', '发生错误');
            log(`错误: ${data.error || '未知错误'}`, 'error');
            break;
    }
}

// 检查更新
async function checkUpdates() {
    try {
        const checkBtn = document.getElementById('check-btn');
        checkBtn.disabled = true;
        checkBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 检查中...';
        
        updateStatus('checking', { user_initiated: true });
        
        const response = await fetch('/api/check-updates', {
            method: 'POST'
        });
        const result = await response.json();
        
        if (result.has_update) {
            updateStatus('update_available', result);
        } else {
            updateStatus('no_update', { ...result, user_initiated: true });
        }
    } catch (error) {
        updateStatus('error', { error: error.message });
        log(`检查更新失败: ${error.message}`, 'error');
    } finally {
        const checkBtn = document.getElementById('check-btn');
        checkBtn.disabled = false;
        checkBtn.innerHTML = '<i class="fas fa-search"></i> 检查更新';
    }
}

// 开始升级
async function startUpgrade() {
    try {
        const upgradeBtn = document.getElementById('upgrade-btn');
        upgradeBtn.disabled = true;
        upgradeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 升级中...';
        
        updateStatus('downloading');
        
        const response = await fetch('/api/start-upgrade', {
            method: 'POST'
        });
        const result = await response.json();
        
        if (result.success) {
            updateStatus('completed', result);
            log('升级成功完成！', 'info');
        } else {
            updateStatus('error', { error: result.error });
            log(`升级失败: ${result.error}`, 'error');
        }
    } catch (error) {
        updateStatus('error', { error: error.message });
        log(`升级过程出错: ${error.message}`, 'error');
    } finally {
        const upgradeBtn = document.getElementById('upgrade-btn');
        upgradeBtn.disabled = false;
        upgradeBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始升级';
    }
}

// 显示回滚选项
function showRollback() {
    log('回滚功能开发中...', 'warning');
    alert('回滚功能正在开发中，敬请期待！');
}

// 从服务器更新状态（不触发下载）
async function updateStatusFromServer() {
    try {
        const response = await fetch('/api/status');
        const status = await response.json();
        
        if (status.current_version) {
            document.getElementById('current-version').textContent = status.current_version;
        }
        if (status.latest_version) {
            document.getElementById('latest-version').textContent = status.latest_version;
            
            // 如果发现新版本，显示更新信息
            if (status.latest_version !== status.current_version) {
                updateStatus('update_available', {
                    latest_version: status.latest_version,
                    current_version: status.current_version,
                    release_notes: status.release_notes || '发现新版本',
                    file_size: status.file_size || 0
                });
            } else {
                updateStatus('no_update', {
                    current_version: status.current_version,
                    latest_version: status.latest_version
                });
            }
        }
    } catch (error) {
        log(`状态更新失败: ${error.message}`, 'error');
    }
}

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    log('AI-NAS升级界面已加载', 'info');
    
    // 加载AI-NAS日志
    loadAiNasLogs();
    
    // 初始化系统信息
    updateSystemInfo();
    
    // 只更新状态，不自动检查更新
    updateStatusFromServer();
    
    // 定期更新状态（不触发下载，不记录日志）
    setInterval(() => {
        updateStatusFromServer();
    }, 30000); // 30秒更新一次，减少服务器压力
    
    // 定期更新AI-NAS日志
    setInterval(() => {
        loadAiNasLogs();
    }, 5000); // 5秒更新一次日志，更频繁刷新
    
    // 定期更新系统信息
    setInterval(() => {
        updateSystemInfo();
    }, 60000); // 60秒更新一次系统信息
});
