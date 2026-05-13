function getToken() {
    return localStorage.getItem("token");
}

function getRole() {
    return localStorage.getItem("role");
}

function getUsername() {
    return localStorage.getItem("username");
}

async function api(method, url, body = null) {
    const opts = {
        method,
        headers: { "Content-Type": "application/json" },
    };
    const token = getToken();
    if (token) opts.headers["Authorization"] = "Bearer " + token;
    if (body) opts.body = JSON.stringify(body);

    try {
        const resp = await fetch(API_BASE + url, opts);
        const data = await resp.json();
        if (!resp.ok) {
            return { ok: false, error: data.error || data.detail || ("HTTP " + resp.status) };
        }
        return data;
    } catch (e) {
        return { ok: false, error: "网络请求失败: " + e.message };
    }
}

async function apiUpload(url, formData) {
    const token = getToken();
    if (!token) return { ok: false, error: "未登录，请重新登录" };

    try {
        const resp = await fetch(API_BASE + url, {
            method: "POST",
            headers: { "Authorization": "Bearer " + token },
            body: formData,
        });
        const data = await resp.json();
        if (!resp.ok) {
            return { ok: false, error: data.error || data.detail || ("HTTP " + resp.status) };
        }
        return data;
    } catch (e) {
        return { ok: false, error: "文件上传失败: " + e.message };
    }
}

function logout() {
    localStorage.clear();
    window.location.href = "/";
}

// Check auth on protected pages
function requireAuth() {
    if (!getToken()) {
        window.location.href = "/";
        return false;
    }
    return true;
}

function requireAdmin() {
    if (!requireAuth()) return false;
    if (getRole() !== "admin") {
        window.location.href = "/user.html";
        return false;
    }
    return true;
}

function requireUser() {
    if (!requireAuth()) return false;
    if (getRole() !== "user" && getRole() !== "admin") {
        window.location.href = "/";
        return false;
    }
    return true;
}
