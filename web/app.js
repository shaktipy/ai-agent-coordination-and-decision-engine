// app.js — Nexus Code Reviewer Dashboard

document.addEventListener('DOMContentLoaded', () => {
    // ── State ────────────────────────────────────────────────────
    window.mode = 'paste';
    let selectedFile = null;
    window.lastReport = null;
    let supabaseClient = null;

    // ── Theme Toggle ─────────────────────────────────────────────
    const btnThemeToggle = document.getElementById('btn-theme-toggle');
    const themeStorageKey = 'nexus_theme_v2';
    const isDarkMode = localStorage.getItem(themeStorageKey) === 'dark';
    
    function applyTheme(dark) {
        if (dark) {
            document.body.classList.add('dark-mode');
            if(btnThemeToggle) btnThemeToggle.innerHTML = '☀️ Light';
        } else {
            document.body.classList.remove('dark-mode');
            if(btnThemeToggle) btnThemeToggle.innerHTML = '🌙 Dark';
        }
    }
    
    // Apply initial theme
    applyTheme(isDarkMode);

    if (btnThemeToggle) {
        btnThemeToggle.addEventListener('click', () => {
            const isDarkNow = document.body.classList.contains('dark-mode');
            applyTheme(!isDarkNow);
            localStorage.setItem(themeStorageKey, !isDarkNow ? 'dark' : 'light');
            if (editor) {
                // Adjust CodeMirror theme based on Dark/Light if needed, or leave darcula
                // editor.setOption('theme', !isDarkNow ? 'darcula' : 'default');
            }
        });
    }

    function initSupabase() {
        const url = (typeof CONFIG !== 'undefined') ? CONFIG.SUPABASE_URL : null;
        const key = (typeof CONFIG !== 'undefined') ? CONFIG.SUPABASE_KEY : null;
        const isPlaceholder = !url || !key
            || url.includes('YOUR_PROJECT_ID')
            || key.includes('YOUR_ANON_KEY_HERE');
        if (!isPlaceholder) {
            try {
                supabaseClient = supabase.createClient(url, key);
                console.log('Supabase client initialized from config.js!');
            } catch (e) {
                console.error('Failed to initialize Supabase client:', e);
                supabaseClient = null;
            }
        } else {
            supabaseClient = null;
        }
    }

    async function getAccessToken() {
        if (!supabaseClient) return null;
        try {
            const { data: { session } } = await supabaseClient.auth.getSession();
            return session ? session.access_token : null;
        } catch (e) {
            return null;
        }
    }

    async function authFetch(url, options = {}) {
        const token = await getAccessToken();
        const headers = new Headers(options.headers || {});
        if (token) {
            headers.set('Authorization', `Bearer ${token}`);
        }
        const res = await fetch(url, { ...options, headers });
        if (res.status === 401 && typeof showAuth === 'function') {
            showAuth();
        }
        return res;
    }
    window.authFetch = authFetch;

    // ── Session ID ───────────────────────────────────────────────
    let sessionId = localStorage.getItem('review_session_id');
    if (!sessionId) {
        sessionId = 'session_' + Math.random().toString(36).substring(2, 9);
        localStorage.setItem('review_session_id', sessionId);
    }
    window.sessionId = sessionId;

    // ── CodeMirror Editor ────────────────────────────────────────
    const CM_MODE_MAP = {
        python:     'python',
        javascript: 'javascript',
        typescript: 'javascript',
        java:       'text/x-java',
        cpp:        'text/x-c++src',
        c:          'text/x-csrc',
        go:         'text/x-go',
        rust:       'rust',
        csharp:     'text/x-csharp',
        php:        'php',
        ruby:       'ruby',
    };

    window.editor = CodeMirror.fromTextArea(document.getElementById('code-editor'), {
        mode: 'python',
        theme: 'darcula',
        lineNumbers: true,
        indentUnit: 4,
        extraKeys: {
            'Ctrl-Enter': () => triggerRun()
        }
    });
    const editor = window.editor;
    editor.setValue(
        `# Example: paste your Python code here\n\ndef vulnerable_fn(data):\n    api_key = "sk-ABCDEFGH1234567890"\n    eval(data)                         # unsafe\n    for i in range(1000):\n        for j in range(1000):          # O(n²) nested loop\n            pass\n`
    );
    setTimeout(() => editor.refresh(), 0);

    // ── Language Detection (Live, for Paste Mode) ────────────────
    const langSelector   = document.getElementById('lang-selector');
    const langBadgeEl    = document.getElementById('lang-detected-badge');
    const langBadgeText  = document.getElementById('lang-badge-text');

    const LANG_NAMES = {
        auto:       'Auto-Detect',
        python:     '🐍 Python',
        javascript: '🟨 JavaScript',
        typescript: '🔷 TypeScript',
        java:       '☕ Java',
        cpp:        '⚙️ C/C++',
        c:          '⚙️ C',
        go:         '🐹 Go',
        rust:       '🦀 Rust',
        csharp:     '💠 C#',
        php:        '🐘 PHP',
        ruby:       '💎 Ruby',
    };

    let _detectTimeout = null;
    let _detectedLang  = 'python';

    function clientDetectLang(code) {
        if (!code || code.trim().length < 10) return null;
        if (/^\s*(def |class |import |from \w+ import|if __name__)/m.test(code)) return 'python';
        if (/^\s*(import React|const |let |var |function |console\.log|export default)/m.test(code)) return 'javascript';
        if (/^\s*(interface |type [A-Z]|:\s*(string|number|boolean|any))/m.test(code)) return 'typescript';
        if (/^\s*(public class |import java\.|System\.out\.println)/m.test(code)) return 'java';
        if (/^\s*(#include <|std::|int main\(|cout <<)/m.test(code)) return 'cpp';
        if (/^\s*(package main|func |import \(|fmt\.Println)/m.test(code)) return 'go';
        if (/^\s*(fn main|let mut |use std::|println!)/m.test(code)) return 'rust';
        if (/^\s*(using System;|namespace |Console\.WriteLine)/m.test(code)) return 'csharp';
        if (/^\s*(<\?php|\$this->|echo )/m.test(code)) return 'php';
        return null;
    }

    function applyLang(lang) {
        _detectedLang = lang || 'python';
        const cmMode = CM_MODE_MAP[_detectedLang] || 'python';
        editor.setOption('mode', cmMode);
        const displayName = LANG_NAMES[_detectedLang] || _detectedLang;
        langBadgeText.textContent = '✓ ' + displayName;
        langBadgeEl.classList.remove('detecting');
    }

    // When user manually picks a language
    langSelector.addEventListener('change', () => {
        const val = langSelector.value;
        if (val === 'auto') {
            const detected = clientDetectLang(editor.getValue());
            applyLang(detected || 'python');
            langBadgeText.textContent = '🔍 Auto: ' + (LANG_NAMES[detected || 'python'] || 'Python');
        } else {
            applyLang(val);
        }
    });

    // Live detection on code change (debounced 600ms)
    editor.on('change', () => {
        if (langSelector.value !== 'auto') return;
        clearTimeout(_detectTimeout);
        langBadgeText.textContent = 'Detecting…';
        langBadgeEl.classList.add('detecting');
        _detectTimeout = setTimeout(() => {
            const detected = clientDetectLang(editor.getValue());
            if (detected) {
                applyLang(detected);
                langBadgeText.textContent = '🔍 Auto: ' + (LANG_NAMES[detected] || detected);
            } else {
                applyLang('python');
                langBadgeText.textContent = '🔍 Auto: Python';
            }
        }, 600);
    });

    // ── DOM References ───────────────────────────────────────────
    const btnPaste      = document.getElementById('btn-mode-paste');
    const btnUpload     = document.getElementById('btn-mode-upload');
    const pasteArea     = document.getElementById('paste-area');
    const githubArea    = document.getElementById('github-area');
    const btnGithub     = document.getElementById('btn-mode-github');
    const repoUrlInput  = document.getElementById('github-repo-url');
    const hiddenFilePathInput = document.getElementById('github-file-path-hidden');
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
        window.mode = 'paste'; mode = window.mode;
        setActiveTab(btnPaste, btnUpload);
        if(btnGithub) btnGithub.classList.remove('active');
        pasteArea.classList.add('active');
        uploadArea.classList.remove('active');
        if(githubArea) {
            githubArea.classList.remove('active');
            githubArea.style.display = 'none';
        }
        pasteArea.style.display = '';
        uploadArea.style.display = 'none';
    });

    btnUpload.addEventListener('click', () => {
        window.mode = 'upload'; mode = window.mode;
        setActiveTab(btnUpload, btnPaste);
        if(btnGithub) btnGithub.classList.remove('active');
        uploadArea.classList.add('active');
        pasteArea.classList.remove('active');
        if(githubArea) {
            githubArea.classList.remove('active');
            githubArea.style.display = 'none';
        }
        uploadArea.style.display = '';
        pasteArea.style.display = 'none';
    });
    
    if(btnGithub) {
        btnGithub.addEventListener('click', () => {
            window.mode = 'github'; mode = window.mode;
            btnGithub.classList.add('active');
            btnPaste.classList.remove('active');
            btnUpload.classList.remove('active');
            if(githubArea) {
                githubArea.classList.add('active');
                githubArea.style.display = '';
            }
            pasteArea.classList.remove('active');
            uploadArea.classList.remove('active');
            pasteArea.style.display = 'none';
            uploadArea.style.display = 'none';
        });
    }

    function setActiveTab(on, off) {
        on.classList.add('active');
        off.classList.remove('active');
    }

    // ── GitHub Repo File Fetching ────────────────────────────────
    let repoFetchTimeout = null;
    let allFetchedFiles = [];
    const githubFilesContainer = document.getElementById('github-files-container');
    const githubFilesList = document.getElementById('github-files-list');
    const githubFileSearch = document.getElementById('github-file-search');
    const githubFetchStatus = document.getElementById('github-fetch-status');
    const githubSelectedBadge = document.getElementById('github-selected-file');
    const githubSelectedFileName = document.getElementById('github-selected-file-name');
    const btnRemoveGithubFile = document.getElementById('btn-remove-github-file');

    if (repoUrlInput) {
        repoUrlInput.addEventListener('input', () => {
            clearTimeout(repoFetchTimeout);
            githubFetchStatus.textContent = '';
            githubFilesContainer.style.display = 'none';
            githubSelectedBadge.style.display = 'none';
            if (hiddenFilePathInput) hiddenFilePathInput.value = '';
            
            const val = repoUrlInput.value.trim();
            if (!val) return;
            
            githubFetchStatus.textContent = 'Typing...';
            repoFetchTimeout = setTimeout(() => {
                fetchRepoFiles(val);
            }, 800);
        });
        
        repoUrlInput.addEventListener('blur', () => {
             // In case they paste and click away immediately
             if (repoUrlInput.value.trim() && !allFetchedFiles.length) {
                 clearTimeout(repoFetchTimeout);
                 fetchRepoFiles(repoUrlInput.value.trim());
             }
        });
    }

    async function fetchRepoFiles(repoUrl) {
        githubFetchStatus.textContent = 'Fetching files...';
        githubFilesContainer.style.display = 'none';
        allFetchedFiles = [];
        
        try {
            const res = await window.authFetch('/api/github-repo-files', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ repo_url: repoUrl })
            });
            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.detail || 'Failed to fetch files');
            }
            const data = await res.json();
            allFetchedFiles = data.files;
            
            githubFetchStatus.textContent = `Found ${allFetchedFiles.length} files (Branch: ${data.branch})`;
            renderGithubFiles(allFetchedFiles);
            githubFilesContainer.style.display = 'block';
            
        } catch (e) {
            githubFetchStatus.textContent = 'Error: ' + e.message;
        }
    }

    function renderGithubFiles(files) {
        githubFilesList.innerHTML = '';
        files.forEach(path => {
            const li = document.createElement('li');
            li.textContent = path;
            li.style.padding = '8px 10px';
            li.style.cursor = 'pointer';
            li.style.borderBottom = '1px solid var(--border-color)';
            li.style.fontSize = '0.82rem';
            li.style.color = 'var(--text-primary)';
            
            li.addEventListener('mouseover', () => {
                li.style.background = 'rgba(74,222,128,0.1)';
            });
            li.addEventListener('mouseout', () => {
                li.style.background = 'transparent';
            });
            
            li.addEventListener('click', () => {
                if (hiddenFilePathInput) hiddenFilePathInput.value = path;
                githubSelectedFileName.textContent = path;
                githubSelectedBadge.style.display = 'flex';
                githubFilesContainer.style.display = 'none';
            });
            githubFilesList.appendChild(li);
        });
    }

    if (githubFileSearch) {
        githubFileSearch.addEventListener('input', () => {
            const term = githubFileSearch.value.toLowerCase();
            const filtered = allFetchedFiles.filter(f => f.toLowerCase().includes(term));
            renderGithubFiles(filtered);
        });
    }

    if (btnRemoveGithubFile) {
        btnRemoveGithubFile.addEventListener('click', (e) => {
            e.stopPropagation();
            if (hiddenFilePathInput) hiddenFilePathInput.value = '';
            githubSelectedBadge.style.display = 'none';
            githubFilesContainer.style.display = 'block';
        });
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

    // ── Language Mismatch Toast ───────────────────────────────────
    // Inject toast DOM once
    const _toast = document.createElement('div');
    _toast.className = 'lang-toast';
    _toast.innerHTML = `
        <span class="lang-toast-icon">⚠️</span>
        <div class="lang-toast-body">
            <div class="lang-toast-title">Wrong Language Selected!</div>
            <div class="lang-toast-msg" id="lang-toast-msg"></div>
        </div>
        <button class="lang-toast-close" id="lang-toast-close">✕</button>`;
    document.body.appendChild(_toast);
    let _toastTimer = null;

    document.getElementById('lang-toast-close').addEventListener('click', () => hideLangToast());

    function showLangMismatchToast(detectedLang, selectedLang) {
        const detectedName = LANG_NAMES[detectedLang] || detectedLang;
        const selectedName = LANG_NAMES[selectedLang] || selectedLang;
        document.getElementById('lang-toast-msg').textContent =
            `Your code looks like ${detectedName}, but you have selected ${selectedName}. Please select the correct language or check your code.`;
        _toast.classList.add('show');
        // Shake the parent row (native <select> ignores border/shadow CSS)
        const selectorRow = langSelector.closest('.lang-selector-row') || langSelector.parentElement;
        selectorRow.classList.add('lang-selector-error');
        clearTimeout(_toastTimer);
        _toastTimer = setTimeout(() => hideLangToast(), 6000);
    }

    function hideLangToast() {
        _toast.classList.remove('show');
        const selectorRow = langSelector.closest('.lang-selector-row') || langSelector.parentElement;
        selectorRow.classList.remove('lang-selector-error');
        clearTimeout(_toastTimer);
    }

    // ── Run Analysis ─────────────────────────────────────────────
    function triggerRun() {
        if (btnRun.disabled) return;
        btnRun.click();
    }

    btnRun.addEventListener('click', async () => {

        // ── Language Mismatch Guard (paste mode only) ────────────
        if (window.mode === 'paste') {
            const selectedVal = langSelector.value;
            // Only validate when user has explicitly picked a language (not 'auto')
            if (selectedVal !== 'auto') {
                const code = editor.getValue();
                const detected = clientDetectLang(code);
                // If we have a confident detection AND it doesn't match selection → block
                if (detected && detected !== selectedVal) {
                    showLangMismatchToast(detected, selectedVal);
                    return; // ← stop analysis, don't waste tokens
                }
            }
        }
        hideLangToast(); // clear any stale toast on successful run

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
            if (window.mode === 'paste') {
                // Build a pseudo-filename from detected language for backend hint
                const langExtMap = {
                    python: 'snippet.py', javascript: 'snippet.js', typescript: 'snippet.ts',
                    java: 'Snippet.java', cpp: 'snippet.cpp', c: 'snippet.c',
                    go: 'snippet.go', rust: 'snippet.rs', csharp: 'Snippet.cs',
                    php: 'snippet.php', ruby: 'snippet.rb'
                };
                const filenameHint = langExtMap[_detectedLang] || 'snippet.py';
                const pastedCode = editor.getValue();
                window.lastReviewedCode = pastedCode;
                const res = await window.authFetch('/api/review', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        code: pastedCode,
                        filename: filenameHint,
                        query,
                        session_id: sessionId
                    })
                });
                if (!res.ok) throw new Error(await res.text());
                report = await res.json();
            } else if (window.mode === 'upload') {
                if (!selectedFile) {
                    alert('Please select a file first.');
                    return;
                }
                window.lastReviewedCode = await selectedFile.text();
                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('query', query);
                fd.append('session_id', sessionId);
                const res = await window.authFetch('/api/review/upload', { method: 'POST', body: fd });
                if (!res.ok) throw new Error(await res.text());
                report = await res.json();
            } else if (window.mode === 'github') {
                const repoUrl = repoUrlInput.value.trim();
                const filePath = hiddenFilePathInput.value.trim();
                if (!repoUrl) {
                    alert('Please provide a GitHub Repository URL.');
                    return;
                }
                if (!filePath) {
                    alert('Please fetch and select a file to review from the list.');
                    return;
                }
                const res = await window.authFetch('/api/github-review', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        repo_url: repoUrl,
                        file_path: filePath,
                        query: query,
                        session_id: sessionId
                    })
                });
                if (!res.ok) throw new Error(await res.text());
                report = await res.json();
            }

            stopProgressAnimation(true);
            window.lastReport = report; lastReport = report;
            render(report);

            if (supabaseClient) {
                try {
                    // Sync review to Supabase
                    await supabaseClient.from('nexus_reviews').insert([{
                        session_id: window.sessionId || localStorage.getItem('review_session_id') || 'default_session',
                        code: mode === 'paste' ? editor.getValue() : (selectedFile ? selectedFile.name : 'Uploaded File'),
                        query: query,
                        overall_score: report.overall_score,
                        executive_summary: report.executive_summary,
                        full_report: report,
                        created_at: new Date().toISOString()
                    }]);

                    // If user requested to "remember" something, sync learning to Supabase
                    const rememberNote = extractRememberNote(query);
                    if (rememberNote) {
                        await supabaseClient.from('nexus_learnings').insert([{
                            session_id: window.sessionId || localStorage.getItem('review_session_id') || 'default_session',
                            note: rememberNote,
                            created_at: new Date().toISOString()
                        }]);
                    }
                } catch (sbErr) {
                    console.error('Failed to sync to Supabase:', sbErr);
                }
            }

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

        // Score & Dynamic Graph
        scoreVal.textContent = report.overall_score;
        setProgress(report.overall_score);
        renderDynamicGraph(report);

        // Executive summary
        execText.textContent = report.executive_summary;

        // Total findings count
        const totalFindings = report.reports.reduce((acc, r) => acc + r.findings.length, 0);
        findingsTotal.textContent = `${totalFindings} total finding${totalFindings !== 1 ? 's' : ''}`;

        // Build accordion
        accordion.innerHTML = '';
        report.reports.forEach(rep => buildAccordionItem(rep));
        
        // Show remediation section
        const remSection = document.getElementById('remediation-section');
        if (remSection) {
            remSection.style.display = 'block';
        }
    }

    // ── Dynamic Graph Visualizer ─────────────────────────────────
    function renderDynamicGraph(report) {
        const score = report.overall_score;
        const isGreen = score >= 75;
        const mainColor = isGreen ? '#10B981' : '#EF4444';

        const graphCard = document.getElementById('graph-card');
        const statusBadge = document.getElementById('graph-status-badge');
        const scoreSubtext = document.getElementById('score-subtext');

        if (graphCard) {
            graphCard.className = `graph-card ${isGreen ? 'theme-green' : 'theme-red'}`;
        }
        if (statusBadge) {
            statusBadge.className = `graph-status-badge ${isGreen ? 'badge-green' : 'badge-red'}`;
            statusBadge.textContent = isGreen ? `HEALTHY (${score}/100)` : `CRITICAL (${score}/100)`;
        }
        if (scoreSubtext) {
            scoreSubtext.textContent = isGreen ? 'Score ≥ 75 (Passing)' : 'Score < 75 (Action Required)';
            scoreSubtext.style.color = mainColor;
        }

        // Calculate per-agent scores & severity counts
        const agentScores = [];
        const severityCounts = { critical: 0, high: 0, medium: 0, low: 0, info: 0 };

        report.reports.forEach(rep => {
            let deductions = 0;
            rep.findings.forEach(f => {
                const sev = f.severity.toLowerCase();
                if (severityCounts[sev] !== undefined) severityCounts[sev]++;
                if (sev === 'critical') deductions += 15;
                else if (sev === 'high') deductions += 8;
                else if (sev === 'medium') deductions += 4;
                else if (sev === 'low') deductions += 1;
            });
            const agentScore = Math.max(0, Math.min(100, 100 - deductions));
            agentScores.push({
                name: rep.agent_name.replace(' Review Agent', '').replace(' Agent', '').replace(' & Complexity', ''),
                score: agentScore,
                findingsCount: rep.findings.length
            });
        });

        // Populate Dimension Check Bars
        const checksBarsContainer = document.getElementById('graph-checks-bars');
        if (checksBarsContainer) {
            checksBarsContainer.innerHTML = agentScores.map(item => {
                const itemIsGreen = item.score >= 75;
                const barColor = itemIsGreen ? '#10B981' : '#EF4444';
                return `
                    <div class="check-bar-item">
                        <div class="check-bar-header">
                            <span>${esc(item.name)}</span>
                            <span style="color: ${barColor}">${item.score}%</span>
                        </div>
                        <div class="check-bar-bg">
                            <div class="check-bar-fill" style="width: ${item.score}%; background: ${barColor};"></div>
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Populate Severity Badges
        const severityBadgesContainer = document.getElementById('graph-severity-badges');
        if (severityBadgesContainer) {
            severityBadgesContainer.innerHTML = `
                <div class="sev-badge critical">Critical: ${severityCounts.critical}</div>
                <div class="sev-badge high">High: ${severityCounts.high}</div>
                <div class="sev-badge medium">Medium: ${severityCounts.medium}</div>
                <div class="sev-badge low">Low: ${severityCounts.low}</div>
            `;
        }

        // Modal integration
        setupGraphModal(report, agentScores, severityCounts, isGreen, mainColor);
    }

    function setupGraphModal(report, agentScores, severityCounts, isGreen, mainColor) {
        const btnExpand = document.getElementById('btn-expand-graph');
        const btnClose = document.getElementById('btn-close-graph-modal');
        const overlay = document.getElementById('graph-modal-overlay');

        if (!overlay) return;

        if (btnExpand) {
            btnExpand.onclick = () => {
                overlay.style.display = 'flex';
                // Render high-res gauge & modal breakdown
                const modalVal = document.getElementById('modal-score-val');
                const modalCircle = document.getElementById('modal-gauge-circle');
                const modalStatusPill = document.getElementById('modal-status-pill');

                if (modalVal) modalVal.textContent = report.overall_score;
                if (modalCircle) {
                    const r = 50;
                    const circ = 2 * Math.PI * r;
                    modalCircle.style.strokeDasharray = `${circ} ${circ}`;
                    modalCircle.style.strokeDashoffset = circ - (report.overall_score / 100) * circ;
                    modalCircle.setAttribute('stroke', mainColor);
                }
                if (modalStatusPill) {
                    modalStatusPill.textContent = isGreen ? 'PASSED (75+ Score)' : 'ACTION REQUIRED (<75 Score)';
                    modalStatusPill.style.background = isGreen ? 'rgba(16, 185, 129, 0.2)' : 'rgba(239, 68, 68, 0.2)';
                    modalStatusPill.style.color = mainColor;
                }

                // Modal checks bars
                const modalBars = document.getElementById('modal-checks-bars');
                if (modalBars) {
                    modalBars.innerHTML = agentScores.map(item => `
                        <div class="check-bar-item" style="margin-bottom:10px">
                            <div class="check-bar-header">
                                <span>${esc(item.name)}</span>
                                <span style="color: ${item.score >= 75 ? '#10B981' : '#EF4444'}">${item.score}%</span>
                            </div>
                            <div class="check-bar-bg" style="height:10px">
                                <div class="check-bar-fill" style="width: ${item.score}%; background: ${item.score >= 75 ? '#10B981' : '#EF4444'};"></div>
                            </div>
                        </div>
                    `).join('');
                }

                // Modal severity chart
                const modalSevChart = document.getElementById('modal-severity-chart');
                if (modalSevChart) {
                    modalSevChart.innerHTML = `
                        <div class="severity-chart-row" style="border-left:4px solid #EF4444"><span>Critical Issues</span><span style="color:#EF4444">${severityCounts.critical}</span></div>
                        <div class="severity-chart-row" style="border-left:4px solid #F59E0B"><span>High Severity</span><span style="color:#F59E0B">${severityCounts.high}</span></div>
                        <div class="severity-chart-row" style="border-left:4px solid #3B82F6"><span>Medium Severity</span><span style="color:#3B82F6">${severityCounts.medium}</span></div>
                        <div class="severity-chart-row" style="border-left:4px solid #10B981"><span>Low Severity</span><span style="color:#10B981">${severityCounts.low}</span></div>
                    `;
                }

                // Render Visual Chart using Chart.js
                const canvas = document.getElementById('modal-chart-canvas');
                if (canvas && window.Chart) {
                    if (window.modalChartInstance) {
                        window.modalChartInstance.destroy();
                    }
                    const ctx = canvas.getContext('2d');

                    const labels = agentScores.map(a => a.name);
                    const scoresData = agentScores.map(a => a.score);
                    const findingsData = agentScores.map(a => a.findingsCount);

                    const barBgColor = isGreen ? 'rgba(16, 185, 129, 0.7)' : 'rgba(239, 68, 68, 0.7)';
                    const barBorderColor = isGreen ? '#10B981' : '#EF4444';


                    window.currentChartData = {
                        labels: labels,
                        scoresData: scoresData,
                        findingsData: findingsData,
                        barBgColor: barBgColor,
                        barBorderColor: barBorderColor
                    };
                    
                    window.renderModalChart = function(type) {
                        const canvas = document.getElementById('modal-chart-canvas');
                        if (!canvas) return;
                        const ctx = canvas.getContext('2d');
                        if (window.modalChartInstance) {
                            window.modalChartInstance.destroy();
                        }
                        
                        const d = window.currentChartData;
                        const isDarkNow = document.body.classList.contains('dark-mode');
                        const gridColor = isDarkNow ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.15)';
                        const labelColor = isDarkNow ? '#94A3B8' : '#475569';
                        
                        if (type === 'radar') {
                            window.modalChartInstance = new window.Chart(ctx, {
                                type: 'radar',
                                data: {
                                    labels: d.labels,
                                    datasets: [
                                        {
                                            label: 'Score (%)',
                                            data: d.scoresData,
                                            backgroundColor: 'rgba(16, 185, 129, 0.4)',
                                            borderColor: '#10B981',
                                            pointBackgroundColor: '#10B981',
                                            pointBorderColor: '#fff',
                                            pointHoverBackgroundColor: '#fff',
                                            pointHoverBorderColor: '#10B981'
                                        }
                                    ]
                                },
                                options: {
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    scales: {
                                        r: {
                                            angleLines: { color: gridColor },
                                            grid: { color: gridColor, circular: true },
                                            pointLabels: { color: labelColor, font: { family: 'Outfit', size: 12 } },
                                            ticks: { display: false, min: 0, max: 100 }
                                        }
                                    },
                                    plugins: {
                                        legend: { labels: { color: labelColor } }
                                    }
                                }
                            });
                        } else {
                            window.modalChartInstance = new window.Chart(ctx, {
                                type: 'bar',
                                data: {
                            labels: labels,
                            datasets: [
                                {
                                    label: 'Dimension Check Score (%)',
                                    data: scoresData,
                                    backgroundColor: d.barBgColor,
                                    borderColor: d.barBorderColor,
                                    borderWidth: 2,
                                    borderRadius: 6,
                                    yAxisID: 'y'
                                },
                                {
                                    label: 'Detected Issues Count',
                                    data: findingsData,
                                    backgroundColor: 'rgba(245, 158, 11, 0.7)',
                                    borderColor: '#F59E0B',
                                    borderWidth: 2,
                                    borderRadius: 6,
                                    yAxisID: 'y1'
                                }
                            ]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: {
                                    labels: { color: labelColor, font: { family: 'Outfit', size: 12, weight: '600' } }
                                },
                                tooltip: {
                                    backgroundColor: isDarkNow ? '#0F172A' : '#FFFFFF',
                                    titleColor: isDarkNow ? '#F8FAFC' : '#0F172A',
                                    bodyColor: isDarkNow ? '#CBD5E1' : '#334155',
                                    borderColor: d.barBorderColor,
                                    borderWidth: 1
                                }
                            },
                            scales: {
                                x: {
                                    ticks: { color: labelColor, font: { family: 'Outfit', size: 11, weight: '600' } },
                                    grid: { color: gridColor }
                                },
                                y: {
                                    type: 'linear',
                                    display: true,
                                    position: 'left',
                                    min: 0,
                                    max: 100,
                                    ticks: { color: labelColor, font: { family: 'Outfit' } },
                                    grid: { color: gridColor },
                                    title: { display: true, text: 'Check Score (%)', color: labelColor }
                                },
                                y1: {
                                    type: 'linear',
                                    display: true,
                                    position: 'right',
                                    min: 0,
                                    suggestedMax: 10,
                                    grid: { drawOnChartArea: false },
                                    ticks: { color: '#F59E0B', font: { family: 'Outfit' } },
                                    title: { display: true, text: 'Issues Count', color: '#F59E0B' }
                                }
                            }
                        }
                            });
                        }
                    };
                    window.renderModalChart('bar');
                    
                    const btnBar = document.getElementById('btn-show-bar');
                    const btnRadar = document.getElementById('btn-show-radar');
                    const toggleContainer = document.getElementById('graph-toggle-container');
                    
                    if (toggleContainer) {
                        if (labels.length > 1) {
                            toggleContainer.style.display = 'flex';
                        } else {
                            toggleContainer.style.display = 'none';
                        }
                    }
                    
                    if (btnBar && btnRadar) {
                        btnBar.classList.add('active');
                        btnRadar.classList.remove('active');
                        btnBar.onclick = () => {
                            btnBar.classList.add('active');
                            btnRadar.classList.remove('active');
                            window.renderModalChart('bar');
                        };
                        btnRadar.onclick = () => {
                            btnRadar.classList.add('active');
                            btnBar.classList.remove('active');
                            window.renderModalChart('radar');
                        };
                    }
                }
                document.body.style.overflow = 'hidden';
            };
        }

        const closeModal = () => {
            overlay.style.display = 'none';
            document.body.style.overflow = '';
        };

        if (btnClose) {
            btnClose.onclick = closeModal;
        }

        overlay.onclick = (e) => {
            if (e.target === overlay) closeModal();
        };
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

        // ── Load Past Review Sessions ────────────────────────────
        await loadPastReviews();

        if (supabaseClient) {
            try {
                // Fetch reviews from Supabase
                const { data: reviews, error: rErr } = await supabaseClient
                    .from('nexus_reviews')
                    .select('*')
                    .eq('session_id', sessionId)
                    .order('created_at', { ascending: false });

                if (rErr) throw rErr;

                // Fetch learnings from Supabase
                const { data: learnings, error: lErr } = await supabaseClient
                    .from('nexus_learnings')
                    .select('*')
                    .eq('session_id', sessionId)
                    .order('created_at', { ascending: false });

                if (lErr) throw lErr;

                reviewsEl.textContent = reviews.length;

                // Calculate recurring issues or findings from reviews
                const allFindings = [];
                reviews.forEach(rev => {
                    const repData = rev.full_report;
                    if (repData && repData.reports) {
                        repData.reports.forEach(rep => {
                            if (rep.findings) {
                                rep.findings.forEach(f => {
                                    allFindings.push(`${rep.agent_name}: ${f.title}`);
                                });
                            }
                        });
                    }
                });

                // Count frequencies of findings
                const freq = {};
                allFindings.forEach(f => { freq[f] = (freq[f] || 0) + 1; });
                const recurringIssues = Object.entries(freq)
                    .map(([title, occurrences]) => ({ title, occurrences }))
                    .sort((a, b) => b.occurrences - a.occurrences);

                issuesEl.textContent = recurringIssues.length;

                if (recurringIssues.length > 0) {
                    issuesList.innerHTML = recurringIssues.map(i => renderIssueItem(i)).join('');
                } else {
                    issuesList.innerHTML = '<div class="history-empty">No recurring issues detected yet.</div>';
                }

                if (learnings.length > 0) {
                    learnsList.innerHTML = learnings.map((l) => renderLearningItem({
                        text: l.note,
                        timestamp: new Date(l.created_at).toLocaleString()
                    }, l.id)).join('');
                } else {
                    learnsList.innerHTML = '<div class="history-empty">Use "remember …" in the query box to save rules & guidelines.</div>';
                }

                return; // successfully loaded from Supabase, exit
            } catch (e) {
                console.error('Supabase load history failed, falling back to local api:', e);
            }
        }

        try {
            const res = await window.authFetch('/api/history?session_id=' + encodeURIComponent(sessionId) + '&t=' + Date.now());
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

    // ── Past Review Sessions ─────────────────────────────────────
    async function loadPastReviews() {
        const container = document.getElementById('hist-past-reviews-section');
        if (!container) return;
        const listEl = document.getElementById('hist-past-reviews-list');
        if (!listEl) return;

        listEl.innerHTML = '<div class="history-empty" style="opacity:0.6">Loading sessions…</div>';

        try {
            const res = await window.authFetch('/api/reviews?session_id=' + encodeURIComponent(sessionId) + '&t=' + Date.now());
            if (!res.ok) throw new Error('Failed to fetch');
            const reviews = await res.json();

            if (!reviews.length) {
                listEl.innerHTML = '<div class="history-empty">No past sessions yet — run your first analysis!</div>';
                return;
            }

            listEl.innerHTML = reviews.map(r => {
                const score = r.overall_score ?? 0;
                const scoreColor = score >= 75 ? '#10B981' : score >= 50 ? '#F59E0B' : '#EF4444';
                const label = score >= 75 ? 'PASS' : 'FAIL';
                const findingsText = r.findings_count === 1 ? '1 finding' : `${r.findings_count} findings`;
                return `
                <div class="review-session-card" onclick="window.loadReviewSession('${esc(r.review_id)}')"
                     data-review-id="${esc(r.review_id)}" title="Click to reload this session">
                    <div class="rsc-header">
                        <div class="rsc-score" style="color:${scoreColor}; border:2px solid ${scoreColor}">
                            ${score}
                        </div>
                        <div class="rsc-meta">
                            <div class="rsc-filename">📄 ${esc(r.filename)}</div>
                            <div class="rsc-sub">
                                <span class="rsc-label" style="background:${scoreColor}22; color:${scoreColor}; border:1px solid ${scoreColor}44">${label}</span>
                                <span class="rsc-findings">⚠️ ${findingsText}</span>
                                <span class="rsc-time">🕐 ${esc(r.timestamp)}</span>
                            </div>
                        </div>
                        <button class="rsc-delete-btn" onclick="event.stopPropagation(); window.deleteReviewSession('${esc(r.review_id)}')" title="Delete this session">🗑️</button>
                    </div>
                    <div class="rsc-summary">${esc((r.executive_summary || '').substring(0, 130))}${(r.executive_summary || '').length > 130 ? '…' : ''}</div>
                </div>`;
            }).join('');
        } catch (e) {
            listEl.innerHTML = `<div class="history-empty" style="color:var(--red)">Could not load sessions: ${e.message}</div>`;
        }
    }

    window.loadReviewSession = async function(reviewId) {
        try {
            const res = await window.authFetch(`/api/reviews/${encodeURIComponent(reviewId)}?session_id=${encodeURIComponent(sessionId)}`);
            if (!res.ok) throw new Error('Session not found');
            const detail = await res.json();

            // Load code into editor
            if (window.editor) {
                const loadedCode = detail.code || '';
                window.editor.setValue(loadedCode);
                window.lastReviewedCode = loadedCode;
                window.mode = 'paste';
                pasteArea.style.display = '';
                uploadArea.style.display = 'none';
                const ga = document.getElementById('github-area');
                if (ga) ga.style.display = 'none';
                btnPaste.classList.add('active');
                btnUpload.classList.remove('active');
                const btnGh = document.getElementById('btn-github');
                if (btnGh) btnGh.classList.remove('active');
                setTimeout(() => window.editor.refresh(), 50);
            }

            // Switch to Analysis Report tab
            tabResults.classList.add('active');
            tabHistory.classList.remove('active');
            resultsPaneEl.style.display = 'flex';
            historyPane.classList.remove('active');

            // Render the stored report
            if (detail.report) {
                window.lastReport = detail.report;
                lastReport = detail.report;
                render(detail.report);
            }

            // Restore or reset remediation diff viewer
            const diffViewerEl = document.getElementById('diff-viewer');
            if (detail.fixed_code && diffViewerEl && typeof window.renderSplitDiff === 'function') {
                diffViewerEl.style.display = 'block';
                window.renderSplitDiff(detail.code || '', detail.fixed_code);
            } else if (diffViewerEl) {
                diffViewerEl.style.display = 'none';
                window.currentFixedCode = null;
            }

            resultsPaneEl.scrollTop = 0;
        } catch (e) {
            alert('❌ Could not load session: ' + e.message);
        }
    };

    window.deleteReviewSession = function(reviewId) {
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
                background:var(--bg-primary); border:1px solid rgba(239,68,68,0.4);
                border-radius:14px; padding:28px 32px; max-width:400px; width:90%;
                box-shadow:0 24px 60px rgba(0,0,0,0.15);
                animation: slideDown 0.18s ease;
                text-align:center;
            ">
                <div style="font-size:2rem; margin-bottom:12px;">🗑️</div>
                <h3 style="color:var(--text-primary); font-size:1.05rem; margin:0 0 8px;">Delete Session?</h3>
                <p style="color:var(--text-secondary); font-size:0.85rem; margin:0 0 22px; line-height:1.5;">
                    This review session will be permanently deleted. This action cannot be undone.
                </p>
                <div style="display:flex; gap:10px; justify-content:center;">
                    <button id="btn-confirm-delete-session" style="
                        background:rgba(239,68,68,0.15); color:#EF4444; border:1px solid rgba(239,68,68,0.3);
                        padding:8px 20px; border-radius:6px; font-weight:600; cursor:pointer; font-size:0.85rem; transition:all 0.2s;
                    " onmouseover="this.style.background='#EF4444'; this.style.color='#fff'"
                       onmouseout="this.style.background='rgba(239,68,68,0.15)'; this.style.color='#EF4444'">
                        Yes, Delete
                    </button>
                    <button id="btn-cancel-delete-session" style="
                        background:var(--bg-secondary); color:var(--text-primary); border:1px solid var(--border-color);
                        padding:8px 20px; border-radius:6px; font-weight:600; cursor:pointer; font-size:0.85rem; transition:all 0.2s;
                    " onmouseover="this.style.background='var(--border-color)'"
                       onmouseout="this.style.background='var(--bg-secondary)'">
                        No, Cancel
                    </button>
                </div>
            </div>
        `;
        document.body.appendChild(overlay);

        document.getElementById('btn-cancel-delete-session').onclick = () => overlay.remove();
        document.getElementById('btn-confirm-delete-session').onclick = async () => {
            document.getElementById('btn-confirm-delete-session').innerText = 'Deleting...';
            try {
                const res = await window.authFetch(`/api/reviews/${encodeURIComponent(reviewId)}?session_id=${encodeURIComponent(sessionId)}`, { method: 'DELETE' });
                if (!res.ok) throw new Error('Failed to delete');
                loadPastReviews();
            } catch (e) {
                alert('❌ Could not delete: ' + e.message);
            } finally {
                overlay.remove();
            }
        };
    };

    window.removeLearning = function(indexOrId) {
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
                background:var(--bg-primary); border:1px solid rgba(239,68,68,0.4);
                border-radius:14px; padding:28px 32px; max-width:400px; width:90%;
                box-shadow:0 24px 60px rgba(0,0,0,0.15);
                animation: slideDown 0.18s ease;
                text-align:center;
            ">
                <div style="font-size:2rem; margin-bottom:12px;">🗑️</div>
                <h3 style="color:var(--text-primary); font-size:1.05rem; margin:0 0 8px;">Delete Learned Rule?</h3>
                <p style="color:var(--text-secondary); font-size:0.85rem; margin:0 0 22px; line-height:1.5;">
                    This rule will be permanently removed from long-term memory.
                </p>
                <div style="display:flex; gap:10px; justify-content:center;">
                    <button id="btn-confirm-delete-rule" style="
                        padding:8px 22px; font-size:0.88rem; font-weight:600;
                        background:#DC2626; color:#fff;
                        border:none; border-radius:7px; cursor:pointer;
                        transition:background 0.15s;">
                        Yes, Delete
                    </button>
                    <button onclick="document.getElementById('delete-modal-overlay').remove()" style="
                        padding:8px 22px; font-size:0.88rem; font-weight:600;
                        background:rgba(0,0,0,0.07); color:var(--text-primary);
                        border:1px solid var(--border-color); border-radius:7px; cursor:pointer;
                        transition:background 0.15s;">
                        Cancel
                    </button>
                </div>
            </div>`;

        // Click backdrop to dismiss
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) overlay.remove();
        });

        document.body.appendChild(overlay);

        document.getElementById('btn-confirm-delete-rule').addEventListener('click', () => {
            confirmRemoveLearning(indexOrId);
        });
    };

    window.confirmRemoveLearning = async function(indexOrId) {
        const overlay = document.getElementById('delete-modal-overlay');
        if (overlay) overlay.remove();
        try {
            if (supabaseClient && (typeof indexOrId === 'string' || typeof indexOrId === 'number' && indexOrId > 1000)) {
                // Delete from Supabase
                const { error } = await supabaseClient
                    .from('nexus_learnings')
                    .delete()
                    .eq('id', indexOrId);
                if (error) throw error;
                loadHistory();
                return;
            }

            const res = await window.authFetch(`/api/memory/learnings/${indexOrId}?session_id=${encodeURIComponent(sessionId)}`, { method: 'DELETE' });
            if (!res.ok) throw new Error('Failed to delete learning');
            loadHistory();
        } catch (e) {
            const learnsList = document.getElementById('hist-learnings-list');
            const err = document.createElement('div');
            err.style.cssText = 'color:#EF4444;font-size:0.82rem;padding:6px 12px;';
            err.textContent = 'Could not delete: ' + e.message;
            learnsList.prepend(err);
            setTimeout(() => err.remove(), 3000);
        }
    };

    // ── Supabase Auth Logic ─────────────────────────────────────────
    const authContainer = document.getElementById('auth-container');
    const mainApp = document.getElementById('main-app');
    const tabLogin = document.getElementById('tab-login');
    const tabSignup = document.getElementById('tab-signup');
    const formLogin = document.getElementById('form-login');
    const formSignup = document.getElementById('form-signup');
    const authStatus = document.getElementById('auth-status-info');
    const btnSignOut = document.getElementById('btn-sign-out');

    // Tab switcher
    tabLogin.addEventListener('click', () => {
        tabLogin.classList.add('active');
        tabSignup.classList.remove('active');
        formLogin.classList.add('active');
        formSignup.classList.remove('active');
        authStatus.textContent = '';
    });

    tabSignup.addEventListener('click', () => {
        tabSignup.classList.add('active');
        tabLogin.classList.remove('active');
        formSignup.classList.add('active');
        formLogin.classList.remove('active');
        authStatus.textContent = '';
    });

    // Check user session on init
    async function checkUserSession() {
        initSupabase();

        if (!supabaseClient) {
            authStatus.innerHTML = '<div style="color:var(--orange); background:rgba(255,123,0,0.06); border:1px solid rgba(255,123,0,0.15); padding:10px; border-radius:6px; font-size:0.78rem; text-align:left; line-height:1.4;">💡 <strong>Supabase credentials not configured!</strong><br>Open <code style="font-family:monospace; background:#fff; padding:1px 4px; border-radius:3px; border:1px solid #ddd;">web/config.js</code> in your project and fill in your <strong>SUPABASE_URL</strong> and <strong>SUPABASE_KEY</strong>, then reload the page.</div>';
            return;
        }

        try {
            const { data: { session }, error } = await supabaseClient.auth.getSession();
            if (error) throw error;
            if (session) {
                sessionId = session.user.id;
                window.sessionId = sessionId;
                showDashboard(session.user);
            } else {
                showAuth();
            }
        } catch (e) {
            console.error('Session retrieval error:', e);
            showAuth();
        }
    }

    function resetReportUI() {
        window.lastReport = null;
        lastReport = null;
        emptyState.style.display = 'flex';
        reportContent.style.display = 'none';
        skeletonWrap.classList.remove('visible');
        // Switch back to Analysis Report tab
        if (tabResults) {
            tabResults.classList.add('active');
            tabHistory.classList.remove('active');
            resultsPaneEl.style.display = 'flex';
            historyPane.classList.remove('active');
        }
    }

    async function showDashboard(user) {
        authContainer.style.display = 'none';
        mainApp.style.display = 'flex';
        btnSignOut.style.display = 'block';
        const nexusWidget = document.getElementById('nexus-widget-container');
        if (nexusWidget) nexusWidget.style.display = 'block';
        
        if (user && user.email) {
            const emailDisplay = document.getElementById('user-email-display');
            if (emailDisplay) emailDisplay.textContent = user.email;
            
            // Check if admin
            try {
                const res = await window.authFetch('/api/admin/verify', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email: user.email })
                });
                const data = await res.json();
                const btnAdmin = document.getElementById('btn-admin-panel');
                if (btnAdmin) {
                    if (data.isAdmin) {
                        btnAdmin.style.display = 'inline-block';
                        btnAdmin.onclick = () => window.location.href = 'admin.html';
                    } else {
                        btnAdmin.style.display = 'none';
                    }
                }
            } catch(e) {
                console.error("Admin verify failed:", e);
            }
        }
        
        resetReportUI();
        loadHistory();
    }

    function showAuth() {
        authContainer.style.display = 'flex';
        mainApp.style.display = 'none';
        btnSignOut.style.display = 'none';
        const nexusWidget = document.getElementById('nexus-widget-container');
        if (nexusWidget) nexusWidget.style.display = 'none';
        const nexusChatWindow = document.getElementById('nexus-chat-window');
        if (nexusChatWindow) nexusChatWindow.classList.add('nexus-hidden');
        const btnAdmin = document.getElementById('btn-admin-panel');
        if(btnAdmin) btnAdmin.style.display = 'none';
        
        // Reset sessionId to browser-local so the next user gets a fresh session
        sessionId = 'session_' + Math.random().toString(36).substring(2, 9);
        localStorage.setItem('review_session_id', sessionId);
        window.sessionId = sessionId;
        resetReportUI();
    }

    // Login Form Submit
    formLogin.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('login-email').value.trim();
        const password = document.getElementById('login-password').value;

        if (!supabaseClient) {
            alert('Supabase Client is not configured. Please set your supabase_url and supabase_key.');
            return;
        }

        authStatus.innerHTML = '<span style="color:var(--orange);">Signing in...</span>';

        try {
            const { data, error } = await supabaseClient.auth.signInWithPassword({ email, password });
            if (error) throw error;
            
            if (data.session) {
                sessionId = data.session.user.id;
                window.sessionId = sessionId;
            }

            authStatus.innerHTML = '<span style="color:var(--green); font-weight:600;">✓ Connected & Logged In!</span>';
            setTimeout(() => { showDashboard(data.user); }, 800);
        } catch (err) {
            authStatus.innerHTML = `<span style="color:var(--red);">❌ Error: ${err.message}</span>`;
        }
    });

    // Signup Form Submit
    formSignup.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('signup-email').value.trim();
        const password = document.getElementById('signup-password').value;

        if (!supabaseClient) {
            alert('Supabase Client is not configured. Please set your supabase_url and supabase_key.');
            return;
        }

        authStatus.innerHTML = '<span style="color:var(--orange);">Creating account...</span>';

        try {
            const { data, error } = await supabaseClient.auth.signUp({ email, password });
            if (error) throw error;

            if (data.session) {
                sessionId = data.session.user.id;
                window.sessionId = sessionId;
                authStatus.innerHTML = '<span style="color:var(--green); font-weight:600;">✓ Account created and signed in!</span>';
                setTimeout(() => { showDashboard(data.user); }, 800);
            } else {
                authStatus.innerHTML = '<span style="color:var(--green);">✓ Account created! Please check your email for confirmation link.</span>';
            }
        } catch (err) {
            authStatus.innerHTML = `<span style="color:var(--red);">❌ Error: ${err.message}</span>`;
        }
    });

    // Sign out button
    btnSignOut.addEventListener('click', async () => {
        if (supabaseClient) {
            try {
                await supabaseClient.auth.signOut();
            } catch (err) {
                console.log('Error signing out:', err);
            }
        }
        showAuth();
        document.getElementById('login-email').value = '';
        document.getElementById('login-password').value = '';
    });

    // Run session check on load
    checkUserSession();

    function extractRememberNote(query) {
        if (!query || !query.trim()) return null;
        const match = query.match(/\bremember(?:\s+(?:that|to|this|note|always|:)|\b)\s*(.+)/i);
        if (match) {
            const extracted = match[1].trim();
            if (extracted.length >= 3) {
                let note = extracted.replace(/^(that\s+|to\s+|please\s+|we\s+should\s+|always\s+)/i, '').trim();
                if (note) {
                    note = note.charAt(0).toUpperCase() + note.slice(1);
                }
                return note;
            }
        }
        return null;
    }




    // ── PDF Export ────────────────────────────────────────────────
    btnPdf.addEventListener('click', async () => {
        btnPdf.textContent = '⏳ Generating…';
        btnPdf.disabled = true;
        try {
            const res = await authFetch('/api/review/pdf');
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                throw new Error(err.detail || `Server returned ${res.status}`);
            }
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'code_review_report.pdf';
            document.body.appendChild(a);
            a.click();
            a.remove();
            URL.revokeObjectURL(url);
        } catch (err) {
            alert('PDF export failed: ' + err.message);
        } finally {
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

/* ===================================================================
   NEXUS BOT — FRONTEND CONTROLLER & RAG CHAT HANDLER
   =================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    initNexusBot();
});

function initNexusBot() {
    const triggerWrapper = document.getElementById('nexus-trigger-wrapper');
    const chatWindow = document.getElementById('nexus-chat-window');
    const minimizeBtn = document.getElementById('nexus-minimize-btn');
    const closeBtn = document.getElementById('nexus-close-btn');
    const sendBtn = document.getElementById('nexus-send-btn');
    const inputEl = document.getElementById('nexus-input');

    if (!triggerWrapper || !chatWindow) return;

    const maximizeBtn = document.getElementById('nexus-maximize-btn');

    // Toggle Chat Window from Trigger Avatar
    triggerWrapper.addEventListener('click', () => {
        if (chatWindow.classList.contains('nexus-hidden')) {
            chatWindow.classList.remove('nexus-hidden');
            chatWindow.classList.remove('nexus-minimized');
            chatWindow.setAttribute('aria-hidden', 'false');
            if (minimizeBtn) minimizeBtn.classList.remove('nexus-hidden');
            if (maximizeBtn) maximizeBtn.classList.add('nexus-hidden');
            if (inputEl) inputEl.focus();
        } else if (chatWindow.classList.contains('nexus-minimized')) {
            chatWindow.classList.remove('nexus-minimized');
            if (minimizeBtn) minimizeBtn.classList.remove('nexus-hidden');
            if (maximizeBtn) maximizeBtn.classList.add('nexus-hidden');
        } else {
            chatWindow.classList.add('nexus-hidden');
            chatWindow.setAttribute('aria-hidden', 'true');
        }
    });

    // Minimize Button (ONLY minimizes when currently expanded)
    if (minimizeBtn) {
        minimizeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            chatWindow.classList.add('nexus-minimized');
            minimizeBtn.classList.add('nexus-hidden');
            if (maximizeBtn) maximizeBtn.classList.remove('nexus-hidden');
        });
    }

    // Maximize/Expand Button (ONLY expands when currently minimized)
    if (maximizeBtn) {
        maximizeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            chatWindow.classList.remove('nexus-minimized');
            maximizeBtn.classList.add('nexus-hidden');
            if (minimizeBtn) minimizeBtn.classList.remove('nexus-hidden');
            if (inputEl) inputEl.focus();
        });
    }

    // Header Bar Click (Restores window if minimized)
    const headerEl = chatWindow.querySelector('.nexus-header');
    if (headerEl) {
        headerEl.addEventListener('click', (e) => {
            if (chatWindow.classList.contains('nexus-minimized') && !e.target.closest('.nexus-action-btn')) {
                chatWindow.classList.remove('nexus-minimized');
                if (maximizeBtn) maximizeBtn.classList.add('nexus-hidden');
                if (minimizeBtn) minimizeBtn.classList.remove('nexus-hidden');
            }
        });
    }



    // Close Button
    if (closeBtn) {
        closeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            chatWindow.classList.add('nexus-hidden');
            chatWindow.setAttribute('aria-hidden', 'true');
        });
    }

    // Send Button
    if (sendBtn) {
        sendBtn.addEventListener('click', () => {
            handleNexusSend();
        });
    }

    // Input Enter Key
    if (inputEl) {
        inputEl.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleNexusSend();
            }
        });
    }
}

async function handleNexusSend(overrideText) {
    const inputEl = document.getElementById('nexus-input');
    const chatFeed = document.getElementById('nexus-chat-feed');
    const text = overrideText || (inputEl ? inputEl.value.trim() : '');

    if (!text) return;

    if (inputEl && !overrideText) inputEl.value = '';

    // Hide suggestions title and list on first message
    const sugTitle = chatFeed.querySelector('.nexus-suggestions-title');
    const sugContainer = document.getElementById('nexus-suggestions');
    if (sugTitle) sugTitle.style.display = 'none';
    if (sugContainer) sugContainer.style.display = 'none';

    // 1. Render User Message
    appendNexusMessage('user', text);

    // 2. Render Typing Indicator
    const typingId = appendNexusTypingIndicator();
    scrollToNexusBottom();

    try {
        const response = await window.authFetch('/api/nexus/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });

        removeNexusElement(typingId);

        if (!response.ok) {
            throw new Error(`Server returned ${response.status}`);
        }

        const data = await response.json();

        // 3. Render Bot Response
        appendNexusMessage('bot', data.answer, data.sources, data.suggestions);
    } catch (err) {
        removeNexusElement(typingId);
        appendNexusMessage('bot', `⚠️ Sorry, I encountered an error connecting to the Nexus RAG engine: ${err.message}`);
    }

    scrollToNexusBottom();
}

function appendNexusMessage(role, content, sources = [], suggestions = []) {
    const chatFeed = document.getElementById('nexus-chat-feed');
    if (!chatFeed) return;

    const msgDiv = document.createElement('div');
    msgDiv.className = `nexus-msg nexus-msg-${role}`;

    const avatarDiv = document.createElement('div');
    avatarDiv.className = 'nexus-msg-avatar';
    avatarDiv.innerHTML = role === 'bot' ? '🤖' : '👤';

    const bubbleDiv = document.createElement('div');
    bubbleDiv.className = 'nexus-msg-bubble';

    // Parse Markdown to HTML
    bubbleDiv.innerHTML = parseNexusMarkdown(content);

    msgDiv.appendChild(avatarDiv);
    msgDiv.appendChild(bubbleDiv);
    chatFeed.appendChild(msgDiv);

    // Add Dynamic Suggestions if provided by RAG
    if (suggestions && suggestions.length > 0 && role === 'bot') {
        const newSugDiv = document.createElement('div');
        newSugDiv.className = 'nexus-suggestions';
        newSugDiv.style.marginTop = '6px';
        suggestions.forEach(q => {
            const btn = document.createElement('button');
            btn.className = 'nexus-chip';
            btn.textContent = q;
            btn.onclick = () => nexusQuickAsk(q);
            newSugDiv.appendChild(btn);
        });
        chatFeed.appendChild(newSugDiv);
    }

    scrollToNexusBottom();
}

function appendNexusTypingIndicator() {
    const chatFeed = document.getElementById('nexus-chat-feed');
    const id = 'nexus-typing-' + Date.now();

    const msgDiv = document.createElement('div');
    msgDiv.id = id;
    msgDiv.className = 'nexus-msg nexus-msg-bot';

    msgDiv.innerHTML = `
        <div class="nexus-msg-avatar">🤖</div>
        <div class="nexus-msg-bubble nexus-typing-bubble">
            <div class="nexus-loading-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;

    chatFeed.appendChild(msgDiv);
    return id;
}


function removeNexusElement(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function scrollToNexusBottom() {
    const chatFeed = document.getElementById('nexus-chat-feed');
    if (chatFeed) {
        chatFeed.scrollTop = chatFeed.scrollHeight;
    }
}

// Global helper for suggestion chips
window.nexusQuickAsk = function(questionText) {
    const chatWindow = document.getElementById('nexus-chat-window');
    if (chatWindow && chatWindow.classList.contains('nexus-hidden')) {
        chatWindow.classList.remove('nexus-hidden');
    }
    handleNexusSend(questionText);
};

// Markdown Helper
function parseNexusMarkdown(text) {
    if (!text) return '';
    let str = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');

    // Normalize bullets stuck together like "- **Key**: val - **Inputs**:"
    str = str.replace(/\s*-\s*\*\*/g, '\n- **');
    str = str.replace(/\s*•\s*\*\*/g, '\n• **');

    let parsed = str
        .replace(/### (.*?)\n?/g, '<div style="font-size:0.98rem; font-weight:700; margin: 10px 0 6px; color: var(--accent); border-bottom: 1px solid var(--border-color); padding-bottom: 3px;">$1</div>')
        .replace(/## (.*?)\n?/g, '<div style="font-size:1.05rem; font-weight:700; margin: 12px 0 6px; color: var(--accent);">$1</div>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code style="background:var(--bg-tertiary); padding:2px 6px; border-radius:4px; font-size:0.82rem; font-family:monospace;">$1</code>')
        .replace(/\n\s*[-•]\s*/g, '<br>• ')
        .replace(/\n\n/g, '<br><br>');

    return parsed;
}




document.addEventListener('DOMContentLoaded', () => {
    // Remediation Setup
    const remediationSection = document.getElementById('remediation-section');
    const btnApplyFixes = document.getElementById('btn-apply-fixes');
    const diffViewer = document.getElementById('diff-viewer');
    const diffOutput = document.getElementById('diff-output');
    const remediationLoader = document.getElementById('remediation-loader');

    // Show remediation section when a review finishes
    const observer = new MutationObserver(() => {
        if (document.getElementById('report-content').style.display === 'flex' && window.lastReport) {
            remediationSection.style.display = 'block';
        } else {
            remediationSection.style.display = 'none';
            diffViewer.style.display = 'none';
        }
    });
    observer.observe(document.getElementById('report-content'), { attributes: true, attributeFilter: ['style'] });

    btnApplyFixes.addEventListener('click', async () => {
        if (!window.lastReport) return;
        
        const categories = [];
        if (document.getElementById('fix-cat-security').checked) categories.push('security');
        if (document.getElementById('fix-cat-quality').checked) categories.push('quality');
        if (document.getElementById('fix-cat-performance').checked) categories.push('performance');
        if (document.getElementById('fix-cat-docs').checked) categories.push('docs_tests');

        const errorDiv = document.getElementById('remediation-error');
        if (errorDiv) errorDiv.style.display = 'none';
        
        if (categories.length === 0) {
            if (errorDiv) {
                errorDiv.textContent = 'Please select at least one category to apply fixes.';
                errorDiv.style.display = 'block';
            }
            return;
        }

        let allFindings = [];
        window.lastReport.reports.forEach(r => {
            allFindings = allFindings.concat(r.findings);
        });

        // Check if there are any findings for the selected categories
        const hasFindingsForSelectedCategories = allFindings.some(f => categories.includes(f.category) || categories.includes(f.category + '_tests') || (f.category === 'docs_tests' && categories.includes('docs_tests')) || categories.includes(f.category));
        
        // Normalize categories since frontend 'docs_tests' might map to backend 'docs' or 'tests'
        // Actually, just checking if ANY of the findings have a category that loosely matches our selected ones
        let matchFound = false;
        allFindings.forEach(f => {
            const c = f.category.toLowerCase();
            if (categories.includes(c)) matchFound = true;
            // Handle docs_tests mapping
            if (categories.includes('docs_tests') && (c === 'docs' || c === 'tests' || c === 'docs_tests')) matchFound = true;
        });

        if (!matchFound) {
            if (errorDiv) {
                errorDiv.textContent = 'No errors to fix for the selected categories!';
                errorDiv.style.display = 'block';
            }
            return;
        }

        // Determine code
        let code = '';
        if (typeof window.mode !== 'undefined') {
            if (window.mode === 'paste') {
                code = window.editor.getValue();
            } else if (window.mode === 'github') {
                const repoUrl = document.getElementById('github-repo-url').value;
                const filePath = document.getElementById('github-file-path-hidden').value;
                try {
                    const r = await fetch(`https://raw.githubusercontent.com/${new URL(repoUrl).pathname.split('/').slice(1,3).join('/')}/main/${filePath}`);
                    if (r.ok) code = await r.text();
                } catch(e) { }
            }
        }
        if (!code && window.lastReviewedCode) {
            code = window.lastReviewedCode;
        }
        
        if(!code) {
             if (errorDiv) {
                errorDiv.textContent = 'Could not load original code for remediation.';
                errorDiv.style.display = 'block';
            }
             return;
        }

        remediationLoader.style.display = 'block';
        btnApplyFixes.disabled = true;

        try {
            const res = await window.authFetch('/api/github-remediate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    code: code,
                    findings: allFindings,
                    categories: categories,
                    session_id: window.sessionId || localStorage.getItem('review_session_id') || 'default_session',
                    review_id: (window.lastReport && window.lastReport.report_id) ? window.lastReport.report_id : null
                })
            });
            if (!res.ok) throw new Error(await res.text());
            const data = await res.json();
            
            diffViewer.style.display = 'block';
            renderSplitDiff(code, data.fixed_code);
            
        } catch (err) {
            if (errorDiv) {
                errorDiv.textContent = 'Remediation Error: ' + err.message;
                errorDiv.style.display = 'block';
            }
        } finally {
            remediationLoader.style.display = 'none';
            btnApplyFixes.disabled = false;
        }
    });

    // ── Split-Screen Diff Engine ─────────────────────────────────
    window.renderSplitDiff = renderSplitDiff;
    function renderSplitDiff(originalCode, fixedCode) {
        window.currentOriginalCode = originalCode;
        window.currentFixedCode = fixedCode;
        
        const btnCopyOrig = document.getElementById('btn-copy-original');
        const btnCopyFixed = document.getElementById('btn-copy-fixed');
        
        if (btnCopyOrig) {
            btnCopyOrig.onclick = () => {
                navigator.clipboard.writeText(window.currentOriginalCode);
                const originalText = btnCopyOrig.innerHTML;
                btnCopyOrig.innerHTML = '✅ Copied!';
                setTimeout(() => btnCopyOrig.innerHTML = originalText, 2000);
            };
        }
        if (btnCopyFixed) {
            btnCopyFixed.onclick = () => {
                navigator.clipboard.writeText(window.currentFixedCode);
                const originalText = btnCopyFixed.innerHTML;
                btnCopyFixed.innerHTML = '✅ Copied!';
                setTimeout(() => btnCopyFixed.innerHTML = originalText, 2000);
            };
        }

        const leftContent = document.getElementById('diff-left-content');
        const rightContent = document.getElementById('diff-right-content');
        if (!leftContent || !rightContent) return;

        const oldLines = originalCode.split('\n');
        const newLines = fixedCode.split('\n');

        // LCS-based diff
        const diff = computeDiff(oldLines, newLines);

        let leftHTML = '';
        let rightHTML = '';
        let leftLineNum = 0;
        let rightLineNum = 0;

        diff.forEach(entry => {
            const escaped = escDiff(entry.line);
            if (entry.type === 'equal') {
                leftLineNum++;
                rightLineNum++;
                leftHTML += diffLine(leftLineNum, escaped, 'unchanged');
                rightHTML += diffLine(rightLineNum, escaped, 'unchanged');
            } else if (entry.type === 'remove') {
                leftLineNum++;
                leftHTML += diffLine(leftLineNum, escaped, 'removed');
                rightHTML += diffLine('', '', 'empty');
            } else if (entry.type === 'add') {
                rightLineNum++;
                leftHTML += diffLine('', '', 'empty');
                rightHTML += diffLine(rightLineNum, escaped, 'added');
            }
        });

        leftContent.innerHTML = leftHTML;
        rightContent.innerHTML = rightHTML;

        // Sync scroll
        const leftPanel = document.getElementById('diff-left');
        const rightPanel = document.getElementById('diff-right');
        let syncing = false;
        leftPanel.addEventListener('scroll', () => {
            if (syncing) return;
            syncing = true;
            rightPanel.scrollTop = leftPanel.scrollTop;
            syncing = false;
        });
        rightPanel.addEventListener('scroll', () => {
            if (syncing) return;
            syncing = true;
            leftPanel.scrollTop = rightPanel.scrollTop;
            syncing = false;
        });
    }

    function diffLine(num, text, type) {
        const bgMap = {
            unchanged: 'transparent',
            removed: 'rgba(248, 113, 113, 0.12)',
            added: 'rgba(74, 222, 128, 0.12)',
            empty: 'rgba(100, 116, 139, 0.06)'
        };
        const colorMap = {
            unchanged: '#d4d4d4',
            removed: '#fca5a5',
            added: '#86efac',
            empty: 'transparent'
        };
        const numColor = {
            unchanged: '#64748b',
            removed: '#f87171',
            added: '#4ade80',
            empty: 'transparent'
        };
        const prefix = type === 'removed' ? '-' : type === 'added' ? '+' : ' ';
        const prefixColor = type === 'removed' ? '#f87171' : type === 'added' ? '#4ade80' : '#475569';

        return '<div style="display:flex;background:' + bgMap[type] + ';border-bottom:1px solid rgba(51,51,51,0.4);min-height:22px;">'
            + '<span style="display:inline-block;width:40px;text-align:right;padding:1px 6px;color:' + numColor[type] + ';font-size:0.7rem;user-select:none;flex-shrink:0;border-right:1px solid #333;">' + (num || '') + '</span>'
            + '<span style="display:inline-block;width:14px;text-align:center;color:' + prefixColor + ';flex-shrink:0;font-weight:700;">' + (type !== 'empty' ? prefix : '') + '</span>'
            + '<span style="flex:1;padding:1px 4px;color:' + colorMap[type] + ';white-space:pre;">' + (text || '') + '</span>'
            + '</div>';
    }

    function escDiff(str) {
        if (!str) return '';
        return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function computeDiff(oldLines, newLines) {
        // Myers-like LCS diff
        const m = oldLines.length;
        const n = newLines.length;

        // Build LCS table
        const dp = Array(m + 1).fill(null).map(() => Array(n + 1).fill(0));
        for (let i = 1; i <= m; i++) {
            for (let j = 1; j <= n; j++) {
                if (oldLines[i - 1] === newLines[j - 1]) {
                    dp[i][j] = dp[i - 1][j - 1] + 1;
                } else {
                    dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1]);
                }
            }
        }

        // Backtrack to build diff
        const result = [];
        let i = m, j = n;
        while (i > 0 || j > 0) {
            if (i > 0 && j > 0 && oldLines[i - 1] === newLines[j - 1]) {
                result.unshift({ type: 'equal', line: oldLines[i - 1] });
                i--; j--;
            } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
                result.unshift({ type: 'add', line: newLines[j - 1] });
                j--;
            } else {
                result.unshift({ type: 'remove', line: oldLines[i - 1] });
                i--;
            }
        }
        return result;
    }

});
