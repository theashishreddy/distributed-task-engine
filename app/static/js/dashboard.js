// TaskPulse Live Dashboard Controller

let ws = null;
let allTasks = [];

const defaultPayloads = {
    PDF_REPORT: {
        title: "2025 Global Revenue & Predictive Audit",
        region: "Global",
        include_charts: true,
        anomaly_detection: true
    },
    CSV_PROCESSING: {
        dataset_name: "enterprise_customer_stream",
        row_count: 50000,
        z_score_threshold: 2.5
    },
    IMAGE_OPTIMIZATION: {
        batch_name: "marketing_product_assets",
        image_count: 10,
        target_width: 800,
        quality: 85,
        apply_watermark: true
    }
};

function init() {
    updatePayloadTemplate();
    connectWebSocket();
    fetchInitialData();
}

function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws/dashboard`;

    try {
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log("[WebSocket] Connected to TaskPulse live telemetry stream.");
            document.getElementById("sidebar-status").innerText = "ONLINE (WEBSOCKET)";
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.metrics) updateMetrics(data.metrics);
                if (data.tasks) {
                    allTasks = data.tasks;
                    renderTasks();
                }
            } catch (err) {
                console.error("Error parsing WebSocket frame:", err);
            }
        };

        ws.onclose = () => {
            console.log("[WebSocket] Disconnected. Reconnecting in 3s...");
            document.getElementById("sidebar-status").innerText = "RECONNECTING...";
            setTimeout(connectWebSocket, 3000);
        };

        ws.onerror = (err) => {
            console.warn("[WebSocket Error] Falling back to polling:", err);
            ws.close();
        };
    } catch (e) {
        console.warn("WebSocket initialization failed, falling back to HTTP polling");
        setInterval(fetchInitialData, 2000);
    }
}

async function fetchInitialData() {
    try {
        const [metricsRes, tasksRes] = await Promise.all([
            fetch("/api/v1/metrics"),
            fetch("/api/v1/tasks?limit=25")
        ]);

        if (metricsRes.ok) {
            const metrics = await metricsRes.json();
            updateMetrics(metrics);
        }

        if (tasksRes.ok) {
            const data = await tasksRes.json();
            allTasks = data.tasks;
            renderTasks();
        }
    } catch (e) {
        console.error("Failed to fetch initial telemetry data:", e);
    }
}

function updateMetrics(m) {
    document.getElementById("metric-workers").innerText = m.active_workers;
    document.getElementById("metric-mode").innerText = m.execution_mode;
    document.getElementById("sidebar-engine-mode").innerText = m.execution_mode;
    document.getElementById("metric-queue").innerText = m.queue_size;
    document.getElementById("metric-queue-badge").innerText = `${m.queue_size} Pending`;
    document.getElementById("metric-success-rate").innerText = `${m.success_rate_percentage}%`;
    document.getElementById("metric-total-tasks").innerText = `${m.total_tasks} Total`;
    document.getElementById("metric-avg-time").innerText = `${m.avg_execution_time_seconds}s`;
    document.getElementById("metric-storage").innerText = m.storage_backend;

    const healthBadge = document.getElementById("metric-health-badge");
    healthBadge.innerText = m.system_health;
    healthBadge.className = `badge ${m.system_health === "HEALTHY" ? "badge-success" : "badge-warning"}`;
}

function renderTasks() {
    const tbody = document.getElementById("task-tbody");
    const typeFilter = document.getElementById("filter-type").value;
    const statusFilter = document.getElementById("filter-status").value;

    const filtered = allTasks.filter(t => {
        if (typeFilter && t.task_type !== typeFilter) return false;
        if (statusFilter && t.status !== statusFilter) return false;
        return true;
    });

    if (filtered.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">
                    <div class="empty-content">
                        <span class="empty-icon">📭</span>
                        <p>No background tasks match the current filter criteria.</p>
                    </div>
                </td>
            </tr>`;
        return;
    }

    tbody.innerHTML = filtered.map(t => {
        const statusBadgeClass = {
            COMPLETED: "badge-success",
            PROCESSING: "badge-primary",
            QUEUED: "badge-warning",
            FAILED: "badge-danger",
            REVOKED: "badge-neutral"
        }[t.status] || "badge-neutral";

        const shortId = t.id ? t.id.substring(0, 8) : "—";
        const progress = t.progress_percentage || (t.status === "COMPLETED" ? 100 : 0);
        const duration = t.execution_time_seconds ? `${t.execution_time_seconds}s` : "—";
        const createdAt = t.created_at ? t.created_at.substring(11, 19) : "—";

        let actionHtml = "";
        if (t.status === "COMPLETED" && t.download_url) {
            actionHtml = `<a href="${t.download_url}" target="_blank" class="btn btn-sm btn-download">⬇ Download</a>`;
        } else if (t.status === "PROCESSING" || t.status === "QUEUED") {
            actionHtml = `<button onclick="cancelTask('${t.id}')" class="btn btn-sm btn-cancel">✖ Cancel</button>`;
        } else if (t.status === "FAILED") {
            actionHtml = `<button onclick="retryTask('${t.id}')" class="btn btn-sm btn-secondary">🔄 Retry</button>`;
        } else {
            actionHtml = `<span class="text-muted" style="font-size:11px;">Archived</span>`;
        }

        return `
            <tr>
                <td><span class="task-id-tag">#${shortId}</span></td>
                <td>
                    <div class="task-name-group">
                        <span class="task-main-name">${escapeHtml(t.task_name)}</span>
                        <span class="task-sub-type">${t.task_type}</span>
                    </div>
                </td>
                <td><span class="badge ${statusBadgeClass}">${t.status}</span></td>
                <td>
                    <div class="progress-container">
                        <div class="progress-bar-bg">
                            <div class="progress-bar-fill" style="width: ${progress}%"></div>
                        </div>
                        <span class="progress-text">${progress}% (${escapeHtml(t.stage || "RUNNING")})</span>
                    </div>
                </td>
                <td><span class="font-mono">${duration}</span></td>
                <td><span class="font-mono text-muted">${createdAt}</span></td>
                <td style="text-align: right;">${actionHtml}</td>
            </tr>
        `;
    }).join("");
}

function filterTasks() {
    renderTasks();
}

function openTaskModal() {
    document.getElementById("task-modal").style.display = "flex";
}

function closeTaskModal() {
    document.getElementById("task-modal").style.display = "none";
}

function updatePayloadTemplate() {
    const type = document.getElementById("modal-task-type").value;
    const nameInput = document.getElementById("modal-task-name");
    const payloadTextarea = document.getElementById("modal-payload-json");

    if (type === "PDF_REPORT") {
        nameInput.value = "Executive Sales & Anomaly Audit";
        payloadTextarea.value = JSON.stringify(defaultPayloads.PDF_REPORT, null, 2);
    } else if (type === "CSV_PROCESSING") {
        nameInput.value = "Transaction Stream Z-Score Parsing";
        payloadTextarea.value = JSON.stringify(defaultPayloads.CSV_PROCESSING, null, 2);
    } else if (type === "IMAGE_OPTIMIZATION") {
        nameInput.value = "High-Res Asset Compression & Watermark";
        payloadTextarea.value = JSON.stringify(defaultPayloads.IMAGE_OPTIMIZATION, null, 2);
    }
}

async function handleTaskSubmit(e) {
    e.preventDefault();
    const type = document.getElementById("modal-task-type").value;
    const name = document.getElementById("modal-task-name").value;
    let payload = {};

    try {
        payload = JSON.parse(document.getElementById("modal-payload-json").value);
    } catch (err) {
        alert("Invalid JSON format in payload field!");
        return;
    }

    try {
        const res = await fetch("/api/v1/tasks/submit", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                task_type: type,
                task_name: name,
                payload: payload
            })
        });

        if (res.ok) {
            closeTaskModal();
            fetchInitialData();
        } else {
            const err = await res.json();
            alert(`Error: ${err.detail || "Failed to submit task"}`);
        }
    } catch (e) {
        alert("Submission failed: " + e.message);
    }
}

async function cancelTask(taskId) {
    if (!confirm(`Revoke task ${taskId.substring(0, 8)}?`)) return;
    try {
        await fetch(`/api/v1/tasks/${taskId}/cancel`, { method: "POST" });
        fetchInitialData();
    } catch (e) {
        console.error("Cancel failed", e);
    }
}

async function retryTask(taskId) {
    try {
        await fetch(`/api/v1/tasks/${taskId}/retry`, { method: "POST" });
        fetchInitialData();
    } catch (e) {
        console.error("Retry failed", e);
    }
}

async function triggerSampleBatch() {
    const tasks = [
        { type: "PDF_REPORT", name: "Annual Financial Audit (APAC)", payload: defaultPayloads.PDF_REPORT },
        { type: "CSV_PROCESSING", name: "Outlier Detection on 50k Txns", payload: defaultPayloads.CSV_PROCESSING },
        { type: "IMAGE_OPTIMIZATION", name: "Product Gallery Asset Optimizer", payload: defaultPayloads.IMAGE_OPTIMIZATION }
    ];

    for (const t of tasks) {
        await fetch("/api/v1/tasks/submit", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                task_type: t.type,
                task_name: t.name,
                payload: t.payload
            })
        });
    }
    fetchInitialData();
}

function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

window.onload = init;
