const state = {
    token: localStorage.getItem('gestion_stock_token') || '',
    user: JSON.parse(localStorage.getItem('gestion_stock_user') || 'null'),
    categories: [],
    pagedCategories: [],
    products: [],
    pagedProducts: [],
    history: [],
    pagination: {
        categories: { page: 1, perPage: 5, totalPages: 1 },
        products: { page: 1, perPage: 6, totalPages: 1 },
        history: { page: 1, perPage: 8, totalPages: 1 },
    },
};

const authStatus = document.querySelector('#auth-status');
const sessionCopy = document.querySelector('#session-copy');
const authStage = document.querySelector('#auth-stage');
const platformShell = document.querySelector('#platform-shell');
const loginForm = document.querySelector('#login-form');
const signupForm = document.querySelector('#signup-form');
const loginTab = document.querySelector('#login-tab');
const signupTab = document.querySelector('#signup-tab');
const logoutButton = document.querySelector('#logout-button');
const refreshButton = document.querySelector('#refresh-button');
const categoryForm = document.querySelector('#category-form');
const productForm = document.querySelector('#product-form');
const movementForm = document.querySelector('#movement-form');
const resetCategoryButton = document.querySelector('#reset-category');
const resetProductButton = document.querySelector('#reset-product');
const passwordToggles = document.querySelectorAll('[data-toggle-password]');
const isAuthPage = Boolean(loginForm && signupForm);
const isDashboardPage = Boolean(platformShell && categoryForm && productForm && movementForm);

function getDashboardPath() {
    return '/gestion-stock';
}

function getAuthPath() {
    return '/auth';
}

function redirectTo(path) {
    if (window.location.pathname !== path) {
        window.location.assign(path);
    }
}

function setPasswordVisibility(formId, visible) {
    const form = document.getElementById(formId);
    if (!form) {
        return;
    }

    const passwordInput = form.querySelector('input[name="mot_de_passe"]');
    if (!passwordInput) {
        return;
    }

    passwordInput.type = visible ? 'text' : 'password';
}

function setStatus(message, type = '') {
    if (!authStatus) {
        return;
    }
    authStatus.textContent = message;
    authStatus.className = `status-text ${type}`.trim();
}

function setAuthView(mode) {
    if (!loginForm || !signupForm || !loginTab || !signupTab) {
        return;
    }
    const showLogin = mode === 'login';
    loginForm.classList.toggle('is-active', showLogin);
    signupForm.classList.toggle('is-active', !showLogin);
    loginTab.classList.toggle('is-active', showLogin);
    signupTab.classList.toggle('is-active', !showLogin);
}

function updatePlatformVisibility() {
    if (authStage && platformShell) {
        const authenticated = Boolean(state.token);
        authStage.hidden = authenticated;
        platformShell.hidden = !authenticated;
        return;
    }

    if (isAuthPage && state.token) {
        redirectTo(getDashboardPath());
    }

    if (isDashboardPage && !state.token) {
        redirectTo(getAuthPath());
    }
}

async function apiFetch(path, options = {}) {
    const headers = {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
    };

    if (state.token) {
        headers.Authorization = `Bearer ${state.token}`;
    }

    const response = await fetch(path, { ...options, headers });
    const contentType = response.headers.get('content-type') || '';
    const payload = contentType.includes('application/json') ? await response.json() : await response.text();

    if (!response.ok) {
        const message = payload && payload.message ? payload.message : 'Une erreur est survenue';
        throw new Error(message);
    }

    return payload;
}

async function paginatedFetch(path, key) {
    const { page, perPage } = state.pagination[key];
    const response = await apiFetch(`${path}?paginate=true&page=${page}&per_page=${perPage}`);
    state.pagination[key].totalPages = Math.max(response.pagination.total_pages || 1, 1);
    return response.items;
}

function updateStats(dashboard) {
    if (!isDashboardPage) {
        return;
    }
    document.querySelector('#stat-produits').textContent = dashboard.total_produits || 0;
    document.querySelector('#stat-alertes').textContent = dashboard.alertes || 0;
    const valeur = Number(dashboard.valeur_stock || 0).toLocaleString('fr-FR');
    document.querySelector('#stat-valeur').textContent = `${valeur} FCFA`;
}

function fillCategorySelects() {
    if (!isDashboardPage) {
        return;
    }
    const categorySelect = document.querySelector('#product-category');
    const previousCategory = categorySelect.value;
    categorySelect.innerHTML = '';
    state.categories.forEach((category) => {
        const option = document.createElement('option');
        option.value = category.id;
        option.textContent = category.nom;
        categorySelect.append(option);
    });
    if (previousCategory) {
        categorySelect.value = previousCategory;
    }

    const movementSelect = document.querySelector('#movement-product');
    const previousProduct = movementSelect.value;
    movementSelect.innerHTML = '';
    state.products.forEach((product) => {
        const option = document.createElement('option');
        option.value = product.id;
        option.textContent = `${product.nom} (${product.quantite})`;
        movementSelect.append(option);
    });
    if (previousProduct) {
        movementSelect.value = previousProduct;
    }
}

function renderCategories() {
    if (!isDashboardPage) {
        return;
    }
    const body = document.querySelector('#categories-body');
    body.innerHTML = '';
    state.pagedCategories.forEach((category) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${category.nom}</td>
            <td>${category.description || ''}</td>
            <td>
                <div class="inline-actions">
                    <button type="button" class="ghost-button small-button" data-action="edit-category" data-id="${category.id}">Modifier</button>
                    <button type="button" class="danger-button small-button" data-action="delete-category" data-id="${category.id}">Supprimer</button>
                </div>
            </td>
        `;
        body.append(row);
    });
}

function renderProducts() {
    if (!isDashboardPage) {
        return;
    }
    const body = document.querySelector('#products-body');
    body.innerHTML = '';
    state.pagedProducts.forEach((product) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${product.nom}</td>
            <td>${product.categorie || ''}</td>
            <td>${Number(product.prix_unitaire).toLocaleString('fr-FR')}</td>
            <td>${product.quantite}</td>
            <td>
                <div class="inline-actions">
                    <button type="button" class="ghost-button small-button" data-action="edit-product" data-id="${product.id}">Modifier</button>
                    <button type="button" class="danger-button small-button" data-action="delete-product" data-id="${product.id}">Supprimer</button>
                </div>
            </td>
        `;
        body.append(row);
    });
}

function renderHistory() {
    if (!isDashboardPage) {
        return;
    }
    const body = document.querySelector('#history-body');
    body.innerHTML = '';
    state.history.forEach((item) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${new Date(item.date_mouvement).toLocaleString('fr-FR')}</td>
            <td>${item.produit}</td>
            <td>${item.utilisateur}</td>
            <td>${item.type_mouvement}</td>
            <td>${item.quantite}</td>
            <td>${item.motif || ''}</td>
        `;
        body.append(row);
    });
}

function updatePaginationLabels() {
    if (!isDashboardPage) {
        return;
    }
    document.querySelector('#categories-page').textContent = `Page ${state.pagination.categories.page} / ${state.pagination.categories.totalPages}`;
    document.querySelector('#products-page').textContent = `Page ${state.pagination.products.page} / ${state.pagination.products.totalPages}`;
    document.querySelector('#history-page').textContent = `Page ${state.pagination.history.page} / ${state.pagination.history.totalPages}`;

    document.querySelector('#categories-prev').disabled = state.pagination.categories.page <= 1;
    document.querySelector('#categories-next').disabled = state.pagination.categories.page >= state.pagination.categories.totalPages;
    document.querySelector('#products-prev').disabled = state.pagination.products.page <= 1;
    document.querySelector('#products-next').disabled = state.pagination.products.page >= state.pagination.products.totalPages;
    document.querySelector('#history-prev').disabled = state.pagination.history.page <= 1;
    document.querySelector('#history-next').disabled = state.pagination.history.page >= state.pagination.history.totalPages;
}

function resetCategoryForm() {
    if (!categoryForm) {
        return;
    }
    categoryForm.reset();
    categoryForm.elements.id.value = '';
}

function resetProductForm() {
    if (!productForm) {
        return;
    }
    productForm.reset();
    productForm.elements.id.value = '';
}

function updateSessionCopy() {
    if (!sessionCopy) {
        return;
    }

    if (state.user && (state.user.nom || state.user.prenom)) {
        sessionCopy.textContent = `Connecte en tant que ${state.user.nom || ''} ${state.user.prenom || ''}`.trim();
        return;
    }

    if (state.user && state.user.email) {
        sessionCopy.textContent = `Connecte avec ${state.user.email}`;
        return;
    }

    sessionCopy.textContent = 'Plateforme active.';
}

async function loadDashboard() {
    const [dashboard, categories, pagedCategories, pagedProducts, pagedHistory, allProducts] = await Promise.all([
        apiFetch('/api/stocks/dashboard'),
        apiFetch('/api/categories/'),
        paginatedFetch('/api/categories/', 'categories'),
        paginatedFetch('/api/produits/', 'products'),
        paginatedFetch('/api/stocks/historique', 'history'),
        apiFetch('/api/produits/'),
    ]);

    state.categories = categories;
    state.pagedCategories = pagedCategories;
    state.products = allProducts;
    state.pagedProducts = pagedProducts;
    state.history = pagedHistory;
    updateStats(dashboard);
    renderCategories();
    renderProducts();
    renderHistory();
    fillCategorySelects();
    updatePaginationLabels();
}

if (loginForm) {
    loginForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const formData = new FormData(loginForm);
        const payload = Object.fromEntries(formData.entries());

        try {
            const response = await apiFetch('/api/auth/login', {
                method: 'POST',
                body: JSON.stringify(payload),
            });
            state.token = response.token;
            state.user = response.user;
            localStorage.setItem('gestion_stock_token', response.token);
            localStorage.setItem('gestion_stock_user', JSON.stringify(response.user));
            setStatus(`Connecte en tant que ${response.user.nom} ${response.user.prenom}`, 'success');
            redirectTo(getDashboardPath());
        } catch (error) {
            setStatus(error.message, 'error');
        }
    });
}

if (signupForm) {
    signupForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const formData = new FormData(signupForm);
        const payload = Object.fromEntries(formData.entries());

        try {
            await apiFetch('/api/auth/register', {
                method: 'POST',
                body: JSON.stringify(payload),
            });
            signupForm.reset();
            loginForm.elements.email.value = payload.email;
            setAuthView('login');
            setStatus('Compte cree. Connectez-vous pour entrer dans la plateforme.', 'success');
        } catch (error) {
            setStatus(error.message, 'error');
        }
    });
}

if (logoutButton) {
    logoutButton.addEventListener('click', () => {
        state.token = '';
        state.user = null;
        localStorage.removeItem('gestion_stock_token');
        localStorage.removeItem('gestion_stock_user');
        setStatus('Session fermee');
        redirectTo(getAuthPath());
    });
}

if (loginTab) {
    loginTab.addEventListener('click', () => setAuthView('login'));
}

if (signupTab) {
    signupTab.addEventListener('click', () => setAuthView('signup'));
}

if (refreshButton) {
    refreshButton.addEventListener('click', async () => {
        if (!state.token) {
            setStatus('Connectez-vous avant d actualiser', 'error');
            return;
        }
        try {
            await loadDashboard();
            setStatus('Donnees actualisees', 'success');
        } catch (error) {
            setStatus(error.message, 'error');
        }
    });
}

if (categoryForm) {
    categoryForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const formData = new FormData(categoryForm);
        const payload = Object.fromEntries(formData.entries());
        const categoryId = payload.id;
        delete payload.id;

        try {
            await apiFetch(categoryId ? `/api/categories/${categoryId}` : '/api/categories/', {
                method: categoryId ? 'PUT' : 'POST',
                body: JSON.stringify(payload),
            });
            resetCategoryForm();
            await loadDashboard();
            setStatus('Categorie enregistree', 'success');
        } catch (error) {
            setStatus(error.message, 'error');
        }
    });
}

if (productForm) {
    productForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const formData = new FormData(productForm);
        const payload = Object.fromEntries(formData.entries());
        const productId = payload.id;
        delete payload.id;

        try {
            await apiFetch(productId ? `/api/produits/${productId}` : '/api/produits/', {
                method: productId ? 'PUT' : 'POST',
                body: JSON.stringify(payload),
            });
            resetProductForm();
            await loadDashboard();
            setStatus('Produit enregistre', 'success');
        } catch (error) {
            setStatus(error.message, 'error');
        }
    });
}

if (movementForm) {
    movementForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const formData = new FormData(movementForm);
        const payload = Object.fromEntries(formData.entries());

        try {
            await apiFetch('/api/stocks/mouvement', {
                method: 'POST',
                body: JSON.stringify(payload),
            });
            movementForm.reset();
            await loadDashboard();
            setStatus('Mouvement enregistre', 'success');
        } catch (error) {
            setStatus(error.message, 'error');
        }
    });
}

document.addEventListener('click', async (event) => {
    const target = event.target;
    if (!(target instanceof HTMLElement)) {
        return;
    }

    const { action, id } = target.dataset;
    if (!action || !id) {
        return;
    }

    try {
        if (action === 'edit-category') {
            const category = state.categories.find((item) => String(item.id) === id);
            if (!category) {
                return;
            }
            categoryForm.elements.id.value = category.id;
            categoryForm.elements.nom.value = category.nom;
            categoryForm.elements.description.value = category.description || '';
        }

        if (action === 'delete-category') {
            await apiFetch(`/api/categories/${id}`, { method: 'DELETE' });
            await loadDashboard();
            setStatus('Categorie supprimee', 'success');
        }

        if (action === 'edit-product') {
            const product = state.products.find((item) => String(item.id) === id);
            if (!product) {
                return;
            }
            productForm.elements.id.value = product.id;
            productForm.elements.nom.value = product.nom;
            productForm.elements.description.value = product.description || '';
            productForm.elements.prix_unitaire.value = product.prix_unitaire;
            productForm.elements.seuil_alerte.value = product.seuil_alerte;
            productForm.elements.categorie_id.value = product.categorie_id;
        }

        if (action === 'delete-product') {
            await apiFetch(`/api/produits/${id}`, { method: 'DELETE' });
            await loadDashboard();
            setStatus('Produit supprime', 'success');
        }
    } catch (error) {
        setStatus(error.message, 'error');
    }
});

function changePage(key, direction) {
    const nextPage = state.pagination[key].page + direction;
    if (nextPage < 1 || nextPage > state.pagination[key].totalPages) {
        return;
    }
    state.pagination[key].page = nextPage;
    loadDashboard().catch((error) => setStatus(error.message, 'error'));
}

if (document.querySelector('#categories-prev')) {
    document.querySelector('#categories-prev').addEventListener('click', () => changePage('categories', -1));
    document.querySelector('#categories-next').addEventListener('click', () => changePage('categories', 1));
    document.querySelector('#products-prev').addEventListener('click', () => changePage('products', -1));
    document.querySelector('#products-next').addEventListener('click', () => changePage('products', 1));
    document.querySelector('#history-prev').addEventListener('click', () => changePage('history', -1));
    document.querySelector('#history-next').addEventListener('click', () => changePage('history', 1));
}

if (resetCategoryButton) {
    resetCategoryButton.addEventListener('click', resetCategoryForm);
}

if (resetProductButton) {
    resetProductButton.addEventListener('click', resetProductForm);
}

if (passwordToggles.length > 0) {
    passwordToggles.forEach((toggle) => {
        toggle.addEventListener('change', (event) => {
            const target = event.currentTarget;
            if (!(target instanceof HTMLInputElement)) {
                return;
            }

            setPasswordVisibility(target.dataset.togglePassword, target.checked);
        });
    });
}

if (state.token) {
    updatePlatformVisibility();
    if (isDashboardPage) {
        updateSessionCopy();
        loadDashboard()
            .then(() => setStatus('Session restauree', 'success'))
            .catch((error) => {
                localStorage.removeItem('gestion_stock_token');
                localStorage.removeItem('gestion_stock_user');
                state.token = '';
                state.user = null;
                updatePlatformVisibility();
                setStatus(error.message, 'error');
            });
    }
} else {
    updatePlatformVisibility();
    if (isAuthPage) {
        setAuthView('login');
    }
}