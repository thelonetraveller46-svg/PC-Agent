// Product Care Orchestrator Agent - Frontend JavaScript

const API_BASE = '';
let currentRegion = 'Global';
let activeCapability = null;  // null = all capabilities mode
let lastUploadedFileMetadata = null; // Store context for session memory

// Store the original welcome HTML for restoration
let originalWelcomeHTML = '';

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

async function initializeApp() {
    // Initialize Mermaid
    if (window.mermaid) {
        mermaid.initialize({
            startOnLoad: false,
            theme: 'base',
            themeVariables: {
                primaryColor: '#FFC20E',
                primaryTextColor: '#fff',
                primaryBorderColor: '#FFC20E',
                lineColor: '#FFC20E',
                secondaryColor: '#1E1E1E',
                tertiaryColor: '#121212',
                // Pie Chart Colors
                pie1: '#FFC20E', // ESAB Yellow
                pie2: '#339af0', // Blue
                pie3: '#51cf66', // Green
                pie4: '#ff6b6b', // Red
                pie5: '#845ef7', // Purple
                pieStrokeColor: '#000',
                pieOuterStrokeColor: '#000',
                pieOpacity: '0.9'
            },
            securityLevel: 'loose',
            fontFamily: 'Inter'
        });
    }

    // Configure Marked
    if (window.marked) {
        const renderer = new marked.Renderer();
        const orange = '#FFC20E';
        
        // Custom renderer for code blocks (for Mermaid)
        renderer.code = function(args, info) {
            // Handle both Marked v4+ (object) and older (string)
            const code = typeof args === 'object' ? args.text : args;
            const lang = typeof args === 'object' ? args.lang : info;
            
            if (lang === 'mermaid') {
                return `<div class="mermaid">${code}</div>`;
            }
            return `<pre><code class="language-${lang || ''}">${code}</code></pre>`;
        };
        
        marked.setOptions({
            renderer: renderer,
            breaks: true,
            gfm: true
        });
    }

    // Store original welcome message
    const welcomeEl = document.getElementById('welcomeMessage');
    if (welcomeEl) {
        originalWelcomeHTML = welcomeEl.outerHTML;
    }

    // Initial load
    await loadStats();
    await loadHistory();
    initDashboardHub(); // Phase 4

    // Set up event listeners
    setupEventListeners();

    // Refresh stats every 30 seconds
    setInterval(loadStats, 30000);

    // Phase 2: Pilot System Health
    checkSystemHealth();
    setInterval(checkSystemHealth, 60000); // Check health every 60s
}

function setupEventListeners() {
    const chatForm = document.getElementById('chatForm');
    const regionSelect = document.getElementById('region');

    chatForm.addEventListener('submit', handleChatSubmit);
    regionSelect.addEventListener('change', handleRegionChange);

    // Capability tab click handlers
    document.querySelectorAll('.capability-item[data-capability]').forEach(item => {
        item.addEventListener('click', () => {
            const capId = item.getAttribute('data-capability');
            selectCapability(capId);
        });
    });

    // Context bar clear button
    const clearBtn = document.getElementById('contextClearBtn');
    if (clearBtn) {
        clearBtn.addEventListener('click', clearCapability);
    }
    
    // Admin tool tabs
    const tabFeedback = document.getElementById('tab-feedback');
    if (tabFeedback) tabFeedback.addEventListener('click', showFeedbackReport);
    
    const tabIntegrations = document.getElementById('tab-integrations');
    if (tabIntegrations) tabIntegrations.addEventListener('click', showIntegrationsStatus);
    
    const tabStandup = document.getElementById('tab-standup');
    if (tabStandup) tabStandup.addEventListener('click', showStandupReport);

    // File upload logic
    const uploadBtn = document.getElementById('uploadBtn');
    const fileInput = document.getElementById('fileInput');
    if (uploadBtn && fileInput) {
        uploadBtn.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', handleFileUpload);
    }

    // Activity Feed Toggle
    const activityBtn = document.getElementById('activityBtn');
    const closeActivityBtn = document.getElementById('closeActivityBtn');
    const activityOverlay = document.getElementById('activityOverlay');
    
    if (activityBtn && activityOverlay) {
        activityBtn.addEventListener('click', () => {
            activityOverlay.style.display = 'flex';
            loadActivities();
        });
    }
    if (closeActivityBtn && activityOverlay) {
        closeActivityBtn.addEventListener('click', () => {
            activityOverlay.style.display = 'none';
        });
    }

    // Clear history view button
    const clearHistoryBtn = document.getElementById('clearHistoryBtn');
    if (clearHistoryBtn) {
        clearHistoryBtn.addEventListener('click', () => {
            const historyList = document.getElementById('historyList');
            if (historyList) historyList.innerHTML = '<div class="history-empty">No previous queries</div>';
        });
    }

    // Polling for activities if panel is open
    setInterval(() => {
        if (activityOverlay && activityOverlay.style.display === 'flex') {
            loadActivities();
        }
    }, 15000);
}

async function handleFileUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    // Reset input
    e.target.value = '';

    const loadingId = addLoadingMessage();
    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE}/api/upload`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error('Upload failed');
        const data = await response.json();

        removeLoadingMessage(loadingId);
        
        // Store in session memory
        lastUploadedFileMetadata = {
            filename: data.filename,
            type: data.metadata.type,
            analysis_summary: data.analysis
        };

        // Add system message about upload
        addSystemMessage(`📁 File uploaded: ${file.name}`);

        // Automatically trigger analysis query
        const analysisQuery = `Analyze the uploaded report: ${file.name}. ${data.analysis}`;
        addUserMessage(`Analyzing ${file.name}...`);
        
        // Show another loading for the "Analysis"
        const analysisLoadingId = addLoadingMessage();
        
        // Simulate a slight delay for "thoughtful" analysis
        setTimeout(async () => {
            removeLoadingMessage(analysisLoadingId);
            addAgentMessage({
                answer: `### 📊 Report Analysis: ${file.name}\n\n${data.analysis}\n\nI have processed the technical specifications from this document. It indicates several items that may require your attention regarding Product Care sustenance.\n\n**Metadata:**\n- Type: ${data.metadata.type}\n- Rows/Size: ${data.metadata.row_count || data.metadata.size}\n- Status: Indexed for context`,
                intent: 'general_product_care',
                confidence: 1.0,
                region: currentRegion,
                metadata: data.metadata
            });
        }, 800);

    } catch (error) {
        console.error('Upload error:', error);
        removeLoadingMessage(loadingId);
        addErrorMessage(`Failed to upload ${file.name}. Please try again.`);
    }
}

// ─── Capability Tab Logic ───────────────────────────────────────────────

async function selectCapability(capId) {
    // If clicking the same tab, toggle it off
    if (activeCapability === capId) {
        clearCapability();
        return;
    }

    activeCapability = capId;

    // Update sidebar active state
    document.querySelectorAll('.capability-item[data-capability]').forEach(item => {
        item.classList.remove('active');
    });
    const activeItem = document.querySelector(`.capability-item[data-capability="${capId}"]`);
    if (activeItem) {
        activeItem.classList.add('active');
    }

    let info = null;
    
    // Fetch capability info from API
    try {
        const response = await fetch(`${API_BASE}/api/capability/${capId}/info`);
        if (!response.ok) throw new Error('Failed to fetch capability info');
        info = await response.json();

    // Hide Dashboard Hub and Admin Views if visible
    const hub = document.getElementById('dashboardHub');
    if (hub) hub.style.display = 'none';
    const feedbackView = document.getElementById('feedbackReportView');
    if (feedbackView) feedbackView.style.display = 'none';
    const integView = document.getElementById('integrationsView');
    if (integView) integView.style.display = 'none';
    const mainContainer = document.getElementById('mainContainer');
    if (mainContainer) mainContainer.style.display = 'flex';

    // Show context bar
        showContextBar(info);

        // Update welcome panel with capability-specific content
        showCapabilityWelcome(info);

        // Update chat input placeholder
        const chatInput = document.getElementById('chatInput');
        chatInput.placeholder = `Ask about ${info.name}...`;

    } catch (error) {
        console.error('Error fetching capability info:', error);
        // Still set the capability even if info fetch fails
        showContextBar({ icon: '🔧', name: capId.replace(/_/g, ' ') });
    }

    // Auto-Briefing Feature
    if (info) {
        // Show loading
        const loadingId = addLoadingMessage();
        try {
            const briefRes = await fetch(`${API_BASE}/api/capability/${capId}/briefing`);
            if (briefRes.ok) {
                const briefData = await briefRes.json();
                removeLoadingMessage(loadingId);
                // Render as an agent message
                addAgentMessage({
                    answer: briefData.briefing,
                    intent: capId,
                    confidence: 1.0,
                    region: currentRegion,
                    owner: info.owner
                });
            } else {
                removeLoadingMessage(loadingId);
            }
        } catch (error) {
            console.error('Error fetching briefing:', error);
            removeLoadingMessage(loadingId);
        }
    }
}

function clearCapability() {
    activeCapability = null;

    // Remove active state from all tabs
    document.querySelectorAll('.capability-item[data-capability]').forEach(item => {
        item.classList.remove('active');
    });

    // Hide context bar
    const contextBar = document.getElementById('capabilityContextBar');
    if (contextBar) contextBar.style.display = 'none';

    // Restore original welcome message
    restoreOriginalWelcome();

    // Show Dashboard Hub
    const hub = document.getElementById('dashboardHub');
    if (hub) hub.style.display = 'block';
    
    const feedbackView = document.getElementById('feedbackReportView');
    if (feedbackView) feedbackView.style.display = 'none';
    const integView = document.getElementById('integrationsView');
    if (integView) integView.style.display = 'none';
    const mainContainer = document.getElementById('mainContainer');
    if (mainContainer) mainContainer.style.display = 'flex';

    // Reset placeholder
    const chatInput = document.getElementById('chatInput');
    chatInput.placeholder = 'Ask me anything about product care...';
}

function showContextBar(info) {
    const contextBar = document.getElementById('capabilityContextBar');
    const contextIcon = document.getElementById('contextIcon');
    const contextName = document.getElementById('contextName');

    contextIcon.textContent = info.icon || '🔧';
    contextName.textContent = info.name || activeCapability;
    contextBar.style.display = 'flex';
}

function showCapabilityWelcome(info) {
    const messagesContainer = document.getElementById('chatMessages');

    // Remove existing welcome message
    const existingWelcome = document.getElementById('welcomeMessage');
    if (existingWelcome) existingWelcome.remove();

    // Build stats HTML
    let statsHtml = '';
    if (info.stats && Object.keys(info.stats).length > 0) {
        statsHtml = '<div class="cap-welcome-stats">';
        for (const [key, value] of Object.entries(info.stats)) {
            statsHtml += `
                <div class="cap-stat-chip">
                    <span class="cap-stat-value">${value}</span>
                    <span class="cap-stat-label">${key}</span>
                </div>
            `;
        }
        statsHtml += '</div>';
    }

    // Build suggested queries HTML
    let queriesHtml = '';
    if (info.suggested_queries && info.suggested_queries.length > 0) {
        queriesHtml = '<div class="example-queries">';
        for (const q of info.suggested_queries) {
            queriesHtml += `<button class="example-query" onclick="sendExampleQuery('${q.replace(/'/g, "\\'")}')">${escapeHtml(q)}</button>`;
        }
        queriesHtml += '</div>';
    }

    // Build owner HTML
    let ownerHtml = '';
    if (info.owner) {
        ownerHtml = `<div class="cap-owner-info">👤 Owner: <strong>${escapeHtml(info.owner.name)}</strong> — ${escapeHtml(info.owner.role)}</div>`;
    }

    const welcomeDiv = document.createElement('div');
    welcomeDiv.className = 'welcome-message capability-welcome';
    welcomeDiv.id = 'welcomeMessage';
    welcomeDiv.innerHTML = `
        <div class="welcome-icon">${info.icon || '🔧'}</div>
        <h3>${escapeHtml(info.name)}</h3>
        <p class="cap-description">${escapeHtml(info.description)}</p>
        ${statsHtml}
        <div class="cap-guidance">
            <strong>💡 Guidance:</strong> ${escapeHtml(info.guidance || '')}
        </div>
        ${ownerHtml}
        <p><strong>Try asking:</strong></p>
        ${queriesHtml}
    `;

    // Insert at beginning of messages container
    messagesContainer.insertBefore(welcomeDiv, messagesContainer.firstChild);

    // Render diagrams if any
    if (window.mermaid) {
        mermaid.run();
    }
}

function restoreOriginalWelcome() {
    const messagesContainer = document.getElementById('chatMessages');
    const existingWelcome = document.getElementById('welcomeMessage');
    if (existingWelcome) existingWelcome.remove();

    // Only restore if there are no chat messages (just welcome state)
    const hasMessages = messagesContainer.querySelector('.message');
    if (!hasMessages && originalWelcomeHTML) {
        const temp = document.createElement('div');
        temp.innerHTML = originalWelcomeHTML;
        messagesContainer.insertBefore(temp.firstChild, messagesContainer.firstChild);
    }
}

// ─── Existing Chat Logic (with capability support) ──────────────────────

function handleRegionChange(e) {
    currentRegion = e.target.value;
    addSystemMessage(`Region changed to ${currentRegion}`);
}

async function handleChatSubmit(e) {
    e.preventDefault();

    const input = document.getElementById('chatInput');
    const query = input.value.trim();

    if (!query) return;

    // Clear input
    input.value = '';

    // Hide welcome message on first query
    const welcome = document.getElementById('welcomeMessage');
    if (welcome) welcome.style.display = 'none';

    // Add user message
    addUserMessage(query);

    // Show loading
    const loadingId = addLoadingMessage();

    try {
        // Build request body — include capability if tab is active
        const body = {
            query: query,
            region: currentRegion,
            context: {}
        };

        if (activeCapability) {
            body.capability = activeCapability;
        }

        if (lastUploadedFileMetadata) {
            body.context.file_metadata = lastUploadedFileMetadata;
        }

        // Send query to API
        const response = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(body)
        });

        if (!response.ok) {
            throw new Error('Failed to get response from agent');
        }

        const data = await response.json();

        // Remove loading message
        removeLoadingMessage(loadingId);

        // Add agent response
        addAgentMessage(data);

        // Refresh stats and history
        await loadStats();
        await loadHistory();

    } catch (error) {
        console.error('Error:', error);
        removeLoadingMessage(loadingId);
        addErrorMessage('Sorry, I encountered an error. Please try again.');
    }
}

function sendExampleQuery(query) {
    const input = document.getElementById('chatInput');
    input.value = query;
    document.getElementById('chatForm').dispatchEvent(new Event('submit'));
}

function addUserMessage(text) {
    const messagesContainer = document.getElementById('chatMessages');

    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';

    messageDiv.innerHTML = `
        <div class="message-avatar">👤</div>
        <div class="message-content">
            <div class="message-text">${escapeHtml(text)}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

function addAgentMessage(data) {
    const messagesContainer = document.getElementById('chatMessages');

    const messageDiv = document.createElement('div');
    messageDiv.className = 'message agent';

    // Format the answer with markdown-like rendering
    const formattedAnswer = formatAgentResponse(data.answer);

    // Show a "scoped" badge if the response was forced to a capability
    const scopedBadge = activeCapability ? `<span class="scoped-badge">🔒 Scoped</span>` : '';

    // Handle metadata badges (Phase 2 feature)
    let extraBadges = '';
    if (data.metadata) {
        if (data.metadata.impact_level) {
            const impactClass = data.metadata.impact_level.toLowerCase();
            extraBadges += `<span class="stat-badge ${impactClass}">${data.metadata.impact_level} Impact</span>`;
        }
        if (data.metadata.type) {
            extraBadges += `<span class="intent-badge">File: ${data.metadata.type}</span>`;
        }
    }

    let metaHtml = `
        <span class="intent-badge">${formatIntent(data.intent)}</span>
        ${scopedBadge}
        ${extraBadges}
        <span>Confidence: ${(data.confidence * 100).toFixed(0)}%</span>
        <span>Region: ${data.region}</span>
        ${data.owner ? `<span>| 👤 Owner: <span class="owner-name" title="${data.owner.email}">${data.owner.name}</span></span>` : ''}
    `;

    messageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="message-text">${formattedAnswer}</div>
            <div class="message-meta">${metaHtml}</div>
        </div>
    `;

    // Add action buttons if applicable
    if (data.intent !== 'general_product_care' && data.owner) {
        const actionDiv = document.createElement('div');
        actionDiv.className = 'message-actions';

        const emailBtn = document.createElement('button');
        emailBtn.className = 'action-btn email-btn';
        emailBtn.innerHTML = '📧 Email Owner';
        emailBtn.onclick = (e) => sendEmailNotification(e.target, data);

        actionDiv.appendChild(emailBtn);
        messageDiv.querySelector('.message-content').appendChild(actionDiv);
    }

    // Phase 4: Add Download Analysis button
    const exportDiv = document.createElement('div');
    exportDiv.className = 'message-actions export-actions';
    const downloadBtn = document.createElement('button');
    downloadBtn.className = 'action-btn download-btn';
    downloadBtn.innerHTML = '📥 Download Analysis';
    downloadBtn.onclick = (e) => exportAnalysis(e.target, data);
    exportDiv.appendChild(downloadBtn);
    messageDiv.querySelector('.message-content').appendChild(exportDiv);

    // Phase 2: Pilot Feedback Widget
    if (data.intent) {
        const feedbackDiv = document.createElement('div');
        feedbackDiv.className = 'feedback-widget';
        feedbackDiv.innerHTML = `
            <div class="rating-prompt">Rate this response:</div>
            <div class="star-rating">
                <span data-rating="1">★</span><span data-rating="2">★</span><span data-rating="3">★</span><span data-rating="4">★</span><span data-rating="5">★</span>
            </div>
        `;
        const stars = feedbackDiv.querySelectorAll('.star-rating span');
        stars.forEach(star => {
            star.onclick = () => submitFeedback(star.dataset.rating, data.intent, data.answer, feedbackDiv);
            star.onmouseover = () => {
                stars.forEach(s => s.style.color = s.dataset.rating <= star.dataset.rating ? 'var(--color-accent-primary)' : 'var(--color-text-muted)');
            };
            star.onmouseout = () => {
                stars.forEach(s => s.style.color = s.classList.contains('active') ? 'var(--color-accent-primary)' : 'var(--color-text-muted)');
            };
        });
        messageDiv.querySelector('.message-content').appendChild(feedbackDiv);
    }

    messagesContainer.appendChild(messageDiv);

    // Render Mermaid diagrams after adding to DOM
    if (window.mermaid && data.answer.includes('```mermaid')) {
        setTimeout(() => {
            messageDiv.querySelectorAll('.mermaid').forEach(m => {
                m.addEventListener('click', () => handleDiagramZoom(m));
                m.title = "Click to enlarge";
                m.style.cursor = "zoom-in";
            });
            mermaid.run({
                nodes: messageDiv.querySelectorAll('.mermaid')
            });
        }, 50);
    }

    scrollToBottom();
}

function addLoadingMessage() {
    const messagesContainer = document.getElementById('chatMessages');

    const loadingDiv = document.createElement('div');
    const loadingId = 'loading-' + Date.now();
    loadingDiv.id = loadingId;
    loadingDiv.className = 'loading-message message agent';

    loadingDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="loading-dots">
                <div class="loading-dot"></div>
                <div class="loading-dot"></div>
                <div class="loading-dot"></div>
            </div>
        </div>
    `;

    messagesContainer.appendChild(loadingDiv);
    scrollToBottom();

    return loadingId;
}

function removeLoadingMessage(loadingId) {
    const loadingElement = document.getElementById(loadingId);
    if (loadingElement) {
        loadingElement.remove();
    }
}

function addSystemMessage(text) {
    const messagesContainer = document.getElementById('chatMessages');

    const messageDiv = document.createElement('div');
    messageDiv.className = 'message system';
    messageDiv.style.cssText = 'text-align: center; color: var(--text-muted); font-size: 0.875rem; margin: 1rem 0;';

    messageDiv.innerHTML = `<em>${escapeHtml(text)}</em>`;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

function addErrorMessage(text) {
    const messagesContainer = document.getElementById('chatMessages');

    const messageDiv = document.createElement('div');
    messageDiv.className = 'message agent';

    messageDiv.innerHTML = `
        <div class="message-avatar">⚠️</div>
        <div class="message-content">
            <div class="message-text" style="color: #ff6b6b;">${escapeHtml(text)}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

function formatAgentResponse(text) {
    if (window.marked) {
        // Use marked for professional Markdown rendering (tables, etc.)
        return marked.parse(text);
    }

    // Fallback: Simple markdown-like formatting
    let formatted = escapeHtml(text);

    // Headers (## Header)
    formatted = formatted.replace(/^## (.+)$/gm, '<h3 style="font-size: 1.25rem; font-weight: 700; margin: 1rem 0 0.5rem 0;">$1</h3>');

    // Bold (**text**)
    formatted = formatted.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // Checkmarks and symbols
    formatted = formatted.replace(/✅/g, '<span style="color: #51cf66;">✅</span>');
    formatted = formatted.replace(/❌/g, '<span style="color: #ff6b6b;">❌</span>');
    formatted = formatted.replace(/⚠️/g, '<span style="color: #ffd43b;">⚠️</span>');
    formatted = formatted.replace(/🔴/g, '<span style="color: #ff6b6b;">🔴</span>');

    // Line breaks
    formatted = formatted.replace(/\n/g, '<br>');

    // Horizontal rules (---)
    formatted = formatted.replace(/<br>---<br>/g, '<hr style="border: none; border-top: 1px solid var(--border-color); margin: 1rem 0;">');

    return formatted;
}

function formatIntent(intent) {
    return intent.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function sendEmailNotification(btn, data) {
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = 'Sending...';

    try {
        const response = await fetch(`${API_BASE}/api/mail/send`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                intent: data.intent,
                query: data.query,
                answer: data.answer,
                region: data.region
            })
        });

        const result = await response.json();

        if (result.status === 'success') {
            btn.innerHTML = '✅ Sent to ' + data.owner.name;
            btn.classList.add('sent');
        } else {
            btn.innerHTML = '❌ Failed';
            setTimeout(() => {
                btn.innerHTML = originalText;
                btn.disabled = false;
            }, 3000);
        }
    } catch (error) {
        console.error('Email error:', error);
        btn.innerHTML = '❌ Error';
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }, 3000);
    }
}

function scrollToBottom() {
    const messagesContainer = document.getElementById('chatMessages');
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);

        if (!response.ok) {
            console.error('Failed to load stats');
            return;
        }

        const stats = await response.json();

        // Update stat values
        document.getElementById('stat-pcns').textContent = stats.pending_pcns || 0;
        document.getElementById('stat-components').textContent = stats.critical_components || 0;
        document.getElementById('stat-failures').textContent = stats.repeat_failures || 0;
        document.getElementById('stat-queries').textContent = stats.total_queries || 0;

    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// ─── Phase 3: History & Activities ───────────────────────────────────

async function loadHistory() {
    const historyList = document.getElementById('historyList');
    if (!historyList) return;

    try {
        const response = await fetch(`${API_BASE}/api/history?limit=15`);
        const history = await response.json();

        if (history.length === 0) {
            historyList.innerHTML = '<div class="history-empty">No previous queries</div>';
            return;
        }

        historyList.innerHTML = '';
        history.forEach(item => {
            const time = new Date(item.timestamp).toLocaleDateString([], { month: 'short', day: 'numeric' });
            const div = document.createElement('div');
            div.className = 'history-item';
            div.innerHTML = `
                <div class="history-query">${item.query}</div>
                <div class="history-meta">
                    <span>${formatIntent(item.intent)}</span>
                    <span>${time}</span>
                </div>
            `;
            div.onclick = () => replayHistoryItem(item);
            historyList.appendChild(div);
        });
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

function replayHistoryItem(item) {
    // Clear current chat
    const messageContainer = document.getElementById('chatMessages');
    if (messageContainer) messageContainer.innerHTML = '';
    
    // Clear welcome panel
    const welcomePanel = document.getElementById('welcomeMessage');
    if (welcomePanel) welcomePanel.style.display = 'none';

    // Show messages
    addUserMessage(item.query);
    addAgentMessage({
        answer: item.response,
        intent: item.intent,
        confidence: 1.0,
        region: item.region || 'Global'
    });
}

async function loadActivities() {
    const activityList = document.getElementById('activityList');
    if (!activityList) return;

    try {
        const response = await fetch(`${API_BASE}/api/activities?limit=10`);
        const activities = await response.json();

        if (activities.length === 0) {
            activityList.innerHTML = '<div class="history-empty">No recent activities</div>';
            return;
        }

        activityList.innerHTML = '';
        activities.forEach(a => {
            const time = new Date(a.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            const item = document.createElement('div');
            item.className = 'activity-item';
            item.innerHTML = `
                <span class="activity-tag">${a.action.replace(/_/g, ' ')}</span>
                <div class="activity-summary">${a.summary}</div>
                <div class="activity-time">${time} • Record: ${a.record_id || 'N/A'}</div>
            `;
            activityList.appendChild(item);
        });
    } catch (error) {
        console.error('Failed to load activities:', error);
    }
}
// ─── Phase 4: Visual Intelligence ───────────────────────────────────

let charts = {};

async function initDashboardHub() {
    const hub = document.getElementById('dashboardHub');
    if (!hub) return;

    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        const data = await response.json();
        
        if (data.charts) {
            renderCharts(data.charts);
        }
    } catch (error) {
        console.error('Failed to init dashboard hub:', error);
    }
}

function renderCharts(chartData) {
    const ctxPcn = document.getElementById('pcnImpactChart');
    const ctxFailure = document.getElementById('failureTrendChart');
    const ctxComp = document.getElementById('compLifecycleChart');

    if (!ctxPcn || !ctxFailure || !ctxComp) return;

    // Destroy existing charts if any
    Object.values(charts).forEach(c => c.destroy());

    // 1. PCN Impact (Doughnut)
    charts.pcn = new Chart(ctxPcn, {
        type: 'doughnut',
        data: {
            labels: Object.keys(chartData.pcn_impact),
            datasets: [{
                data: Object.values(chartData.pcn_impact),
                backgroundColor: ['#ef4444', '#f59e0b', '#3b82f6'],
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom', labels: { color: '#a1a1aa' } } }
        }
    });

    // 2. Failure Trends (Line)
    const trendLabels = Object.keys(chartData.failure_trends).sort();
    charts.failure = new Chart(ctxFailure, {
        type: 'line',
        data: {
            labels: trendLabels.map(l => {
                const [y, m] = l.split('-');
                return new Date(y, m-1).toLocaleString('default', { month: 'short' });
            }),
            datasets: [{
                label: 'Field Failures',
                data: trendLabels.map(l => chartData.failure_trends[l]),
                borderColor: '#FFC20E',
                backgroundColor: 'rgba(255, 194, 14, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#71717a' } },
                x: { grid: { display: false }, ticks: { color: '#71717a' } }
            }
        }
    });

    // 3. Component Status (Bar)
    charts.comp = new Chart(ctxComp, {
        type: 'bar',
        data: {
            labels: Object.keys(chartData.component_status),
            datasets: [{
                data: Object.values(chartData.component_status),
                backgroundColor: 'rgba(255, 255, 255, 0.05)',
                borderColor: '#FFC20E',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#71717a' } },
                x: { grid: { display: false }, ticks: { color: '#71717a' } }
            }
        }
    });
}

function handleDiagramZoom(el) {
    const overlay = document.createElement('div');
    overlay.className = 'fullscreen-overlay';
    overlay.innerHTML = `
        <button class="overlay-close">✕</button>
        <div class="overlay-content">${el.outerHTML}</div>
    `;
    document.body.appendChild(overlay);
    overlay.style.display = 'flex';
    
    overlay.querySelector('.overlay-close').onclick = () => {
        overlay.remove();
    };
}

function exportAnalysis(btn, data) {
    const content = `ESAB PRODUCT CARE ANALYSIS\n==========================\n\nQuery: ${data.query}\nIntent: ${data.intent}\nConfidence: ${data.confidence}\n\nRegion: ${data.region}\n\nResponse:\n${data.answer}`;
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `ESAB_Analysis_${new Date().toISOString().split('T')[0]}.txt`;
    a.click();
    btn.innerHTML = '✅ Downloaded';
    setTimeout(() => { btn.innerHTML = '📥 Download Analysis'; }, 2000);
}

// ─── Phase 2: Pilot System Features ───────────────────────────────────

async function checkSystemHealth() {
    const indicator = document.querySelector('.status-indicator');
    const textEl = document.getElementById('systemStatusText');
    if (!indicator || !textEl) return;
    
    try {
        const res = await fetch(`${API_BASE}/api/health`);
        const health = await res.json();
        
        let statusClass = 'healthy';
        if (health.status !== 'healthy') statusClass = 'degraded';
        
        // Critical subsystem check (Database)
        const dbStatus = health.subsystems?.database?.status;
        if (dbStatus !== 'ok') {
            statusClass = dbStatus === 'error' ? 'offline' : 'degraded';
        }
        
        indicator.className = `status-indicator ${statusClass}`;
        textEl.textContent = health.status === 'healthy' ? 'All Systems Operational' : 'Degraded Performance';
        
        const llmOk = health.subsystems?.llm?.status === 'ok';
        const intMode = health.integrations?.mode || '-';
        
        textEl.parentElement.title = `Subsystems:\n- Database: ${dbStatus === 'ok' ? 'OK' : 'Error'}\n- LLM Engine: ${llmOk ? 'OK' : 'Offline'}\n\nIntegrations Mode: ${intMode}`;
        
    } catch (err) {
        console.error('Health check failed:', err);
        indicator.className = 'status-indicator offline';
        textEl.textContent = 'System Offline';
    }
}

async function submitFeedback(rating, intent, aiResponse, widgetEl) {
    const stars = widgetEl.querySelectorAll('.star-rating span');
    stars.forEach(s => {
        if (s.dataset.rating <= rating) s.classList.add('active');
        else s.classList.remove('active');
        s.style.pointerEvents = 'none'; 
    });
    
    if (!widgetEl.querySelector('.feedback-comment-box')) {
        const commentBox = document.createElement('div');
        commentBox.className = 'feedback-comment-box';
        commentBox.style.marginTop = '0.5rem';
        commentBox.style.display = 'flex';
        commentBox.style.gap = '0.5rem';
        commentBox.style.width = '100%';
        commentBox.innerHTML = `
            <input type="text" placeholder="Optional: why this rating?" style="flex:1; padding:4px 8px; font-size:0.8rem; background:rgba(0,0,0,0.2); border:1px solid rgba(255,255,255,0.1); border-radius:4px; color:#fff;" />
            <button class="icon-btn-sm" style="background:var(--color-accent-subtle); color:var(--color-accent-primary);">Submit</button>
        `;
        widgetEl.appendChild(commentBox);
        
        commentBox.querySelector('button').onclick = async () => {
            const comment = commentBox.querySelector('input').value;
            commentBox.innerHTML = '<span style="font-size:0.8rem; color:#10b981;">✅ Feedback received!</span>';
            
            await fetch(`${API_BASE}/api/feedback/submit`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ rating: parseInt(rating), comment: comment, intent_context: intent, ai_response_snippet: aiResponse.substring(0, 500) })
            });
        };
    }
}

async function showFeedbackReport() {
    clearCapability();
    
    document.querySelectorAll('.capability-item').forEach(item => item.classList.remove('active'));
    
    const tabFeedback = document.getElementById('tab-feedback');
    if(tabFeedback) tabFeedback.classList.add('active');
    
    const mainContainer = document.getElementById('mainContainer');
    if(mainContainer) mainContainer.style.display = 'none';
    
    document.getElementById('integrationsView').style.display = 'none';
    
    const view = document.getElementById('feedbackReportView');
    view.style.display = 'flex';
    view.style.flexDirection = 'column';
    
    try {
        const res = await fetch(`${API_BASE}/api/feedback/stats`);
        const data = await res.json();
        
        document.getElementById('avgRatingDisp').textContent = data.average_rating.toFixed(1);
        
        const ctx = document.getElementById('ratingDistChart');
        if (charts.feedback) charts.feedback.destroy();
        charts.feedback = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['1 Star', '2 Stars', '3 Stars', '4 Stars', '5 Stars'],
                datasets: [{
                    data: [data.rating_distribution[1], data.rating_distribution[2], data.rating_distribution[3], data.rating_distribution[4], data.rating_distribution[5]],
                    backgroundColor: ['#ef4444', '#f59e0b', '#FFC20E', '#10b981', '#059669'],
                }]
            },
            options: {
                responsive: true, maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, grid: {color: 'rgba(255,255,255,0.05)'} } }
            }
        });
        
        const tbody = document.getElementById('feedbackTableBody');
        tbody.innerHTML = '';
        data.recent_feedback.forEach(f => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${new Date(f.timestamp).toLocaleDateString()}</td>
                <td style="color:var(--color-accent-primary)">${'★'.repeat(f.rating)}${'☆'.repeat(5-f.rating)}</td>
                <td><span class="intent-badge">${f.intent_context}</span></td>
                <td>${escapeHtml(f.comment || '-')}</td>
            `;
            tbody.appendChild(tr);
        });
        
    } catch(e) { console.error('Feedback loading issue', e); }
}

async function showIntegrationsStatus() {
    clearCapability();
    
    document.querySelectorAll('.capability-item').forEach(item => item.classList.remove('active'));
    
    const tabIntegrations = document.getElementById('tab-integrations');
    if(tabIntegrations) tabIntegrations.classList.add('active');
    
    const mainContainer = document.getElementById('mainContainer');
    if(mainContainer) mainContainer.style.display = 'none';
    
    document.getElementById('feedbackReportView').style.display = 'none';
    
    const view = document.getElementById('integrationsView');
    view.style.display = 'flex';
    view.style.flexDirection = 'column';
    
    try {
        const res = await fetch(`${API_BASE}/api/integrations/status`);
        const data = await res.json();
        
        const grid = document.getElementById('integrationsGrid');
        grid.innerHTML = '';
        
        for (const [sys, info] of Object.entries(data.connectors)) {
            const liveCls = info.live ? 'live' : 'mock';
            grid.innerHTML += `
                <div class="integration-card">
                    <h3>
                        <span style="text-transform: capitalize;">${sys}</span>
                        <span class="integration-status ${liveCls}">${info.live ? 'LIVE' : 'MOCK'}</span>
                    </h3>
                    <p style="font-size:0.85rem; color:var(--color-text-muted); margin-bottom:1rem;">Connector: <strong>${info.name}</strong></p>
                    <div style="font-size:0.8rem;">
                        <div style="display:flex; justify-content:space-between; margin-bottom:0.25rem;">
                            <span>Config Key:</span> <code style="color:var(--color-accent-primary)">${info.config_key}</code>
                        </div>
                        <div style="display:flex; justify-content:space-between;">
                            <span>Response Time:</span> <span>${info.live ? '< 200ms' : '0ms'}</span>
                        </div>
                    </div>
                </div>
            `;
        }
        
    } catch(e) { console.error('Integrations loading issue', e); }
}

async function showStandupReport() {
    clearCapability();
    
    document.querySelectorAll('.capability-item').forEach(item => item.classList.remove('active'));
    
    const tabStandup = document.getElementById('tab-standup');
    if (tabStandup) tabStandup.classList.add('active');
    
    const mainContainer = document.getElementById('mainContainer');
    if (mainContainer) mainContainer.style.display = 'none';
    
    const feedbackView = document.getElementById('feedbackReportView');
    if (feedbackView) feedbackView.style.display = 'none';
    
    const integView = document.getElementById('integrationsView');
    if (integView) integView.style.display = 'none';
    
    const view = document.getElementById('standupView');
    if (view) {
        view.style.display = 'flex';
        view.style.flexDirection = 'column';
    }
    
    // Initialize date filter if empty
    const dateFilter = document.getElementById('standupDateFilter');
    if (!dateFilter.value) {
        dateFilter.value = new Date().toISOString().split('T')[0];
    }
    
    // ─── Toast helper for beautiful notifications ───
    function showToast(message, type = 'success') {
        const existing = document.getElementById('app-toast');
        if (existing) existing.remove();
        
        const toast = document.createElement('div');
        toast.id = 'app-toast';
        toast.style.cssText = `
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            background: var(--color-bg-elevated);
            border: 1px solid ${type === 'success' ? 'var(--color-status-success)' : 'var(--color-status-warning)'};
            padding: 1rem 1.5rem;
            border-radius: var(--radius-md);
            box-shadow: var(--shadow-lg);
            z-index: 9999;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            animation: slide-in-right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            color: var(--color-text-primary);
            font-size: 0.9rem;
        `;
        toast.innerHTML = `
            <span style="font-size: 1.25rem;">${type === 'success' ? '✅' : '⚠️'}</span>
            <div>${escapeHtml(message)}</div>
        `;
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.style.animation = 'fade-out 0.3s forwards';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    // Bind listeners
    document.getElementById('refreshStandupBtn').onclick = loadStandupData;
    document.getElementById('standupDateFilter').onchange = loadStandupData;
    
    // Remind All Pending handler
    document.getElementById('remindAllBtn').onclick = async () => {
        const dateFilter = document.getElementById('standupDateFilter').value;
        const res = await fetch(`${API_BASE}/api/standup/status?filter_date=${dateFilter}`);
        const statusData = await res.json();
        
        const pendingMembers = statusData.members
            .filter(m => !m.submitted)
            .map(m => m.name);
            
        if (pendingMembers.length === 0) {
            showToast('All team members have already submitted for this date!', 'success');
            return;
        }
        
        const remindBtn = document.getElementById('remindAllBtn');
        const originalText = remindBtn.innerHTML;
        remindBtn.innerHTML = 'Sending Reminders...';
        remindBtn.disabled = true;
        
        try {
            const remindRes = await fetch(`${API_BASE}/api/standup/remind`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    member_names: pendingMembers,
                    filter_date: dateFilter
                })
            });
            
            if (remindRes.ok) {
                showToast(`Reminders sent successfully to ${pendingMembers.length} members! (Logged to data/email_logs.txt)`, 'success');
            } else {
                showToast('Failed to send reminders.', 'error');
            }
        } catch (err) {
            console.error('Failed to send reminders:', err);
            showToast('Error sending reminders.', 'error');
        } finally {
            remindBtn.innerHTML = originalText;
            remindBtn.disabled = false;
        }
    };
    
    document.getElementById('standupForm').onsubmit = async (e) => {
        e.preventDefault();
        const btn = e.target.querySelector('button[type="submit"]');
        const originalText = btn.innerHTML;
        btn.innerHTML = 'Submitting...';
        btn.disabled = true;
        
        try {
            const res = await fetch(`${API_BASE}/api/standup`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_name: document.getElementById('standupName').value,
                    yesterday_activity: document.getElementById('standupYesterday').value,
                    today_activity: document.getElementById('standupToday').value,
                    blockers: document.getElementById('standupBlockers').value || 'None'
                })
            });
            if (res.ok) {
                e.target.reset();
                btn.innerHTML = '✅ Submitted';
                showToast('Standup submitted successfully!', 'success');
                loadStandupData();
            } else {
                btn.innerHTML = '❌ Error';
                showToast('Failed to submit standup.', 'error');
            }
        } catch (err) {
            console.error('Standup submission failed:', err);
            btn.innerHTML = '❌ Error';
            showToast('Error submitting standup.', 'error');
        }
        
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }, 3000);
    };
    
    await loadStandupData();
}

async function loadStandupData() {
    const dateFilter = document.getElementById('standupDateFilter').value;
    const tbody = document.getElementById('standupTableBody');
    if (!tbody) return;
    
    tbody.innerHTML = '<tr><td colspan="5" style="text-align: center;">Loading...</td></tr>';
    
    try {
        // 1. Fetch and render Submission Tracker Status
        const statusUrl = dateFilter ? `${API_BASE}/api/standup/status?filter_date=${dateFilter}` : `${API_BASE}/api/standup/status`;
        const statusRes = await fetch(statusUrl);
        const statusData = await statusRes.json();
        
        // Update Rates card
        const progressPercent = statusData.completion_rate;
        document.getElementById('standupProgressBar').style.width = progressPercent + '%';
        document.getElementById('standupProgressText').textContent = progressPercent + '% Complete';
        document.getElementById('standupProgressRatio').textContent = `${statusData.submitted_count} / ${statusData.total_members}`;
        
        // Update Grid card
        const teamGrid = document.getElementById('standupTeamGrid');
        if (teamGrid) {
            teamGrid.innerHTML = '';
            statusData.members.forEach(member => {
                const initials = member.name.split(' ').map(n => n[0]).join('');
                const card = document.createElement('div');
                card.style.cssText = `
                    background: var(--color-bg-elevated); 
                    border: 1px solid var(--color-border); 
                    border-radius: var(--radius-md); 
                    padding: 0.75rem; 
                    display: flex; 
                    align-items: center; 
                    justify-content: space-between; 
                    transition: all var(--transition-fast);
                `;
                
                card.innerHTML = `
                    <div style="display: flex; align-items: center; gap: 0.75rem;">
                        <div style="width: 32px; height: 32px; border-radius: var(--radius-full); background: ${member.submitted ? 'rgba(16, 185, 129, 0.15)' : 'rgba(255,255,255,0.05)'}; color: ${member.submitted ? 'var(--color-status-success)' : 'var(--text-secondary)'}; font-weight: 700; display: flex; align-items: center; justify-content: center; font-size: 0.85rem; border: 1px solid ${member.submitted ? 'rgba(16, 185, 129, 0.3)' : 'var(--color-border)'};">
                            ${initials}
                        </div>
                        <div>
                            <h4 style="font-size: 0.85rem; font-weight: 600; margin: 0;">${member.name}</h4>
                            <span style="font-size: 0.7rem; color: var(--text-muted); display: block;">${member.role}</span>
                        </div>
                    </div>
                    <div>
                        ${member.submitted 
                            ? `<span style="font-size: 0.7rem; color: var(--color-status-success); font-weight: 600; background: rgba(16, 185, 129, 0.1); padding: 2px 8px; border-radius: 12px; display: inline-block;">Logged</span>`
                            : `<button class="remind-single-btn" data-name="${member.name}" style="background: rgba(255, 194, 14, 0.1); color: var(--color-accent-primary); border: 1px solid rgba(255, 194, 14, 0.2); border-radius: var(--radius-sm); padding: 4px 8px; font-size: 0.7rem; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 4px; transition: all var(--transition-fast);">
                                 <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path></svg>
                                 Remind
                               </button>`
                        }
                    </div>
                `;
                
                // Add individual remind click handler
                const remindBtn = card.querySelector('.remind-single-btn');
                if (remindBtn) {
                    remindBtn.onclick = async () => {
                        const originalHtml = remindBtn.innerHTML;
                        remindBtn.innerHTML = '...';
                        remindBtn.disabled = true;
                        
                        // Local scoped toast wrapper since showToast is defined inside the parent scope
                        const localToast = (msg, type) => {
                            const existing = document.getElementById('app-toast');
                            if (existing) existing.remove();
                            const toast = document.createElement('div');
                            toast.id = 'app-toast';
                            toast.style.cssText = `
                                position: fixed;
                                bottom: 2rem;
                                right: 2rem;
                                background: var(--color-bg-elevated);
                                border: 1px solid ${type === 'success' ? 'var(--color-status-success)' : 'var(--color-status-warning)'};
                                padding: 1rem 1.5rem;
                                border-radius: var(--radius-md);
                                box-shadow: var(--shadow-lg);
                                z-index: 9999;
                                display: flex;
                                align-items: center;
                                gap: 0.75rem;
                                animation: slide-in-right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
                                color: var(--color-text-primary);
                                font-size: 0.9rem;
                            `;
                            toast.innerHTML = `
                                <span style="font-size: 1.25rem;">${type === 'success' ? '✅' : '⚠️'}</span>
                                <div>${escapeHtml(msg)}</div>
                            `;
                            document.body.appendChild(toast);
                            setTimeout(() => {
                                toast.style.animation = 'fade-out 0.3s forwards';
                                setTimeout(() => toast.remove(), 300);
                            }, 4000);
                        };

                        try {
                            const singleRes = await fetch(`${API_BASE}/api/standup/remind`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                    member_names: [member.name],
                                    filter_date: dateFilter
                                })
                            });
                            if (singleRes.ok) {
                                localToast(`Reminder email simulated successfully for ${member.name}!`, 'success');
                            } else {
                                localToast('Failed to remind member.', 'error');
                            }
                        } catch (err) {
                            console.error(err);
                            localToast('Error reminding member.', 'error');
                        } finally {
                            remindBtn.innerHTML = originalHtml;
                            remindBtn.disabled = false;
                        }
                    };
                }
                
                teamGrid.appendChild(card);
            });
        }
        
        // 2. Fetch and render logs table
        const url = dateFilter ? `${API_BASE}/api/standup?filter_date=${dateFilter}` : `${API_BASE}/api/standup`;
        const res = await fetch(url);
        const data = await res.json();
        
        tbody.innerHTML = '';
        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: var(--text-muted);">No standup records found.</td></tr>';
            return;
        }
        
        data.forEach(s => {
            const dateStr = s.date.split('T')[0]; // Extract YYYY-MM-DD
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><span class="date-badge">${dateStr}</span></td>
                <td style="font-weight: 600;">${escapeHtml(s.user_name)}</td>
                <td>${escapeHtml(s.yesterday_activity)}</td>
                <td>${escapeHtml(s.today_activity)}</td>
                <td style="${s.blockers && s.blockers.toLowerCase() !== 'none' ? 'color: #ff6b6b; font-weight: 600;' : 'color: var(--text-muted);'}">${escapeHtml(s.blockers || 'None')}</td>
            `;
            tbody.appendChild(tr);
        });
        
    } catch (e) {
        console.error('Standup loading issue', e);
        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: #ff6b6b;">Error loading data.</td></tr>';
    }
}
