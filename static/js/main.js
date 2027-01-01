/* Inkwell public site interactions (vanilla JS, zero dependencies). */
(function () {
    'use strict';

    // 1. Theme toggle (persisted in localStorage)
    const themeButtons = document.querySelectorAll('.theme-toggle-btn');
    themeButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            const current = document.documentElement.getAttribute('data-theme') || 'light';
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            try {
                localStorage.setItem('inkwell-theme', next);
            } catch (e) {}
        });
    });

    // 2. Sticky navbar shadow on scroll
    const navbar = document.getElementById('navbar');
    const progressBar = document.getElementById('readingProgress');
    const isPostPage = document.body.getAttribute('data-page') === 'post';

    function onScroll() {
        if (navbar) {
            navbar.classList.toggle('scrolled', window.scrollY > 10);
        }
        if (isPostPage && progressBar) {
            const doc = document.documentElement;
            const maxScroll = doc.scrollHeight - doc.clientHeight;
            const pct = maxScroll > 0 ? Math.min(100, (window.scrollY / maxScroll) * 100) : 0;
            progressBar.style.width = pct + '%';
        }
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    // 3. Mobile navigation menu
    const menuBtn = document.getElementById('mobileMenuBtn');
    const mobileMenu = document.getElementById('mobileMenu');
    if (menuBtn && mobileMenu) {
        menuBtn.addEventListener('click', () => {
            const expanded = menuBtn.getAttribute('aria-expanded') === 'true';
            menuBtn.setAttribute('aria-expanded', String(!expanded));
            mobileMenu.hidden = expanded;
        });
    }

    // 4. Dismissible toast messages (auto-hide after 7 seconds)
    document.querySelectorAll('.toast').forEach((toast) => {
        const closeBtn = toast.querySelector('.toast-close');
        function dismiss() {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(-8px)';
            toast.style.transition = 'opacity .25s ease, transform .25s ease';
            setTimeout(() => toast.remove(), 260);
        }
        if (closeBtn) closeBtn.addEventListener('click', dismiss);
        setTimeout(dismiss, 7000);
    });

    // 5. Copy article link button
    document.querySelectorAll('.copy-link-btn').forEach((btn) => {
        btn.addEventListener('click', async () => {
            const url = btn.getAttribute('data-url') || window.location.href;
            const label = btn.querySelector('.copy-label');
            try {
                await navigator.clipboard.writeText(url);
                if (label) label.textContent = 'Link copied!';
                setTimeout(() => { if (label) label.textContent = 'Copy link'; }, 2200);
            } catch (e) {
                window.prompt('Copy this link:', url);
            }
        });
    });

    // 6. Subtle scroll-reveal for cards (respecting reduced motion)
    const revealEls = document.querySelectorAll('.reveal');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reducedMotion || !('IntersectionObserver' in window)) {
        revealEls.forEach((el) => el.classList.add('is-visible'));
    } else {
        const observer = new IntersectionObserver((entries, obs) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    obs.unobserve(entry.target);
                }
            });
        }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
        revealEls.forEach((el) => observer.observe(el));
    }
})();
