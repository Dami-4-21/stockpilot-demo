const roleRank = {
    Employee: 1,
    Manager: 2,
    Admin: 3,
};

const state = {
    user: null,
    dashboard: null,
    inventory: [],
    products: [],
    categories: [],
    movements: [],
    users: [],
    settings: null,
    activeView: "dashboard",
    modalConfirm: null,
    modalBusy: false,
};

function $(selector) {
    return document.querySelector(selector);
}

function createElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) {
        element.className = className;
    }
    if (typeof text === "string") {
        element.textContent = text;
    }
    return element;
}

function clearChildren(node) {
    while (node.firstChild) {
        node.removeChild(node.firstChild);
    }
}

async function apiFetch(path, options = {}) {
    const response = await fetch(path, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
        credentials: "same-origin",
    });

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
        ? await response.json()
        : { message: "Unexpected response from the server." };

    if (response.status === 401) {
        window.location.assign("/login");
        return null;
    }

    if (!response.ok) {
        throw new Error(payload.message || "Something went wrong.");
    }

    return payload;
}

function showToast(message, type = "success") {
    const root = $("#toast-root");
    if (!root) {
        return;
    }
    const toast = createElement("div", `toast toast-${type}`, message);
    root.append(toast);
    window.setTimeout(() => {
        toast.classList.add("is-hidden");
        window.setTimeout(() => toast.remove(), 240);
    }, 2800);
}

function formatDate(value) {
    if (!value) {
        return "Never";
    }
    return new Date(value).toLocaleString();
}

function openConfirmModal({ title, message, onConfirm }) {
    const root = $("#modal-root");
    if (!root) {
        return;
    }
    state.modalBusy = false;
    $("#modal-title").textContent = title;
    $("#modal-message").textContent = message;
    state.modalConfirm = onConfirm;
    root.removeAttribute("hidden");
    root.classList.add("is-visible");
}

function closeConfirmModal() {
    const root = $("#modal-root");
    if (!root) {
        return;
    }
    root.classList.remove("is-visible");
    root.setAttribute("hidden", "hidden");
    state.modalConfirm = null;
    state.modalBusy = false;
    const confirmButton = $("#modal-confirm");
    if (confirmButton) {
        setButtonLoading(confirmButton, false);
    }
}

function setButtonLoading(button, loading, loadingLabel) {
    if (!button) {
        return;
    }
    if (!button.dataset.originalLabel) {
        button.dataset.originalLabel = button.textContent;
    }
    button.disabled = loading;
    button.textContent = loading ? loadingLabel : button.dataset.originalLabel;
}

function canAccess(minRole) {
    return roleRank[state.user.role] >= roleRank[minRole];
}

function applyRoleVisibility() {
    document.querySelectorAll("[data-role-min]").forEach((element) => {
        const minimumRole = element.dataset.roleMin;
        const allowed = canAccess(minimumRole);
        element.hidden = !allowed;
        if (!allowed && element.matches("option")) {
            element.disabled = true;
        }
    });
}

function setActiveView(view) {
    state.activeView = view;
    document.querySelectorAll("[data-view]").forEach((section) => {
        section.classList.toggle("is-active", section.dataset.view === view);
    });
    document.querySelectorAll("[data-view-link]").forEach((button) => {
        button.classList.toggle("is-active", button.dataset.viewLink === view);
    });

    const titles = {
        dashboard: ["Operations", "Dashboard"],
        inventory: ["Inventory", "Current stock"],
        products: ["Catalog", "Products"],
        movements: ["Traceability", "Movements"],
        users: ["Administration", "Users"],
        settings: ["System", "Settings"],
    };
    const [kicker, title] = titles[view];
    $("#view-kicker").textContent = kicker;
    $("#view-title").textContent = title;
}

function renderRecentMovements(items) {
    const body = $("#recent-movements-body");
    const empty = $("#recent-movements-empty");
    clearChildren(body);

    if (items.length === 0) {
        empty.hidden = false;
        return;
    }
    empty.hidden = true;

    items.forEach((item) => {
        const row = createElement("tr");
        [
            formatDate(item.created_at),
            `${item.sku} · ${item.product_name}`,
            item.movement_type,
            String(item.quantity),
            String(item.resulting_stock),
            item.created_by_name,
        ].forEach((value) => row.append(createElement("td", "", value)));
        body.append(row);
    });
}

function renderDashboard() {
    if (!state.dashboard) {
        return;
    }
    $("#stat-products").textContent = state.dashboard.total_products;
    $("#stat-low-stock").textContent = state.dashboard.low_stock_count;
    $("#stat-inbound").textContent = state.dashboard.today_inbound;
    $("#stat-outbound").textContent = state.dashboard.today_outbound;
    renderRecentMovements(state.dashboard.recent_movements || []);
}

function renderInventory() {
    const body = $("#inventory-body");
    const empty = $("#inventory-empty");
    clearChildren(body);

    if (state.inventory.length === 0) {
        empty.hidden = false;
        return;
    }
    empty.hidden = true;

    state.inventory.forEach((item) => {
        const row = createElement("tr");
        row.append(createElement("td", "", item.sku));
        row.append(createElement("td", "", item.name));
        row.append(createElement("td", "", item.category_name || "Uncategorized"));
        row.append(createElement("td", "", String(item.current_stock)));

        const statusCell = createElement("td");
        const badge = createElement(
            "span",
            item.is_low_stock ? "badge badge-danger" : "badge badge-success",
            item.is_low_stock ? "Low stock" : "Healthy"
        );
        statusCell.append(badge);
        row.append(statusCell);
        row.append(createElement("td", "", formatDate(item.last_movement_at)));
        body.append(row);
    });
}

function renderProducts() {
    const body = $("#products-body");
    const empty = $("#products-empty");
    clearChildren(body);

    if (state.products.length === 0) {
        empty.hidden = false;
        return;
    }
    empty.hidden = true;

    state.products.forEach((item) => {
        const row = createElement("tr");
        row.append(createElement("td", "", item.sku));
        row.append(createElement("td", "", item.name));
        row.append(createElement("td", "", item.category_name || "Uncategorized"));
        row.append(createElement("td", "", String(item.current_stock)));
        row.append(createElement("td", "", item.is_active ? "Active" : "Inactive"));

        const actionCell = createElement("td");
        const actions = createElement("div", "inline-actions");
        const editButton = createElement("button", "ghost-button small-button", "Edit");
        editButton.type = "button";
        editButton.addEventListener("click", () => populateProductForm(item));
        actions.append(editButton);

        if (canAccess("Manager")) {
            const archiveButton = createElement("button", "danger-button small-button", "Archive");
            archiveButton.type = "button";
            archiveButton.addEventListener("click", () => {
                openConfirmModal({
                    title: "Archive product",
                    message: `Archive ${item.name}? It will disappear from active inventory.`,
                    onConfirm: async () => {
                        await apiFetch(`/api/products/${item.id}`, { method: "DELETE" });
                        showToast("Product archived.");
                        await loadProducts();
                        await loadInventory();
                        await loadDashboard();
                    },
                });
            });
            actions.append(archiveButton);
        }

        actionCell.append(actions);
        row.append(actionCell);
        body.append(row);
    });
}

function renderMovements() {
    const body = $("#movements-body");
    const empty = $("#movements-empty");
    clearChildren(body);

    if (state.movements.length === 0) {
        empty.hidden = false;
        return;
    }
    empty.hidden = true;

    state.movements.forEach((item) => {
        const row = createElement("tr");
        [
            formatDate(item.created_at),
            `${item.sku} · ${item.product_name}`,
            item.movement_type,
            String(item.quantity),
            String(item.previous_stock),
            String(item.resulting_stock),
            item.created_by_name,
            item.reason || "—",
        ].forEach((value) => row.append(createElement("td", "", value)));
        body.append(row);
    });
}

function renderUsers() {
    const body = $("#users-body");
    const empty = $("#users-empty");
    clearChildren(body);

    if (state.users.length === 0) {
        empty.hidden = false;
        return;
    }
    empty.hidden = true;

    state.users.forEach((item) => {
        const row = createElement("tr");
        row.append(createElement("td", "", item.full_name));
        row.append(createElement("td", "", item.email));
        row.append(createElement("td", "", item.role));
        row.append(createElement("td", "", item.is_active ? "Active" : "Inactive"));
        row.append(createElement("td", "", formatDate(item.last_login_at)));

        const actionCell = createElement("td");
        const actions = createElement("div", "inline-actions");
        const editButton = createElement("button", "ghost-button small-button", "Edit");
        editButton.type = "button";
        editButton.addEventListener("click", () => populateUserForm(item));
        actions.append(editButton);

        const resetButton = createElement("button", "ghost-button small-button", "Reset password");
        resetButton.type = "button";
        resetButton.addEventListener("click", async () => {
            const newPassword = window.prompt(`Enter a new password for ${item.full_name}`);
            if (!newPassword) {
                return;
            }
            await apiFetch(`/api/users/${item.id}/reset-password`, {
                method: "POST",
                body: JSON.stringify({ password: newPassword }),
            });
            showToast("Password reset.");
        });
        actions.append(resetButton);

        actionCell.append(actions);
        row.append(actionCell);
        body.append(row);
    });
}

function fillCategoryOptions() {
    const categorySelect = $("#product-category");
    if (!categorySelect) {
        return;
    }
    clearChildren(categorySelect);
    state.categories.forEach((category) => {
        const option = createElement("option", "", category.name);
        option.value = category.id;
        categorySelect.append(option);
    });
}

function fillMovementProducts() {
    const select = $("#movement-product");
    if (!select) {
        return;
    }
    const previousValue = select.value;
    clearChildren(select);
    state.products
        .filter((product) => product.is_active)
        .forEach((product) => {
            const option = createElement(
                "option",
                "",
                `${product.sku} · ${product.name} (${product.current_stock})`
            );
            option.value = product.id;
            select.append(option);
        });
    if (previousValue) {
        select.value = previousValue;
    }
    updateMovementPreview();
}

function populateProductForm(product) {
    const form = $("#product-form");
    form.elements.id.value = product.id;
    form.elements.sku.value = product.sku;
    form.elements.name.value = product.name;
    form.elements.category_id.value = product.category_id;
    form.elements.price.value = product.price;
    form.elements.low_stock_threshold.value = product.low_stock_threshold;
    form.elements.description.value = product.description || "";
    setActiveView("products");
}

function resetProductForm() {
    const form = $("#product-form");
    form.reset();
    form.elements.id.value = "";
}

function populateUserForm(user) {
    const form = $("#user-form");
    form.elements.id.value = user.id;
    form.elements.full_name.value = user.full_name;
    form.elements.email.value = user.email;
    form.elements.email.disabled = true;
    form.elements.role.value = user.role;
    form.elements.password.value = "";
    form.elements.is_active.value = user.is_active ? "true" : "false";
    setActiveView("users");
}

function resetUserForm() {
    const form = $("#user-form");
    form.reset();
    form.elements.id.value = "";
    form.elements.email.disabled = false;
}

function updateSessionCopy() {
    $("#session-copy").textContent = `${state.user.full_name} · ${state.user.role}`;
}

function selectedMovementProduct() {
    return state.products.find((product) => String(product.id) === $("#movement-product").value);
}

function updateMovementPreview() {
    const product = selectedMovementProduct();
    const quantity = Number($("#movement-quantity").value || 0);
    const movementType = $("#movement-type").value;
    const currentStock = product ? Number(product.current_stock) : 0;
    let preview = currentStock;

    if (movementType === "IN") {
        preview = currentStock + quantity;
    } else if (movementType === "OUT") {
        preview = currentStock - quantity;
    } else if (movementType === "ADJUSTMENT" && quantity > 0) {
        preview = quantity;
    }

    $("#movement-current-stock").textContent = currentStock;
    $("#movement-preview-stock").textContent = preview;
}

async function loadSession() {
    const response = await apiFetch("/api/auth/me");
    state.user = response.user;
    updateSessionCopy();
    applyRoleVisibility();
}

async function loadDashboard() {
    state.dashboard = await apiFetch("/api/dashboard");
    renderDashboard();
}

async function loadCategories() {
    const response = await apiFetch("/api/categories/");
    state.categories = response.items;
    fillCategoryOptions();
}

async function loadProducts() {
    const query = ($("#products-search")?.value || "").trim();
    const response = await apiFetch(`/api/products/?query=${encodeURIComponent(query)}`);
    state.products = response.items;
    renderProducts();
    fillMovementProducts();
}

async function loadInventory() {
    const query = ($("#inventory-search")?.value || "").trim();
    const lowStockOnly = $("#inventory-low-stock")?.checked ? "true" : "false";
    const response = await apiFetch(
        `/api/inventory?query=${encodeURIComponent(query)}&low_stock_only=${lowStockOnly}`
    );
    state.inventory = response.items;
    renderInventory();
}

async function loadMovements() {
    const query = ($("#movements-search")?.value || "").trim();
    const movementType = ($("#movements-type-filter")?.value || "").trim();
    const response = await apiFetch(
        `/api/movements?query=${encodeURIComponent(query)}&movement_type=${encodeURIComponent(movementType)}`
    );
    state.movements = response.items;
    renderMovements();
}

async function loadUsers() {
    if (!canAccess("Admin")) {
        return;
    }
    const response = await apiFetch("/api/users/");
    state.users = response.items;
    renderUsers();
}

async function loadSettings() {
    if (!canAccess("Admin")) {
        return;
    }
    const response = await apiFetch("/api/settings/");
    state.settings = response.settings;
    $("#company-name").textContent = state.settings.company_name || "Gestion des Stock";
    const form = $("#settings-form");
    form.elements.company_name.value = state.settings.company_name || "";
    form.elements.session_timeout_minutes.value = `${state.settings.session_timeout_minutes} minutes`;
}

async function refreshActiveView() {
    const loaders = {
        dashboard: loadDashboard,
        inventory: loadInventory,
        products: loadProducts,
        movements: loadMovements,
        users: loadUsers,
        settings: loadSettings,
    };
    await loaders[state.activeView]();
}

async function bootstrapApp() {
    closeConfirmModal();
    await loadSession();
    await loadCategories();
    await Promise.all([
        loadDashboard(),
        loadInventory(),
        loadProducts(),
        loadMovements(),
        loadUsers(),
        loadSettings(),
    ]);
}

function bindLoginPage() {
    const form = $("#login-form");
    if (!form) {
        return;
    }

    const status = $("#login-status");
    const submitButton = $("#login-submit");

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = Object.fromEntries(new FormData(form).entries());
        setButtonLoading(submitButton, true, "Signing in...");
        status.textContent = "Checking your credentials...";

        try {
            await apiFetch("/api/auth/login", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            window.location.assign("/app");
        } catch (error) {
            status.textContent = error.message;
            showToast(error.message, "error");
        } finally {
            setButtonLoading(submitButton, false);
        }
    });
}

function bindAppPage() {
    if (!$(".app-shell")) {
        return;
    }

    closeConfirmModal();

    $("#refresh-button").addEventListener("click", async () => {
        const button = $("#refresh-button");
        setButtonLoading(button, true, "Refreshing...");
        try {
            await Promise.all([
                loadDashboard(),
                loadInventory(),
                loadProducts(),
                loadMovements(),
                loadUsers(),
                loadSettings(),
            ]);
            showToast("Data refreshed.");
        } finally {
            setButtonLoading(button, false);
        }
    });

    $("#logout-button").addEventListener("click", async () => {
        await apiFetch("/api/auth/logout", { method: "POST" });
        window.location.assign("/login");
    });

    document.querySelectorAll("[data-view-link]").forEach((button) => {
        button.addEventListener("click", async () => {
            if (button.hidden) {
                return;
            }
            setActiveView(button.dataset.viewLink);
            await refreshActiveView();
        });
    });

    $("#inventory-search").addEventListener("input", () => {
        loadInventory().catch((error) => showToast(error.message, "error"));
    });
    $("#inventory-low-stock").addEventListener("change", () => {
        loadInventory().catch((error) => showToast(error.message, "error"));
    });
    $("#products-search").addEventListener("input", () => {
        loadProducts().catch((error) => showToast(error.message, "error"));
    });
    $("#movements-search").addEventListener("input", () => {
        loadMovements().catch((error) => showToast(error.message, "error"));
    });
    $("#movements-type-filter").addEventListener("change", () => {
        loadMovements().catch((error) => showToast(error.message, "error"));
    });
    $("#movement-product").addEventListener("change", updateMovementPreview);
    $("#movement-type").addEventListener("change", updateMovementPreview);
    $("#movement-quantity").addEventListener("input", updateMovementPreview);

    $("#reset-product").addEventListener("click", resetProductForm);
    $("#reset-user").addEventListener("click", resetUserForm);

    $("#product-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const formData = new FormData(form);
        const id = formData.get("id");
        const payload = Object.fromEntries(formData.entries());
        delete payload.id;
        const submitButton = form.querySelector("button[type='submit']");
        setButtonLoading(submitButton, true, "Saving...");

        try {
            await apiFetch(id ? `/api/products/${id}` : "/api/products/", {
                method: id ? "PUT" : "POST",
                body: JSON.stringify(payload),
            });
            showToast(id ? "Product updated." : "Product created.");
            resetProductForm();
            await Promise.all([loadProducts(), loadInventory(), loadDashboard()]);
        } catch (error) {
            showToast(error.message, "error");
        } finally {
            setButtonLoading(submitButton, false);
        }
    });

    $("#movement-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const payload = Object.fromEntries(new FormData(form).entries());
        payload.idempotency_key = window.crypto.randomUUID();
        const submitButton = $("#movement-submit");
        setButtonLoading(submitButton, true, "Recording...");

        try {
            const response = await apiFetch("/api/movements", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            showToast(response.message);
            form.reset();
            updateMovementPreview();
            await Promise.all([loadDashboard(), loadInventory(), loadProducts(), loadMovements()]);
        } catch (error) {
            showToast(error.message, "error");
        } finally {
            setButtonLoading(submitButton, false);
        }
    });

    $("#user-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const formData = new FormData(form);
        const id = formData.get("id");
        const payload = Object.fromEntries(formData.entries());
        delete payload.id;
        if (id) {
            delete payload.password;
            delete payload.email;
        }

        const submitButton = form.querySelector("button[type='submit']");
        setButtonLoading(submitButton, true, "Saving...");

        try {
            await apiFetch(id ? `/api/users/${id}` : "/api/users/", {
                method: id ? "PUT" : "POST",
                body: JSON.stringify(payload),
            });
            showToast(id ? "User updated." : "User created.");
            resetUserForm();
            await loadUsers();
        } catch (error) {
            showToast(error.message, "error");
        } finally {
            setButtonLoading(submitButton, false);
        }
    });

    $("#settings-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const payload = {
            company_name: form.elements.company_name.value,
        };
        const submitButton = form.querySelector("button[type='submit']");
        setButtonLoading(submitButton, true, "Saving...");

        try {
            await apiFetch("/api/settings/", {
                method: "PUT",
                body: JSON.stringify(payload),
            });
            showToast("Settings updated.");
            await loadSettings();
        } catch (error) {
            showToast(error.message, "error");
        } finally {
            setButtonLoading(submitButton, false);
        }
    });

    document.querySelectorAll("[data-close-modal]").forEach((element) => {
        element.addEventListener("click", closeConfirmModal);
    });
    $("#modal-confirm").addEventListener("click", async (event) => {
        event.preventDefault();
        event.stopPropagation();
        if (state.modalBusy) {
            return;
        }
        state.modalBusy = true;
        const confirmButton = event.currentTarget;
        setButtonLoading(confirmButton, true, "Working...");
        const onConfirm = state.modalConfirm;
        closeConfirmModal();
        if (typeof onConfirm === "function") {
            try {
                await onConfirm();
            } catch (error) {
                showToast(error.message, "error");
            } finally {
                setButtonLoading(confirmButton, false);
                state.modalBusy = false;
            }
        }
    });

    bootstrapApp().catch((error) => {
        showToast(error.message, "error");
    });
}

window.addEventListener("pageshow", () => {
    closeConfirmModal();
});

bindLoginPage();
bindAppPage();
