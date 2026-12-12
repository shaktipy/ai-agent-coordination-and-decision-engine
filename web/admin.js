let adminSupabaseClient = null;
if (typeof supabase !== 'undefined' && typeof CONFIG !== 'undefined' && CONFIG.SUPABASE_URL && CONFIG.SUPABASE_KEY) {
    adminSupabaseClient = supabase.createClient(CONFIG.SUPABASE_URL, CONFIG.SUPABASE_KEY);
}

async function adminFetch(url, options = {}) {
    let token = null;
    if (adminSupabaseClient) {
        const { data: { session } } = await adminSupabaseClient.auth.getSession();
        token = session ? session.access_token : null;
    }
    if (!token) {
        throw new Error('Authentication required. Please sign in on the main app first.');
    }
    const headers = new Headers(options.headers || {});
    headers.set('Authorization', `Bearer ${token}`);
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401 || res.status === 403) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Unauthorized: Admin access required.');
    }
    return res;
}

async function fetchAdminData() {
    try {
        const [metricsRes, sessionsRes, rulesRes] = await Promise.all([
            adminFetch('/api/admin/metrics'),
            adminFetch('/api/admin/sessions'),
            adminFetch('/api/admin/global-rules')
        ]);
        
        if (!metricsRes.ok) throw new Error('Unauthorized or fetch failed');
        
        const metrics = await metricsRes.json();
        const sessions = await sessionsRes.json();
        const rules = await rulesRes.json();
        
        // Update stats
        document.getElementById('stat-reviews').innerText = metrics.past_reviews_count || 0;
        document.getElementById('stat-users').innerText = sessions.length || 0;
        document.getElementById('stat-issues').innerText = metrics.recurring_issues_count || 0;
        document.getElementById('stat-rules').innerText = rules.length || 0;
        
        // Update rules list
        const rulesList = document.getElementById('global-rules-list');
        if (rules.length === 0) {
            rulesList.innerHTML = '<div style="color:var(--text-secondary);">No global rules configured.</div>';
        } else {
            rulesList.innerHTML = rules.map((r, i) => `
                <div class="rule-item">
                    <div>
                        <strong>${r.text}</strong>
                        <div style="font-size:0.8rem; color:var(--text-secondary);">Added: ${r.timestamp}</div>
                    </div>
                    <button class="btn-del" onclick="deleteRule(${i})">Delete</button>
                </div>
            `).join('');
        }
        
        // Update sessions table
        const tbody = document.getElementById('sessions-tbody');
        if (sessions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;">No active sessions.</td></tr>';
        } else {
            tbody.innerHTML = sessions.map(s => `
                <tr>
                    <td style="font-family:monospace; color:var(--primary-color);">${s.session_id}</td>
                    <td>${s.past_reviews_count}</td>
                    <td>${s.recurring_issues_count}</td>
                    <td>${s.learnings_count}</td>
                </tr>
            `).join('');
        }
        
    } catch (e) {
        const errAlert = document.getElementById('error-alert');
        errAlert.style.display = 'block';
        errAlert.innerText = 'Error loading admin data: ' + e.message;
    }
}

async function addGlobalRule() {
    const input = document.getElementById('new-rule-input');
    const rule = input.value.trim();
    if (!rule) return;
    
    try {
        const res = await adminFetch('/api/admin/global-rules', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ rule })
        });
        if (!res.ok) throw new Error('Failed to add rule');
        input.value = '';
        fetchAdminData();
    } catch (e) {
        alert(e.message);
    }
}

async function deleteRule(index) {
    if (!confirm('Delete this global rule?')) return;
    try {
        const res = await adminFetch(`/api/admin/global-rules/${index}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('Failed to delete rule');
        fetchAdminData();
    } catch (e) {
        alert(e.message);
    }
}

// Init
fetchAdminData();
