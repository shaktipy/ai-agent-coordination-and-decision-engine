// app.js — Nexus Code Reviewer Dashboard
// Enterprise Workflow Platform · Infosys Springboard 7.0

document.addEventListener('DOMContentLoaded', () => {
    // ── State ────────────────────────────────────────────────────
    let mode = 'paste';
    let selectedFile = null;
    let lastReport = null;

    // ── Session ID ───────────────────────────────────────────────
    let sessionId = localStorage.getItem('review_session_id');
    if (!sessionId) {
        sessionId = 'session_' + Math.random().toString(36).substring(2, 9);
        localStorage.setItem('review_session_id', sessionId);
    }

    // ── CodeMirror Editor ────────────────────────────────────────
    const editor = CodeMirror.fromTextArea(document.getElementById('code-editor'), {
        mode: 'python',
        theme: 'darcula',
        lineNumbers: true,
        indentUnit: 4,
        viewportMargin: Infinity,
        extraKeys: {
            'Ctrl-Enter': () => triggerRun()
        }
    });
    editor.setValue(
        `# Example: paste your Python code here\n\ndef vulnerable_fn(data):\n    api_key = "sk-ABCDEFGH1234567890"\n    eval(data)                         # unsafe\n    for i in range(1000):\n        for j in range(1000):          # O(n²) nested loop\n            pass\n`
    );

    // ── DOM References ───────────────────────────────────────────
    const btnPaste      = document.getElementById('btn-mode-paste');
    const btnUpload     = document.getElementById('btn-mode-upload');
    const pasteArea     = document.getElementById('paste-area');
    const uploadArea    = document.getElementById('upload-area');
    const dropZone      = document.getElementById('drop-zone');
    const fileInput     = document.getElementById('file-input');
    const fileInfo      = document.getElementById('file-info');
    const fileNameEl    = fileInfo.querySelector('.file-name');
    const btnRemove     = document.getElementById('btn-remove-file');
    const btnRun        = document.getElementById('btn-run');
    const btnLoader     = document.getElementById('btn-loader');
    const emptyState    = document.getElementById('empty-state');
    const skeletonWrap  = document.getElementById('skeleton-wrapper');
    const reportContent = document.getElementById('report-content');
    const scoreVal      = document.getElementById('score-val');
    const execText      = document.getElementById('exec-summary-text');
    const accordion     = document.getElementById('agent-accordion');
    const btnPdf        = document.getElementById('btn-pdf');
    const agentProgress = document.getElementById('agent-progress');
    const findingsTotal = document.getElementById('findings-count-total');

    // Results / History tabs
    const tabResults    = document.getElementById('tab-results');
    const tabHistory    = document.getElementById('tab-history');
    const resultsPaneEl = document.getElementById('results-pane');
    const historyPane   = document.getElementById('history-pane');

    // ── Input Mode Toggle ────────────────────────────────────────
    btnPaste.addEventListener('click', () => {
        mode = 'paste';
        setActiveTab(btnPaste, btnUpload);
        pasteArea.classList.add('active');
        uploadArea.classList.remove('active');
    });

    btnUpload.addEventListener('click', () => {
        mode = 'upload';
        setActiveTab(btnUpload, btnPaste);
        uploadArea.classList.add('active');
        pasteArea.classList.remove('active');
    });

    function setActiveTab(on, off) {
        on.classList.add('active');
        off.classList.remove('active');
    }

    // ── File Upload ──────────────────────────────────────────────
    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', e => {
        e.preventDefault();
        dropZone.style.borderColor = 'var(--accent)';
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.style.borderColor = '';
    });

    dropZone.addEventListener('drop', e => {
        e.preventDefault();
        dropZone.style.borderColor = '';
        if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files[0]) handleFile(fileInput.files[0]);
    });

    btnRemove.addEventListener('click', e => {
        e.stopPropagation();
        selectedFile = null;
        fileInfo.style.display = 'none';
        fileInput.value = '';
    });

    function handleFile(f) {
        selectedFile = f;
        fileNameEl.textContent = f.name;
        fileInfo.style.display = 'flex';
    }

    // ── Results / History Tab Switching ─────────────────────────
    tabResults.addEventListener('click', () => {
        tabResults.classList.add('active');
        tabHistory.classList.remove('active');
        resultsPaneEl.style.display = 'flex';
        historyPane.classList.remove('active');
    });

    tabHistory.addEventListener('click', async () => {
        tabHistory.classList.add('active');
        tabResults.classList.remove('active');
        resultsPaneEl.style.display = 'none';
        historyPane.classList.add('active');
        await loadHistory();
    });

    // ── Keyboard Shortcut: Ctrl+Enter ────────────────────────────
    document.addEventListener('keydown', e => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            triggerRun();
        }
    });

    // ── Score Progress Ring ──────────────────────────────────────
    function setProgress(pct) {
        const circle = document.querySelector('.progress-ring__circle');
        const r = circle.r.baseVal.value;
        const circ = 2 * Math.PI * r;
        circle.style.strokeDasharray = `${circ} ${circ}`;
        circle.style.strokeDashoffset = circ - (pct / 100) * circ;

        let color;
        if (pct >= 80) {
            color = '#10B981';
        } else if (pct >= 50) {
            color = '#F59E0B';
        } else {
            color = '#EF4444';
        }
        circle.setAttribute('stroke', color);
        // Score number stays white — only ring colour changes
    }

    // ── Agent Progress Animation ─────────────────────────────────
    const agentSteps = {
        security:    document.getElementById('step-security'),
        performance: document.getElementById('step-performance'),
        quality:     document.getElementById('step-quality'),
        docs:        document.getElementById('step-docs'),
    };

    let progressInterval = null;

    function startProgressAnimation() {
        const steps = Object.values(agentSteps);
        let idx = 0;
        steps.forEach(s => {
            s.classList.remove('running', 'done');
        });
        agentProgress.classList.add('visible');

        progressInterval = setInterval(() => {
            if (idx > 0) {
                steps[idx - 1].classList.remove('running');
                steps[idx - 1].classList.add('done');
                steps[idx - 1].querySelector('.agent-step-icon').textContent = '✓';
            }
            if (idx < steps.length) {
                steps[idx].classList.add('running');
                idx++;
            } else {
                clearInterval(progressInterval);
            }
        }, 900);
    }

    function stopProgressAnimation(success) {
        clearInterval(progressInterval);
        const steps = Object.values(agentSteps);
        steps.forEach(s => {
            s.classList.remove('running');
            if (success) {
                s.classList.add('done');
                s.querySelector('.agent-step-icon').textContent = '✓';
            }
        });
        setTimeout(() => {
            agentProgress.classList.remove('visible');
        }, 1200);
    }

    // ── Run Analysis ─────────────────────────────────────────────
    function triggerRun() {
        if (btnRun.disabled) return;
        btnRun.click();
    }

    btnRun.addEventListener('click', async () => {
        // UI: loading state
        btnRun.disabled = true;
        document.querySelectorAll('.btn-text').forEach(el => el.style.display = 'none');
        btnLoader.style.display = 'block';

        // Hide report, show skeleton
        emptyState.style.display = 'none';
        reportContent.style.display = 'none';
        skeletonWrap.classList.add('visible');

        // Start agent progress animation
        startProgressAnimation();

        const query = document.getElementById('chat-input').value;
        let report = null;

        try {
            if (mode === 'paste') {
                const res = await fetch('/api/review', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        code: editor.getValue(),
                        query,
                        session_id: sessionId
                    })
                });
                if (!res.ok) throw new Error(await res.text());
                report = await res.json();
            } else {
                if (!selectedFile) {
                    alert('Please select a file first.');
                    return;
                }
                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('query', query);
                fd.append('session_id', sessionId);
                const res = await fetch('/api/review/upload', { method: 'POST', body: fd });
                if (!res.ok) throw new Error(await res.text());
                report = await res.json();
            }

            stopProgressAnimation(true);
            lastReport = report;
            render(report);

        } catch (err) {
            stopProgressAnimation(false);
            skeletonWrap.classList.remove('visible');
            emptyState.style.display = 'flex';
            alert(`❌ Error: ${err.message}`);
        } finally {
            btnRun.disabled = false;
            document.querySelectorAll('.btn-text').forEach(el => el.style.display = 'inline');
            btnLoader.style.display = 'none';
        }
    });

    // ── Render Report ─────────────────────────────────────────────
    function render(report) {
        skeletonWrap.classList.remove('visible');
        emptyState.style.display = 'none';
        reportContent.style.display = 'flex';

        // Score
        scoreVal.textContent = report.overall_score;
        setProgress(report.overall_score);

        // Executive summary
        execText.textContent = report.executive_summary;

        // Total findings count
        const totalFindings = report.reports.reduce((acc, r) => acc + r.findings.length, 0);
        findingsTotal.textContent = `${totalFindings} total finding${totalFindings !== 1 ? 's' : ''}`;

        // Build accordion
        accordion.innerHTML = '';
        report.reports.forEach(rep => buildAccordionItem(rep));
    }

    // ── Accordion Item ────────────────────────────────────────────
    const agentMeta = {
        'Security Review Agent':          { icon: '🔒', color: '#EF4444', bg: 'rgba(239,68,68,0.12)' },
        'Performance & Complexity Agent': { icon: '⚡', color: '#F59E0B', bg: 'rgba(245,158,11,0.12)' },
        'Code Quality Agent':             { icon: '✨', color: '#3B82F6', bg: 'rgba(59,130,246,0.12)' },
        'Docs & Tests Agent':             { icon: '📚', color: '#10B981', bg: 'rgba(16,185,129,0.12)' },
    };

    function buildAccordionItem(rep) {
        const hasCritical = rep.findings.some(f => f.severity === 'critical');
        const hasHigh     = rep.findings.some(f => f.severity === 'high');
        const hasMedium   = rep.findings.some(f => f.severity === 'medium');

        const badgeClass = rep.findings.length === 0
            ? 'clean'
            : hasCritical ? 'critical'
            : hasHigh     ? 'high'
            : hasMedium   ? 'medium' : '';

        const badgeText = rep.findings.length === 0
            ? '✓ Clean'
            : `${rep.findings.length} finding${rep.findings.length !== 1 ? 's' : ''}`;

        const meta = agentMeta[rep.agent_name] || { icon: '🤖', color: '#64748B', bg: 'rgba(100,116,139,0.12)' };

        const item = document.createElement('div');
        item.className = `accordion-item${hasCritical ? ' has-critical' : hasHigh ? ' has-high' : ''}`;

        item.innerHTML = `
            <div class="accordion-header">
                <span class="accordion-title">
                    <span class="agent-icon" style="background:${meta.bg}; color:${meta.color}">${meta.icon}</span>
                    ${rep.agent_name}
                </span>
                <div class="accordion-meta">
                    <span class="findings-badge ${badgeClass}">${badgeText}</span>
                    <svg class="chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="6 9 12 15 18 9"/></svg>
                </div>
            </div>
            <div class="accordion-content">
                <div class="agent-summary">${esc(rep.summary)}</div>
                ${rep.findings.length ? findingsTable(rep.findings) : '<p style="color:var(--text-secondary);font-size:0.88rem;text-align:center;padding:12px">No issues found by this agent 🎉</p>'}
            </div>`;

        const header = item.querySelector('.accordion-header');
        const content = item.querySelector('.accordion-content');
        const chevron = item.querySelector('.chevron');

        header.addEventListener('click', () => {
            const isAlreadyOpen = content.classList.contains('open');

            // Collapse ALL accordion items first (exclusive / one-at-a-time)
            accordion.querySelectorAll('.accordion-content').forEach(c => c.classList.remove('open'));
            accordion.querySelectorAll('.chevron').forEach(c => c.style.transform = '');

            // If this item was closed, open it
            if (!isAlreadyOpen) {
                content.classList.add('open');
                chevron.style.transform = 'rotate(180deg)';
                // Smooth scroll into view so user doesn't need to scroll far
                setTimeout(() => item.scrollIntoView({ behavior: 'smooth', block: 'nearest' }), 50);
            }
        });

        // All items collapsed by default — user opens manually
        accordion.appendChild(item);
    }

    // ── Findings Table ────────────────────────────────────────────
    function findingsTable(findings) {
        const rows = findings.map(f => `
            <tr>
                <td><span class="severity-tag ${f.severity}">${f.severity}</span></td>
                <td><span class="line-no">${f.line_number != null ? `L${f.line_number}` : '—'}</span></td>
                <td>
                    <strong>${esc(f.title)}</strong><br>
                    <small style="color:var(--text-secondary);line-height:1.4">${esc(f.description)}</small>
                </td>
                <td>
                    <div class="finding-sugg" style="position:relative">
                        ${esc(f.suggestion)}
                        <button class="copy-btn" onclick="copyText(this, ${JSON.stringify(f.suggestion)})">Copy</button>
                    </div>
                </td>
            </tr>`).join('');

        return `<table class="findings-table">
            <thead><tr>
                <th style="width:85px">Severity</th>
                <th style="width:50px">Line</th>
                <th>Issue</th>
                <th>Suggestion</th>
            </tr></thead>
            <tbody>${rows}</tbody>
        </table>`;
    }

    // ── History Tab ───────────────────────────────────────────────
    function renderIssueItem(i) {
        let title = '';
        let agent = 'Reviewer Agent';
        let sev = 'MEDIUM';
        let count = 1;

        if (typeof i === 'string') {
            if (i.includes(': ')) {
                const parts = i.split(': ');
                agent = parts[0];
                title = parts.slice(1).join(': ');
            } else {
                title = i;
            }
        } else if (typeof i === 'object' && i !== null) {
            title = i.title || i.name || i.text || i.issue || 'Detected Issue';
            agent = i.agent || 'Reviewer Agent';
            sev = (i.severity || 'MEDIUM').toUpperCase();
            count = i.occurrences || i.count || 1;
        } else {
            title = String(i);
        }

        return `<li style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; padding:10px 14px; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:8px;">
            <div>
                <span class="severity-tag ${sev.toLowerCase()}">${sev}</span>
                <strong style="color:var(--text-primary); margin-left:6px;">${esc(title)}</strong>
                <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:4px;">Reported by ${esc(agent)}</div>
            </div>
            <span class="findings-badge high" style="font-size:0.75rem; padding:3px 8px;">Seen ${count}x</span>
        </li>`;
    }

    function renderLearningItem(l, idx) {
        let text = '';
        let time = '';
        if (typeof l === 'string') {
            text = l;
        } else if (typeof l === 'object' && l !== null) {
            text = l.text || l.note || l.rule || l.message || JSON.stringify(l);
            time = l.timestamp || l.date || '';
        } else {
            text = String(l);
        }

        return `<li style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; padding:10px 14px; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:8px;">
            <div>
                <div style="font-weight:500; color:var(--text-primary);">📌 ${esc(text)}</div>
                ${time ? `<div style="font-size:0.72rem; color:var(--text-secondary); margin-top:3px;">${esc(time)}</div>` : ''}
            </div>
            <button onclick="removeLearning(${idx})" class="btn-icon" style="color:var(--red); padding:4px 8px; font-size:0.85rem; background:rgba(239,68,68,0.1); border-radius:4px;" title="Delete Rule">✕ Remove</button>
        </li>`;
    }

    async function loadHistory() {
        const reviewsEl  = document.getElementById('hist-reviews');
        const issuesEl   = document.getElementById('hist-issues');
        const issuesList = document.getElementById('hist-issues-list');
        const learnsList = document.getElementById('hist-learnings-list');

        try {
            const res = await fetch('/api/history?t=' + Date.now());
            if (!res.ok) throw new Error('Failed to fetch history');
            const data = await res.json();

            reviewsEl.textContent = data.past_reviews_count ?? 0;
            issuesEl.textContent  = (data.recurring_issues ?? []).length;

            // Recurring issues (Structured)
            const issues = data.recurring_issues ?? [];
            if (issues.length > 0) {
                issuesList.innerHTML = issues.map(i => renderIssueItem(i)).join('');
            } else {
                issuesList.innerHTML = '<div class="history-empty">No recurring issues detected yet.</div>';
            }

            // Learnings (Timestamped & Deletable)
            const learns = data.learnings ?? [];
            if (learns.length > 0) {
                learnsList.innerHTML = learns.map((l, idx) => renderLearningItem(l, idx)).join('');
            } else {
                learnsList.innerHTML = '<div class="history-empty">Use "remember …" in the query box to save rules & guidelines.</div>';
            }

        } catch (e) {
            issuesList.innerHTML = `<div class="history-empty" style="color:var(--red)">Could not load history: ${e.message}</div>`;
        }
    }

    window.removeLearning = function(index) {
        // Remove any existing modal first
        const existing = document.getElementById('delete-modal-overlay');
        if (existing) existing.remove();

        // Create full-screen centered modal overlay
        const overlay = document.createElement('div');
        overlay.id = 'delete-modal-overlay';
        overlay.style.cssText = `
            position:fixed; inset:0; z-index:9999;
            background:rgba(0,0,0,0.6); backdrop-filter:blur(4px);
            display:flex; align-items:center; justify-content:center;
            animation: fadeInOverlay 0.15s ease;
        `;

        overlay.innerHTML = `
            <div style="
                background:#111827; border:1px solid rgba(239,68,68,0.4);
                border-radius:14px; padding:28px 32px; max-width:400px; width:90%;
                box-shadow:0 24px 60px rgba(0,0,0,0.7);
                animation: slideDown 0.18s ease;
                text-align:center;
            ">
                <div style="font-size:2rem; margin-bottom:12px;">🗑️</div>
                <h3 style="color:#F9FAFB; font-size:1.05rem; margin:0 0 8px;">Delete Learned Rule?</h3>
                <p style="color:#9CA3AF; font-size:0.85rem; margin:0 0 22px; line-height:1.5;">
                    This rule will be permanently removed from long-term memory.
                </p>
                <div style="display:flex; gap:10px; justify-content:center;">
                    <button onclick="confirmRemoveLearning(${index})" style="
                        padding:8px 22px; font-size:0.88rem; font-weight:600;
                        background:#DC2626; color:#fff;
                        border:none; border-radius:7px; cursor:pointer;
                        transition:background 0.15s;" 
                        onmouseover="this.style.background='#B91C1C'"
                        onmouseout="this.style.background='#DC2626'">
                        Yes, Delete
                    </button>
                    <button onclick="document.getElementById('delete-modal-overlay').remove()" style="
                        padding:8px 22px; font-size:0.88rem; font-weight:600;
                        background:rgba(255,255,255,0.07); color:#D1D5DB;
                        border:1px solid rgba(255,255,255,0.12); border-radius:7px; cursor:pointer;
                        transition:background 0.15s;"
                        onmouseover="this.style.background='rgba(255,255,255,0.12)'"
                        onmouseout="this.style.background='rgba(255,255,255,0.07)'">
                        Cancel
                    </button>
                </div>
            </div>`;

        // Click backdrop to dismiss
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) overlay.remove();
        });

        document.body.appendChild(overlay);
    };

    window.confirmRemoveLearning = async function(index) {
        const overlay = document.getElementById('delete-modal-overlay');
        if (overlay) overlay.remove();
        try {
            const res = await fetch(`/api/memory/learnings/${index}`, { method: 'DELETE' });
            if (res.ok) loadHistory();
        } catch (e) {
            const learnsList = document.getElementById('hist-learnings-list');
            const err = document.createElement('div');
            err.style.cssText = 'color:#EF4444;font-size:0.82rem;padding:6px 12px;';
            err.textContent = 'Could not delete: ' + e.message;
            learnsList.prepend(err);
            setTimeout(() => err.remove(), 3000);
        }
    };




    // ── PDF Export ────────────────────────────────────────────────
    btnPdf.addEventListener('click', () => {
        btnPdf.textContent = '⏳ Generating…';
        btnPdf.disabled = true;
        const win = window.open('/api/review/pdf', '_blank');
        if (win) {
            setTimeout(() => {
                btnPdf.textContent = '↓ Export PDF';
                btnPdf.disabled = false;
            }, 2500);
        } else {
            btnPdf.textContent = '↓ Export PDF';
            btnPdf.disabled = false;
        }
    });

    // ── Utilities ─────────────────────────────────────────────────
    function esc(s) {
        if (s === null || s === undefined) return '';
        if (typeof s === 'object') {
            if (s.title) s = s.title;
            else if (s.text) s = s.text;
            else if (s.name) s = s.name;
            else if (s.message) s = s.message;
            else if (s.note) s = s.note;
            else s = JSON.stringify(s);
        }
        return String(s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

});

// Global: copy-to-clipboard (accessible from inline onclick)
window.copyText = function(btn, text) {
    navigator.clipboard.writeText(text).then(() => {
        const original = btn.textContent;
        btn.textContent = '✓ Copied';
        btn.style.background = 'var(--green)';
        btn.style.color = '#fff';
        setTimeout(() => {
            btn.textContent = original;
            btn.style.background = '';
            btn.style.color = '';
        }, 1800);
    }).catch(() => {
        btn.textContent = 'Failed';
    });
};
