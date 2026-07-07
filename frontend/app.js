// App Configuration
const API_BASE = window.location.origin;

// Application State
let state = {
    currentView: 'dashboard',
    jobs: [],
    activeJobId: null,
    rankings: [],
    dbSchema: {},
    selectedTable: null
};

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
    setupViewNavigation();
    setupTabToggles();
    setupJobSelect();
    setupJobForm();
    setupResumeSubmission();
    setupDbBrowser();
    setupDrawer();
    
    // Fetch initial list of jobs
    refreshJobsList();
});

// --- View Router & Navigation ---
function setupViewNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    const viewPanels = document.querySelectorAll('.view-panel');
    const viewTitle = document.getElementById('current-view-title');
    const viewSubtitle = document.getElementById('current-view-subtitle');

    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            const targetView = item.getAttribute('data-view');
            
            // Update active sidebar link
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
            
            // Show/Hide Panels
            viewPanels.forEach(panel => {
                if (panel.id === `${targetView}-view`) {
                    panel.classList.add('active');
                } else {
                    panel.classList.remove('active');
                }
            });
            
            state.currentView = targetView;
            
            // Update titles
            if (targetView === 'dashboard') {
                viewTitle.textContent = 'Dashboard';
                viewSubtitle.textContent = 'Monitor rankings and candidate details';
                refreshRankings();
            } else if (targetView === 'job-matching') {
                viewTitle.textContent = 'Jobs & Skill Mapping';
                viewSubtitle.textContent = 'Manage active job openings and requirements';
                refreshJobsList();
            } else if (targetView === 'db-browser') {
                viewTitle.textContent = 'SQLite Database Inspector';
                viewSubtitle.textContent = 'View raw records, tables, and constraints directly';
                loadDbSchema();
            }
        });
    });
}

// Toggle local tabs (e.g. Upload vs Paste in dashboard)
function setupTabToggles() {
    const tabBtns = document.querySelectorAll('.tab-header-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.getAttribute('data-tab');
            
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            tabContents.forEach(content => {
                if (content.id === `tab-${tabId}`) {
                    content.classList.add('active');
                } else {
                    content.classList.remove('active');
                }
            });
        });
    });
}

// --- Job Management ---
function setupJobSelect() {
    const select = document.getElementById('active-job-select');
    select.addEventListener('change', (e) => {
        const jobId = e.target.value;
        setActiveJob(jobId);
    });
    
    document.getElementById('btn-refresh-rankings').addEventListener('click', () => {
        refreshRankings();
    });
}

function setActiveJob(jobId) {
    if (!jobId) {
        state.activeJobId = null;
        updateActiveJobUI(null);
        renderRankings([]);
        return;
    }
    
    state.activeJobId = parseInt(jobId);
    const selectedJob = state.jobs.find(j => j.id === state.activeJobId);
    
    updateActiveJobUI(selectedJob);
    refreshRankings();
}

function updateActiveJobUI(job) {
    const brief = document.getElementById('active-job-brief');
    const select = document.getElementById('active-job-select');
    
    if (!job) {
        brief.innerHTML = `<p class="empty-text">Create a job description to begin screening resumes.</p>`;
        select.value = "";
        return;
    }
    
    select.value = job.id;
    
    // Create skills HTML
    const skillsHtml = job.skills_required.map(skill => 
        `<span class="skill-tag">${escapeHtml(skill)}</span>`
    ).join('');
    
    brief.innerHTML = `
        <h4>${escapeHtml(job.title)}</h4>
        <p style="max-height: 80px; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical;">
            ${escapeHtml(job.description)}
        </p>
        <div class="job-skills-list">
            ${skillsHtml || '<span class="skill-tag" style="background: rgba(255,255,255,0.05); color: #999;">No keywords parsed</span>'}
        </div>
    `;
}

function refreshJobsList() {
    fetch(`${API_BASE}/api/jobs`)
        .then(res => res.json())
        .then(data => {
            state.jobs = data;
            populateJobSelectDropdown(data);
            renderJobsManagerList(data);
            
            // Set first job active if none is set
            if (data.length > 0 && !state.activeJobId) {
                setActiveJob(data[0].id);
            } else if (data.length === 0) {
                setActiveJob(null);
            } else if (state.activeJobId) {
                // Keep existing selected job active
                setActiveJob(state.activeJobId);
            }
        })
        .catch(err => console.error("Error fetching jobs:", err));
}

function populateJobSelectDropdown(jobs) {
    const select = document.getElementById('active-job-select');
    
    if (jobs.length === 0) {
        select.innerHTML = '<option value="">No Jobs Available</option>';
        return;
    }
    
    select.innerHTML = jobs.map(job => 
        `<option value="${job.id}">${escapeHtml(job.title)} (ID: ${job.id})</option>`
    ).join('');
}

function renderJobsManagerList(jobs) {
    const container = document.getElementById('jobs-list-container');
    
    if (jobs.length === 0) {
        container.innerHTML = `<p class="empty-state">No jobs created yet. Submit the form to add one.</p>`;
        return;
    }
    
    container.innerHTML = jobs.map(job => `
        <div class="card" style="padding: 1.25rem;">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div>
                    <h4 style="font-family: var(--font-outfit); font-size: 1.1rem; font-weight:600;">${escapeHtml(job.title)}</h4>
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin: 0.25rem 0;">Database Job ID: ${job.id}</p>
                </div>
                <button class="btn btn-danger btn-icon-only" onclick="deleteJob(${job.id})" title="Delete Job">
                    <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
                </button>
            </div>
            <p style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.5rem; max-height: 60px; overflow: hidden;">
                ${escapeHtml(job.description)}
            </p>
            <div class="job-skills-list" style="margin-top: 0.75rem;">
                ${job.skills_required.map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('')}
            </div>
        </div>
    `).join('');
}

function setupJobForm() {
    const form = document.getElementById('create-job-form');
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        
        const title = document.getElementById('job-title-input').value;
        const description = document.getElementById('job-desc-input').value;
        
        fetch(`${API_BASE}/api/jobs`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description })
        })
        .then(res => {
            if (!res.ok) throw new Error("Failed to create job");
            return res.json();
        })
        .then(data => {
            form.reset();
            state.activeJobId = data.job_id; // Set the newly created job active
            refreshJobsList();
            
            // Navigate to Dashboard
            document.querySelector('.nav-item[data-view="dashboard"]').click();
        })
        .catch(err => {
            alert("Error creating job: " + err.message);
        });
    });
}

function deleteJob(jobId) {
    if (!confirm("Are you sure you want to delete this job description? This will also delete all associated resume matchings from SQLite.")) {
        return;
    }
    
    fetch(`${API_BASE}/api/jobs/${jobId}`, {
        method: 'DELETE'
    })
    .then(res => {
        if (!res.ok) throw new Error("Failed to delete job");
        if (state.activeJobId === jobId) {
            state.activeJobId = null;
        }
        refreshJobsList();
    })
    .catch(err => alert("Error: " + err.message));
}

// --- Resume Screening & Upload Actions ---
function setupResumeSubmission() {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('resume-file-input');
    const statusMsg = document.getElementById('screen-status-msg');
    
    // File inputs
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileScreening(e.target.files[0]);
        }
    });
    
    // Drag & Drop
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--accent-purple)';
        dropzone.style.background = 'rgba(139, 92, 246, 0.04)';
    });
    
    dropzone.addEventListener('dragleave', () => {
        dropzone.style.borderColor = 'var(--border-color)';
        dropzone.style.background = 'rgba(255,255,255,0.01)';
    });
    
    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--border-color)';
        dropzone.style.background = 'rgba(255,255,255,0.01)';
        
        if (e.dataTransfer.files.length > 0) {
            handleFileScreening(e.dataTransfer.files[0]);
        }
    });
    
    // Paste Text Submit
    const btnSubmitPasted = document.getElementById('btn-submit-pasted');
    btnSubmitPasted.addEventListener('click', () => {
        const name = document.getElementById('pasted-candidate-name').value.strip || document.getElementById('pasted-candidate-name').value;
        const text = document.getElementById('pasted-resume-text').value;
        
        if (!state.activeJobId) {
            showScreenStatus("Please select/create a Job Description first.", "error");
            return;
        }
        
        if (!text.trim()) {
            showScreenStatus("Please paste resume text before matching.", "error");
            return;
        }
        
        showScreenStatus("Processing candidate resume...", "loading");
        
        fetch(`${API_BASE}/api/jobs/${state.activeJobId}/screen-text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                resume_text: text,
                candidate_name: name || null
            })
        })
        .then(res => {
            if (!res.ok) return res.json().then(e => { throw new Error(e.detail || "Screening failed") });
            return res.json();
        })
        .then(data => {
            document.getElementById('pasted-candidate-name').value = "";
            document.getElementById('pasted-resume-text').value = "";
            showScreenStatus(`Successfully screened ${data.name}! Match score: ${data.match_score}%`, "success");
            refreshRankings();
        })
        .catch(err => {
            showScreenStatus("Error screening resume: " + err.message, "error");
        });
    });
}

function handleFileScreening(file) {
    const statusMsg = document.getElementById('screen-status-msg');
    
    if (!state.activeJobId) {
        showScreenStatus("Please select or create a Job Description first.", "error");
        return;
    }
    
    showScreenStatus(`Parsing and uploading ${file.name}...`, "loading");
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch(`${API_BASE}/api/jobs/${state.activeJobId}/screen-file`, {
        method: 'POST',
        body: formData
    })
    .then(res => {
        if (!res.ok) return res.json().then(e => { throw new Error(e.detail || "Screening failed") });
        return res.json();
    })
    .then(data => {
        showScreenStatus(`Successfully parsed ${file.name}. Candidate: ${data.name} matched at ${data.match_score}%`, "success");
        refreshRankings();
    })
    .catch(err => {
        showScreenStatus("Error matching file: " + err.message, "error");
    });
}

function showScreenStatus(msg, type) {
    const el = document.getElementById('screen-status-msg');
    el.style.display = 'block';
    el.textContent = msg;
    
    el.className = ""; // clear styles
    if (type === 'error') {
        el.style.color = '#f87171';
    } else if (type === 'success') {
        el.style.color = '#34d399';
    } else if (type === 'loading') {
        el.style.color = '#3b82f6';
    }
}

// --- Leaderboard & Rankings ---
function refreshRankings() {
    if (!state.activeJobId) {
        renderRankings([]);
        return;
    }
    
    fetch(`${API_BASE}/api/jobs/${state.activeJobId}/rankings`)
        .then(res => res.json())
        .then(data => {
            state.rankings = data;
            renderRankings(data);
        })
        .catch(err => console.error("Error fetching rankings:", err));
}

function renderRankings(rankings) {
    const tbody = document.getElementById('rankings-tbody');
    
    if (rankings.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state">
                    <div class="empty-state-icon">📊</div>
                    <h4>No candidates matched yet</h4>
                    <p>Make sure a job description is selected, then upload resumes or paste text in the form.</p>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = rankings.map((cand, index) => {
        const score = cand.match_score;
        let scoreClass = 'score-low';
        let barColor = 'var(--score-low)';
        
        if (score >= 70) {
            scoreClass = 'score-high';
            barColor = 'var(--score-high)';
        } else if (score >= 40) {
            scoreClass = 'score-med';
            barColor = 'var(--score-med)';
        }
        
        const matchingSkillsText = cand.matching_skills.slice(0, 4).map(s => 
            `<span class="skill-tag">${escapeHtml(s)}</span>`
        ).join(' ');
        
        const extraSkillsCount = cand.matching_skills.length - 4;
        const extraBadge = extraSkillsCount > 0 ? `<span class="skill-tag" style="background:rgba(255,255,255,0.04); color: var(--text-muted);">+${extraSkillsCount} more</span>` : '';

        const dateStr = new Date(cand.screening_date).toLocaleDateString(undefined, { 
            month: 'short', 
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
        
        return `
            <tr onclick="openCandidateDrawer(${cand.candidate_id}, ${score})">
                <td style="font-weight: 700; color: var(--text-muted); font-size: 1.1rem; width: 60px;">#${index + 1}</td>
                <td>
                    <div class="candidate-info">
                        <span class="candidate-name">${escapeHtml(cand.candidate_name)}</span>
                        <span class="candidate-contact">${escapeHtml(cand.candidate_email || 'No email')} | ${escapeHtml(cand.candidate_phone || 'No phone')}</span>
                    </div>
                </td>
                <td>
                    <div class="score-badge-container">
                        <span class="score-badge ${scoreClass}">${score}%</span>
                        <div class="score-bar-bg">
                            <div class="score-bar-fill" style="width: ${score}%; background: ${barColor};"></div>
                        </div>
                    </div>
                </td>
                <td>
                    <div style="display: flex; flex-wrap: wrap; gap: 0.25rem; max-width: 320px;">
                        ${matchingSkillsText || '<span style="color: var(--text-muted); font-size: 0.75rem;">No overlap</span>'}
                        ${extraBadge}
                    </div>
                </td>
                <td style="color: var(--text-muted); font-size: 0.8rem;">${dateStr}</td>
            </tr>
        `;
    }).join('');
}

// --- Detail Drawer ---
function setupDrawer() {
    document.getElementById('btn-close-drawer').addEventListener('click', closeDrawer);
    // Click outside to close drawer
    document.addEventListener('click', (e) => {
        const drawer = document.getElementById('detail-drawer');
        if (drawer.classList.contains('open') && !drawer.contains(e.target) && !e.target.closest('tbody tr')) {
            closeDrawer();
        }
    });
}

function openCandidateDrawer(candidateId, score) {
    fetch(`${API_BASE}/api/candidates/${candidateId}`)
        .then(res => res.json())
        .then(cand => {
            // Find specific screening results from our active rankings state
            const screening = state.rankings.find(r => r.candidate_id === candidateId);
            if (!screening) return;
            
            document.getElementById('drawer-candidate-name').textContent = cand.name;
            document.getElementById('drawer-candidate-email').textContent = `Email: ${cand.email || '-'}`;
            document.getElementById('drawer-candidate-phone').textContent = `Phone: ${cand.phone || '-'}`;
            
            // Scores
            const badge = document.getElementById('drawer-overall-score-badge');
            badge.textContent = `${score}%`;
            
            badge.className = "score-badge"; // reset classes
            if (score >= 70) badge.classList.add('score-high');
            else if (score >= 40) badge.classList.add('score-med');
            else badge.classList.add('score-low');
            
            // We can calculate/display details
            const skillScore = Math.round((screening.matching_skills.length / (screening.matching_skills.length + screening.missing_skills.length || 1)) * 100);
            document.getElementById('drawer-skill-score-val').textContent = `${skillScore}%`;
            // Semantic similarity score
            // If we didn't calculate similarity explicitly in database row, estimate based on weighted
            // overall_score = 0.6 * skill_score + 0.4 * sim_score => sim_score = (overall_score - 0.6 * skill_score) / 0.4
            const simScore = Math.round((score - 0.6 * skillScore) / 0.4);
            document.getElementById('drawer-sim-score-val').textContent = `${Math.max(0, Math.min(100, simScore))}%`;
            
            // Skill lists tags
            document.getElementById('drawer-matched-skills-container').innerHTML = screening.matching_skills.map(s => 
                `<span class="skill-tag" style="background:rgba(16,185,129,0.1); color:#34d399; border-color:rgba(16,185,129,0.2);">${escapeHtml(s)}</span>`
            ).join('') || '<span style="color:var(--text-muted); font-size:0.75rem;">None</span>';
            
            document.getElementById('drawer-missing-skills-container').innerHTML = screening.missing_skills.map(s => 
                `<span class="skill-tag" style="background:rgba(239,68,68,0.1); color:#f87171; border-color:rgba(239,68,68,0.2);">${escapeHtml(s)}</span>`
            ).join('') || '<span style="color:var(--text-muted); font-size:0.75rem;">None</span>';
            
            document.getElementById('drawer-all-skills-container').innerHTML = cand.extracted_skills.map(s => 
                `<span class="skill-tag">${escapeHtml(s)}</span>`
            ).join('') || '<span style="color:var(--text-muted); font-size:0.75rem;">No skills identified</span>';
            
            // Highlighted Resume Text Viewer
            const previewTextEl = document.getElementById('drawer-resume-text');
            previewTextEl.innerHTML = highlightSkillsInText(cand.raw_text, cand.extracted_skills);
            
            // Open Drawer
            document.getElementById('detail-drawer').classList.add('open');
        })
        .catch(err => console.error("Error loading candidate profile:", err));
}

function closeDrawer() {
    document.getElementById('detail-drawer').classList.remove('open');
}

// Function to highlight extracted skills inside raw resume text
function highlightSkillsInText(text, skills) {
    if (!text) return "";
    let escapedText = escapeHtml(text);
    
    // Sort skills by length descending, so we don't match substrings of larger skills first
    const sortedSkills = [...skills].sort((a, b) => b.length - a.length);
    
    sortedSkills.forEach(skill => {
        // Try simple string and regex replacement
        // Handle special symbols in skill names (e.g. C++, C#)
        let patternStr = skill;
        if (skill === 'C++') patternStr = 'C\\+\\+';
        else if (skill === 'C#') patternStr = 'C\\#';
        else patternStr = '\\b' + skill + '\\b';
        
        try {
            const regex = new RegExp(`(${patternStr})`, 'gi');
            escapedText = escapedText.replace(regex, '<span class="highlight-skill">$1</span>');
        } catch (e) {
            // Fallback for special chars
            escapedText = escapedText.split(skill).join(`<span class="highlight-skill">${skill}</span>`);
        }
    });
    
    return escapedText;
}

// --- SQLite Database Browser ---
function setupDbBrowser() {
    // Handlers are wired when view changes, but let's pre-code schema loader
}

function loadDbSchema() {
    fetch(`${API_BASE}/api/database/schema`)
        .then(res => res.json())
        .then(schema => {
            state.dbSchema = schema;
            renderTablesList(schema);
            
            // Auto select first table if none is set
            const tables = Object.keys(schema);
            if (tables.length > 0 && !state.selectedTable) {
                selectTable(tables[0]);
            } else if (state.selectedTable && tables.includes(state.selectedTable)) {
                selectTable(state.selectedTable);
            }
        })
        .catch(err => console.error("Error getting schema:", err));
}

function renderTablesList(schema) {
    const list = document.getElementById('db-tables-list');
    const tables = Object.keys(schema);
    
    if (tables.length === 0) {
        list.innerHTML = '<span style="color:var(--text-muted); padding:1rem;">No tables</span>';
        return;
    }
    
    list.innerHTML = `
        <span class="section-label" style="padding-left: 0.5rem; margin-bottom:0.5rem;">Tables (${tables.length})</span>
        ${tables.map(table => `
            <button class="db-table-btn ${state.selectedTable === table ? 'active' : ''}" onclick="selectTable('${table}')">
                📁 ${table}
            </button>
        `).join('')}
    `;
}

function selectTable(tableName) {
    state.selectedTable = tableName;
    
    // Highlight table button
    const btns = document.querySelectorAll('.db-table-btn');
    btns.forEach(btn => {
        if (btn.textContent.includes(tableName)) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    
    document.getElementById('db-table-info').textContent = `Browsing SQLite table: ${tableName}`;
    
    // Fetch rows
    fetch(`${API_BASE}/api/database/tables/${tableName}`)
        .then(res => res.json())
        .then(data => {
            renderTableRawData(data);
        })
        .catch(err => {
            console.error(err);
            document.getElementById('db-raw-tbody').innerHTML = `
                <tr>
                    <td class="empty-state" style="color:var(--score-low)">Failed to load data for ${tableName}</td>
                </tr>
            `;
        });
}

function renderTableRawData(data) {
    const thead = document.getElementById('db-raw-thead');
    const tbody = document.getElementById('db-raw-tbody');
    const countEl = document.getElementById('db-row-count');
    
    if (!data.columns || data.columns.length === 0) {
        thead.innerHTML = "";
        tbody.innerHTML = '<tr><td class="empty-state">Empty schema</td></tr>';
        countEl.textContent = "";
        return;
    }
    
    countEl.textContent = `${data.rows.length} rows found`;
    
    // Header
    thead.innerHTML = `
        <tr>
            ${data.columns.map(col => `<th>${escapeHtml(col)}</th>`).join('')}
        </tr>
    `;
    
    // Rows
    if (data.rows.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="${data.columns.length}" class="empty-state" style="padding: 3rem 0;">
                    Table is empty
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = data.rows.map(row => `
        <tr>
            ${data.columns.map(col => {
                let cellVal = row[col];
                if (cellVal === null || cellVal === undefined) {
                    return `<td style="color:var(--text-muted); font-style:italic;">NULL</td>`;
                }
                
                // If value looks like JSON, pretty print it simplified
                if (typeof cellVal === 'string' && (cellVal.startsWith('[') || cellVal.startsWith('{'))) {
                    try {
                        const parsed = JSON.parse(cellVal);
                        cellVal = Array.isArray(parsed) ? parsed.join(', ') : cellVal;
                    } catch (e) {}
                }
                
                return `<td title="${escapeHtml(String(row[col]))}">${escapeHtml(String(cellVal))}</td>`;
            }).join('')}
        </tr>
    `).join('');
}

// --- Global Utility Helper Functions ---
function escapeHtml(str) {
    if (!str) return "";
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// Attach helpers to global window for onclick execution
window.deleteJob = deleteJob;
window.selectTable = selectTable;
window.openCandidateDrawer = openCandidateDrawer;
