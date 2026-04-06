// LocalGems — main.js
// Handles: page loader, auth card system, role switch modal,
//          theme toggle, spotlight carousel, navbar interactions

'use strict';

// ─── PAGE LOADER ──────────────────────────────────────────────────────────────
// Hide the gem loader once the page is fully painted
window.addEventListener('load', () => {
    const loader = document.getElementById('page-loader');
    if (!loader) return;
    setTimeout(() => loader.classList.add('hidden'), 300);
});

// Show loader on every internal navigation click so transitions feel smooth
document.addEventListener('click', (e) => {
    const link = e.target.closest('a');
    if (!link) return;
    const href = link.getAttribute('href');
    // skip anchors, external links, auth overlays
    if (!href || href.startsWith('#') || href.startsWith('http') || href.startsWith('//')) return;
    if (link.getAttribute('target') === '_blank') return;
    const loader = document.getElementById('page-loader');
    if (loader) loader.classList.remove('hidden');
});

// Also show loader on form submits
document.addEventListener('submit', () => {
    const loader = document.getElementById('page-loader');
    if (loader) loader.classList.remove('hidden');
});


// ─── THEME TOGGLE ─────────────────────────────────────────────────────────────
const html        = document.documentElement;
const themeToggle = document.getElementById('themeToggle');
const THEME_KEY   = 'lg_theme';

function applyTheme(theme) {
    html.setAttribute('data-theme', theme);
    localStorage.setItem(THEME_KEY, theme);
}

// restore saved theme on load
const savedTheme = localStorage.getItem(THEME_KEY);
if (savedTheme) applyTheme(savedTheme);

themeToggle?.addEventListener('click', () => {
    const current = html.getAttribute('data-theme') || 'light';
    applyTheme(current === 'light' ? 'dark' : 'light');
});


// ─── AUTH CARD SYSTEM ─────────────────────────────────────────────────────────
// All auth forms live on the homepage as animated card overlays.
// No separate pages for login / register / forgot password.

const authOverlay = document.getElementById('authOverlay');
const allCards    = document.querySelectorAll('.auth-card');

window.showAuthCard = function(name) {
    if (!authOverlay) return;

    // hide all cards first
    allCards.forEach(card => {
        card.classList.add('hidden');
        card.classList.remove('active');
    });

    const target = document.getElementById(`card-${name}`);
    if (!target) return;

    target.classList.remove('hidden');
    authOverlay.classList.add('open');
    document.body.style.overflow = 'hidden';

    // tiny delay so the display:none toggle has time to flush before animating
    requestAnimationFrame(() => {
        requestAnimationFrame(() => target.classList.add('active'));
    });
};

window.closeAuth = function() {
    authOverlay?.classList.remove('open');
    document.body.style.overflow = '';
    setTimeout(() => {
        allCards.forEach(c => {
            c.classList.remove('active');
            c.classList.add('hidden');
        });
    }, 300);
};

window.closeAuthOverlay = function(e) {
    // close only when clicking the dark backdrop, not the card itself
    if (e.target === authOverlay) closeAuth();
};

// close on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeAuth();
        closeRoleModal();
    }
});


// ─── PASSWORD VISIBILITY TOGGLE ───────────────────────────────────────────────
window.togglePw = function(inputId) {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.type = input.type === 'password' ? 'text' : 'password';
};


// ─── ROLE SWITCH MODAL ────────────────────────────────────────────────────────
// Navbar toggle triggers a confirmation popup before switching roles.

const roleSwitchModal = document.getElementById('roleSwitchModal');
const roleToggleBtn   = document.getElementById('roleToggleBtn');
const confirmSwitchBtn = document.getElementById('confirmSwitchBtn');
const becomeTalentorBtn = document.getElementById('becomeTalentorBtn');

let pendingRole = null;

function openRoleModal(targetRole) {
    if (!roleSwitchModal) return;
    pendingRole = targetRole;

    const title = document.getElementById('roleSwitchTitle');
    const body  = document.getElementById('roleSwitchBody');
    if (title) title.textContent = `Switch to ${targetRole}?`;
    if (body)  body.textContent  = `Are you sure you want to switch to ${targetRole} mode?`;

    roleSwitchModal.classList.add('open');
    document.body.style.overflow = 'hidden';
}

window.closeRoleModal = function() {
    roleSwitchModal?.classList.remove('open');
    document.body.style.overflow = '';
    pendingRole = null;
};

roleToggleBtn?.addEventListener('click', () => {
    const current = roleToggleBtn.dataset.current;
    const target  = current === 'Client' ? 'Talentor' : 'Client';
    openRoleModal(target);
});

becomeTalentorBtn?.addEventListener('click', () => {
    openRoleModal('Talentor');
});

confirmSwitchBtn?.addEventListener('click', async () => {
    if (!pendingRole) return;

    confirmSwitchBtn.textContent = 'Switching…';
    confirmSwitchBtn.disabled    = true;

    try {
        const res = await fetch('/switch-role/', {
            method: 'POST',
            headers: {
                'Content-Type':     'application/x-www-form-urlencoded',
                'X-CSRFToken':      getCsrf(),
                'X-Requested-With': 'XMLHttpRequest',
            },
            body: `target_role=${encodeURIComponent(pendingRole)}`,
        });

        const data = await res.json();
        if (data.ok) {
            // reload so navbar updates correctly
            window.location.reload();
        } else {
            showToast(data.error || 'Something went wrong.', 'error');
            confirmSwitchBtn.textContent = 'Yes, Switch';
            confirmSwitchBtn.disabled    = false;
        }
    } catch {
        showToast('Network error. Please try again.', 'error');
        confirmSwitchBtn.textContent = 'Yes, Switch';
        confirmSwitchBtn.disabled    = false;
    }

    closeRoleModal();
});

// clicking backdrop closes modal
roleSwitchModal?.addEventListener('click', (e) => {
    if (e.target === roleSwitchModal) closeRoleModal();
});


// ─── AVATAR DROPDOWN ──────────────────────────────────────────────────────────
const avatarMenuBtn  = document.getElementById('avatarMenuBtn');
const avatarDropdown = document.getElementById('avatarDropdown');

avatarMenuBtn?.addEventListener('click', (e) => {
    e.stopPropagation();
    avatarDropdown?.classList.toggle('open');
});

document.addEventListener('click', () => {
    avatarDropdown?.classList.remove('open');
});


// ─── SPOTLIGHT CAROUSEL ───────────────────────────────────────────────────────
// Auto-rotates the 6 spotlight cards one-by-one, like a story/status animation.

const track     = document.getElementById('spotlightTrack');
const dots      = document.querySelectorAll('.carousel-dot');
const cards     = track?.querySelectorAll('.spotlight-card') ?? [];
let   currentIdx = 0;
let   carouselTimer = null;

function goToSlide(idx) {
    if (!track || cards.length === 0) return;

    // on desktop all 6 visible — only animate on mobile
    const isMobile = window.innerWidth < 700;
    if (!isMobile) return;

    const cardWidth = cards[0].offsetWidth + 20; // gap = 20px
    track.style.transform = `translateX(-${idx * cardWidth}px)`;

    dots.forEach((d, i) => d.classList.toggle('active', i === idx));
    currentIdx = idx;
}

function nextSlide() {
    const next = (currentIdx + 1) % Math.max(cards.length, 1);
    goToSlide(next);
}

function startCarousel() {
    if (cards.length <= 1) return;
    carouselTimer = setInterval(nextSlide, 3500);
}

function stopCarousel() {
    clearInterval(carouselTimer);
}

dots.forEach((dot, i) => {
    dot.addEventListener('click', () => {
        stopCarousel();
        goToSlide(i);
        startCarousel();
    });
});

// pause on hover so users can read the card
track?.addEventListener('mouseenter', stopCarousel);
track?.addEventListener('mouseleave', startCarousel);

startCarousel();


// ─── MOBILE HAMBURGER MENU ───────────────────────────────────────────────────
const hamburger = document.getElementById('hamburger');
const navLinks  = document.querySelector('.nav-links');

hamburger?.addEventListener('click', () => {
    navLinks?.classList.toggle('nav-open');
    hamburger.classList.toggle('open');
});


// ─── TOAST HELPER ────────────────────────────────────────────────────────────
// Lets JS code show messages without a full page reload.

function showToast(msg, type = 'info') {
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${msg}</span><button class="toast-close" onclick="this.parentElement.remove()">×</button>`;
    container.appendChild(toast);

    // auto remove after 4s
    setTimeout(() => toast.remove(), 4000);
}

window.showToast = showToast;


// ─── CSRF HELPER ─────────────────────────────────────────────────────────────
function getCsrf() {
    const cookie = document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='));
    return cookie ? cookie.trim().split('=')[1] : '';
}

window.getCsrf = getCsrf;


// ─── TALENT SEARCH FILTER (category chips) ───────────────────────────────────
// On the talent listing page, clicking a category chip filters without reload.

document.querySelectorAll('[data-category-filter]').forEach(btn => {
    btn.addEventListener('click', () => {
        const catId = btn.dataset.categoryFilter;
        const url   = new URL(window.location.href);
        if (catId === 'all') {
            url.searchParams.delete('category');
        } else {
            url.searchParams.set('category', catId);
        }
        window.location.href = url.toString();
    });
});


// ─── AUTO-DISMISS TOASTS (server-rendered) ───────────────────────────────────
document.querySelectorAll('.toast').forEach(toast => {
    setTimeout(() => toast.remove(), 5000);
});
