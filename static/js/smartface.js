// SmartFace Global UI Utilities

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === name + "=") {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

window.SmartFace = {
    getCSRFToken() {
        return getCookie("csrftoken");
    },

    toast(message, type = "info") {
        const container = document.getElementById("sfToastContainer");
        if (!container) return;
        const colorMap = {
            success: "text-bg-success",
            danger: "text-bg-danger",
            error: "text-bg-danger",
            warning: "text-bg-warning",
            info: "text-bg-primary",
        };
        const cls = colorMap[type] || "text-bg-primary";
        const el = document.createElement("div");
        el.className = `toast align-items-center ${cls} border-0 show mb-2 shadow`;
        el.setAttribute("role", "alert");
        el.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${this.escapeHtml(message)}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        container.appendChild(el);
        setTimeout(() => el.remove(), 5000);
    },

    escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str ?? "";
        return div.innerHTML;
    },

    async apiPost(url, payload) {
        const res = await fetch(url, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": this.getCSRFToken(),
            },
            credentials: "same-origin",
            body: JSON.stringify(payload),
        });
        const data = await res.json().catch(() => ({ success: false, message: "Invalid server response." }));
        return { ok: res.ok, status: res.status, data };
    },
};

document.addEventListener("DOMContentLoaded", () => {
    // Mobile sidebar toggle
    const toggleBtn = document.getElementById("sfSidebarToggle");
    const sidebar = document.getElementById("sfSidebar");
    const backdrop = document.getElementById("sfBackdrop");
    if (toggleBtn && sidebar && backdrop) {
        toggleBtn.addEventListener("click", () => {
            sidebar.classList.toggle("open");
            backdrop.classList.toggle("show");
        });
        backdrop.addEventListener("click", () => {
            sidebar.classList.remove("open");
            backdrop.classList.remove("show");
        });
    }

    // Confirmation prompts on forms/buttons with data-confirm
    document.querySelectorAll("[data-confirm]").forEach((el) => {
        el.addEventListener("click", (e) => {
            if (!window.confirm(el.getAttribute("data-confirm"))) {
                e.preventDefault();
            }
        });
    });

    // Auto-dismiss Django alert messages after 6 seconds
    document.querySelectorAll(".alert.sf-auto-dismiss").forEach((alert) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        }, 6000);
    });
});
