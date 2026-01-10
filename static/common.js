// 通用工具函数
const API_BASE = 'http://127.0.0.1:5000';

/**
 * 获取当前用户的 token
 * @returns {string|null} token 或 null
 */
function getToken() {
    const token = localStorage.getItem("access_token");
    if (!token) {
        return null;
    }
    // 清理 token：移除所有空白字符和不可见字符（Windows 兼容性改进）
    // JWT token 是 base64url 编码，由三部分组成，用 '.' 分隔
    let cleanToken = String(token)
        .replace(/[\r\n\t\s]/g, '')  // 移除所有空白字符（包括空格）
        .replace(/[\u200B-\u200D\uFEFF]/g, '')  // 移除零宽字符（Windows 可能引入）
        .trim();
    
    // 验证 token 格式（JWT 应该有3个部分，用 '.' 分隔）
    const parts = cleanToken.split('.');
    if (parts.length !== 3) {
        console.error('Invalid JWT token format: expected 3 parts, got', parts.length);
        localStorage.removeItem("access_token");
        return null;
    }
    
    return cleanToken || null;
}

/**
 * 检查登录状态，如果未登录则跳转到登录页
 * @returns {boolean} 是否已登录
 */
function checkAuth() {
    const token = getToken();
    if (!token) {
        alert("请先登录");
        window.location.href = "/";
        return false;
    }
    return true;
}

/**
 * 带认证的 fetch 请求
 * @param {string} url API 路径（相对于 API_BASE）
 * @param {object} options fetch 选项
 * @returns {Promise<Response>}
 */
async function authFetch(url, options = {}) {
    const token = getToken();
    
    if (!token) {
        throw new Error('未登录');
    }
    
    // 确保 headers 存在
    if (!options.headers) {
        options.headers = {};
    }
    
    // 更彻底地清理 token：移除所有空白字符和不可见字符（Windows 兼容性改进）
    let cleanToken = String(token)
        .replace(/[\r\n\t\s]/g, '')  // 移除所有空白字符（包括空格）
        .replace(/[\u200B-\u200D\uFEFF]/g, '')  // 移除零宽字符（Windows 可能引入）
        .trim();
    
    // 再次验证 token 格式
    const parts = cleanToken.split('.');
    if (parts.length !== 3) {
        console.error('Invalid JWT token format in authFetch');
        localStorage.removeItem("access_token");
        throw new Error('无效的令牌格式');
    }
    
    // 设置 Authorization header（确保格式正确：Bearer <token>，无多余空格）
    options.headers['Authorization'] = 'Bearer ' + cleanToken;
    
    // 调试信息
    console.log('authFetch: Token length:', cleanToken.length, 
                'First 20 chars:', cleanToken.substring(0, 20),
                'Last 10 chars:', cleanToken.substring(cleanToken.length - 10));
    console.log('authFetch: Authorization header:', options.headers['Authorization'].substring(0, 30) + '...');
    
    // 如果没有 Content-Type，默认设置为 JSON（明确指定 charset）
    if (!options.headers['Content-Type'] && options.method && options.method !== 'GET') {
        options.headers['Content-Type'] = 'application/json; charset=utf-8';
    }
    
    // 构建完整 URL
    const fullUrl = url.startsWith('http') ? url : API_BASE + url;
    
    try {
        const response = await fetch(fullUrl, options);
        return response;
    } catch (error) {
        console.error('Fetch Error:', error);
        throw error;
    }
}

/**
 * 处理 API 响应
 * @param {Response} response fetch 响应对象
 * @returns {Promise<object>} 解析后的 JSON 数据
 */
async function handleApiResponse(response) {
    // 尝试解析 JSON（后端通常返回 JSON，即使状态码是 401/422）
    let data;
    try {
        // 先尝试解析 JSON（使用 clone 避免响应体被消费）
        const text = await response.text();
        try {
            data = JSON.parse(text);
        } catch (parseError) {
            // 如果不是 JSON 格式，检查状态码
            console.error('JSON 解析失败:', parseError, 'Response text:', text);
            if (response.status === 401 || response.status === 422) {
                // 非 JSON 格式的 401/422 响应，可能是 token 问题
                localStorage.removeItem("access_token");
                alert("登录已过期，请重新登录");
                window.location.href = "/";
                return null;
            }
            throw new Error(`服务器返回了非JSON格式的响应 (${response.status}): ${text}`);
        }
    } catch (error) {
        // 读取响应体失败
        console.error('读取响应失败:', error);
        if (response.status === 401 || response.status === 422) {
            localStorage.removeItem("access_token");
            alert("登录已过期，请重新登录");
            window.location.href = "/";
            return null;
        }
        throw error;
    }
    
    // 检查 token 相关的错误码（根据 JSON 中的 code 字段判断）
    if (data && data.code && (data.code === 'INVALID_TOKEN' || data.code === 'TOKEN_EXPIRED' || data.code === 'MISSING_TOKEN')) {
        console.error('Token 验证失败！');
        console.error('错误码:', data.code);
        console.error('错误信息:', data.error);
        console.error('响应状态:', response.status);
        console.error('完整响应:', JSON.stringify(data, null, 2));
        localStorage.removeItem("access_token");
        alert(data.error || "登录已过期，请重新登录");
        window.location.href = "/";
        return null;
    }
    
    // 如果响应状态码是 401/422 但 JSON 中没有明确的错误码，也可能与 token 有关
    if ((response.status === 401 || response.status === 422) && data && !data.success) {
        console.warn('收到 401/422 状态码，完整响应:', JSON.stringify(data, null, 2));
        // 只有在明确是 token 相关错误时才清除 token
        if (data.code === 'INVALID_TOKEN' || data.code === 'TOKEN_EXPIRED' || data.code === 'MISSING_TOKEN' || 
            (data.error && (data.error.includes('令牌') || data.error.includes('token')))) {
            localStorage.removeItem("access_token");
            alert(data.error || "登录已过期，请重新登录");
            window.location.href = "/";
            return null;
        }
    }
    
    return data;
}

/**
 * 安全的 API 调用（自动处理 token 和错误）
 * @param {string} url API 路径
 * @param {object} options fetch 选项
 * @returns {Promise<object|null>} API 响应数据或 null（如果失败）
 */
async function safeApiCall(url, options = {}) {
    try {
        const token = getToken();
        if (!token) {
            console.warn('safeApiCall: No token found');
            if (!checkAuth()) {
                return null;
            }
            return null;
        }
        
        // 构建完整 URL
        const fullUrl = url.startsWith('http') ? url : API_BASE + url;
        console.log('safeApiCall: Making request to', fullUrl);
        
        const response = await authFetch(url, options);
        console.log('safeApiCall: Response status', response.status);
        
        const data = await handleApiResponse(response);
        
        if (data && data.success) {
            console.log('safeApiCall: Success');
        } else if (data) {
            console.warn('safeApiCall: API returned error', data.code, data.error);
        }
        
        return data;
    } catch (error) {
        console.error('API Call Error:', error);
        if (error.message === '未登录') {
            checkAuth();
            return null;
        }
        // 如果 handleApiResponse 已经处理了跳转，这里就不显示错误了
        // 只有在网络错误或其他非 token 错误时才显示
        if (error.message && !error.message.includes('过期') && !error.message.includes('令牌')) {
            console.error('请求失败:', error.message);
        }
        return { success: false, error: error.message || '请求失败', code: 'NETWORK_ERROR' };
    }
}

/**
 * 退出登录
 */
function logout() {
    if (confirm("确定要退出登录吗？")) {
        localStorage.removeItem("access_token");
        window.location.href = "/";
    }
}

/**
 * 显示全屏加载提示
 * @param {string} text 加载提示文本，默认为"加载中..."
 */
function showLoading(text = '加载中...') {
    // 移除已存在的加载提示
    const existing = document.getElementById('global-loading-overlay');
    if (existing) {
        existing.remove();
    }
    
    const overlay = document.createElement('div');
    overlay.id = 'global-loading-overlay';
    overlay.className = 'loading-overlay';
    overlay.innerHTML = `
        <div class="loading-spinner">
            <div class="loading-text">${text}</div>
        </div>
    `;
    document.body.appendChild(overlay);
}

/**
 * 隐藏全屏加载提示
 */
function hideLoading() {
    const overlay = document.getElementById('global-loading-overlay');
    if (overlay) {
        overlay.remove();
    }
}

/**
 * 在指定元素中显示内联加载提示
 * @param {HTMLElement|string} element 目标元素或元素ID
 * @param {string} text 加载提示文本，默认为"加载中..."
 * @returns {HTMLElement} 加载提示元素
 */
function showInlineLoading(element, text = '加载中...') {
    const targetEl = typeof element === 'string' ? document.getElementById(element) : element;
    if (!targetEl) return null;
    
    const loadingEl = document.createElement('div');
    loadingEl.className = 'loading-inline';
    loadingEl.textContent = text;
    loadingEl.id = 'inline-loading-' + Date.now();
    targetEl.innerHTML = '';
    targetEl.appendChild(loadingEl);
    return loadingEl;
}

/**
 * 在表格tbody中显示加载状态
 * @param {HTMLElement|string} tbody 表格tbody元素或ID
 * @param {number} colspan 表格列数
 */
function showTableLoading(tbody, colspan = 1) {
    const targetEl = typeof tbody === 'string' ? document.getElementById(tbody) : tbody;
    if (!targetEl) return;
    
    targetEl.innerHTML = `<tr><td colspan="${colspan}" style="text-align: center; padding: 40px;" class="loading-inline">加载中...</td></tr>`;
}

// 导出到全局作用域
if (typeof window !== 'undefined') {
    window.API_BASE = API_BASE;
    window.getToken = getToken;
    window.checkAuth = checkAuth;
    window.authFetch = authFetch;
    window.handleApiResponse = handleApiResponse;
    window.safeApiCall = safeApiCall;
    window.logout = logout;
    window.showLoading = showLoading;
    window.hideLoading = hideLoading;
    window.showInlineLoading = showInlineLoading;
    window.showTableLoading = showTableLoading;
}

