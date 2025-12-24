// ========================================
// Django Learning Platform - Main JavaScript
// ========================================

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initThemeToggle();
    initTooltips();
    initAlertDismiss();
    initSmoothScroll();
    initFormValidation();
    initCookieConsent();
});

// ===== Theme Toggle =====
function initThemeToggle() {
    const themeToggle = document.getElementById('themeToggle');
    const themeIcon = document.getElementById('themeIcon');
    const html = document.documentElement;

    if (!themeToggle) return;

    // Get saved theme or default to dark
    let currentTheme = localStorage.getItem('theme') || getCookie('theme') || 'light';

    // Apply theme
    applyTheme(currentTheme);

    themeToggle.addEventListener('click', function() {
        currentTheme = currentTheme === 'dark' ? 'light' : 'dark';
        applyTheme(currentTheme);
        saveTheme(currentTheme);
    });

    function applyTheme(theme) {
        html.setAttribute('data-theme', theme);
        document.body.classList.remove('dark-theme', 'light-theme');
        document.body.classList.add(theme + '-theme');

        if (themeIcon) {
            themeIcon.className = theme === 'dark' ? 'bi bi-moon-fill' : 'bi bi-sun-fill';
        }
    }

    function saveTheme(theme) {
        localStorage.setItem('theme', theme);
        setCookie('theme', theme, 365);

        // Send to server if user is authenticated
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
        if (csrfToken) {
            fetch('/accounts/change-theme/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': csrfToken.value
                },
                body: 'theme=' + theme
            }).catch(err => console.log('Theme sync failed:', err));
        }
    }
}

// ===== Cookie Functions =====
function setCookie(name, value, days) {
    let expires = '';
    if (days) {
        const date = new Date();
        date.setTime(date.getTime() + (days * 24 * 60 * 60 * 1000));
        expires = '; expires=' + date.toUTCString();
    }
    document.cookie = name + '=' + (value || '') + expires + '; path=/; SameSite=Lax';
}

function getCookie(name) {
    const nameEQ = name + '=';
    const ca = document.cookie.split(';');
    for (let i = 0; i < ca.length; i++) {
        let c = ca[i];
        while (c.charAt(0) === ' ') c = c.substring(1, c.length);
        if (c.indexOf(nameEQ) === 0) return c.substring(nameEQ.length, c.length);
    }
    return null;
}

// ===== Bootstrap Tooltips =====
function initTooltips() {
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggerList.forEach(function(tooltipTriggerEl) {
        new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// ===== Auto-dismiss Alerts =====
function initAlertDismiss() {
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
}

// ===== Smooth Scroll =====
function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href === '#') return;

            e.preventDefault();
            const target = document.querySelector(href);
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// ===== Form Validation =====
function initFormValidation() {
    const forms = document.querySelectorAll('form[novalidate]');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

// ===== Cookie Consent =====
function initCookieConsent() {
    if (getCookie('cookieConsent')) return;

    const consentBanner = document.createElement('div');
    consentBanner.className = 'cookie-consent position-fixed bottom-0 start-0 end-0 p-3 bg-dark border-top';
    consentBanner.style.zIndex = '9999';
    consentBanner.innerHTML = `
        <div class="container d-flex justify-content-between align-items-center flex-wrap gap-3">
            <div class="text-light">
                <i class="bi bi-cookie"></i>
                Мы используем cookies для улучшения работы сайта и персональных рекомендаций.
            </div>
            <div class="d-flex gap-2">
                <button class="btn btn-outline-light btn-sm" onclick="declineCookies()">Отклонить</button>
                <button class="btn btn-primary btn-sm" onclick="acceptCookies()">Принять</button>
            </div>
        </div>
    `;

    document.body.appendChild(consentBanner);
}

function acceptCookies() {
    setCookie('cookieConsent', 'accepted', 365);
    removeCookieBanner();
}

function declineCookies() {
    setCookie('cookieConsent', 'declined', 365);
    removeCookieBanner();
}

function removeCookieBanner() {
    const banner = document.querySelector('.cookie-consent');
    if (banner) {
        banner.remove();
    }
}

// ===== AJAX Form Submit Helper =====
function submitFormAjax(form, callback) {
    const formData = new FormData(form);
    const csrfToken = form.querySelector('[name=csrfmiddlewaretoken]').value;

    fetch(form.action, {
        method: 'POST',
        body: formData,
        headers: {
            'X-CSRFToken': csrfToken
        }
    })
    .then(response => response.json())
    .then(data => {
        if (callback) callback(data);
    })
    .catch(error => {
        console.error('Form submit error:', error);
    });
}

// ===== Lazy Load Images =====
function initLazyLoad() {
    const lazyImages = document.querySelectorAll('img[data-src]');

    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.removeAttribute('data-src');
                observer.unobserve(img);
            }
        });
    });

    lazyImages.forEach(img => imageObserver.observe(img));
}

// ===== Debounce Function =====
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ===== Format Date =====
function formatDate(date) {
    const options = {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return new Date(date).toLocaleDateString('ru-RU', options);
}

// ===== Escape HTML =====
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ===== Show Toast Notification =====
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toastContainer') || createToastContainer();

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${escapeHtml(message)}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;

    toastContainer.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();

    toast.addEventListener('hidden.bs.toast', () => toast.remove());
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '9999';
    document.body.appendChild(container);
    return container;
}

// ===== Copy to Clipboard =====
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Скопировано в буфер обмена', 'success');
    }).catch(err => {
        console.error('Copy failed:', err);
        showToast('Не удалось скопировать', 'danger');
    });
}

// ===== Confirm Dialog =====
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// ===== Track Page Views for Recommendations =====
function trackPageView(postId, tags) {
    let viewedPosts = getCookie('viewed_posts') || '';
    const postsArray = viewedPosts ? viewedPosts.split(',') : [];

    if (!postsArray.includes(postId.toString())) {
        postsArray.push(postId.toString());
        // Keep only last 50 viewed posts
        if (postsArray.length > 50) {
            postsArray.shift();
        }
        setCookie('viewed_posts', postsArray.join(','), 30);
    }

    // Track tags
    if (tags && tags.length > 0) {
        let viewedTags = getCookie('viewed_tags') || '';
        let tagsArray = viewedTags ? viewedTags.split(',') : [];

        tags.forEach(tag => {
            if (!tagsArray.includes(tag)) {
                tagsArray.push(tag);
            }
        });

        // Keep only last 30 tags
        if (tagsArray.length > 30) {
            tagsArray = tagsArray.slice(-30);
        }
        setCookie('viewed_tags', tagsArray.join(','), 30);
    }
}

// Export functions for global use
window.showToast = showToast;
window.copyToClipboard = copyToClipboard;
window.confirmAction = confirmAction;
window.trackPageView = trackPageView;
window.acceptCookies = acceptCookies;
window.declineCookies = declineCookies;