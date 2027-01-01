/* Inkwell Studio admin enhancements (progressive, works alongside nav_sidebar.js). */
(function () {
    'use strict';

    function init() {
        var body = document.body;
        var main = document.getElementById('main');
        var navSidebar = document.getElementById('nav-sidebar');
        var toggleBtn = document.getElementById('toggle-nav-sidebar');

        // Add body classes for login / index specific CSS scoping if missing.
        if (document.getElementById('login-form')) {
            body.classList.add('ink-login');
        }

        if (!main || !navSidebar) {
            return;
        }

        // Mobile: start with the drawer closed on a fresh visit so content isn't covered.
        try {
            var stored = localStorage.getItem('django.admin.navSidebarIsOpen');
            if (window.innerWidth <= 767 && stored === null && main.classList.contains('shifted')) {
                main.classList.remove('shifted');
            }
        } catch (e) { /* ignore storage errors */ }

        // Inject a clean "Workspace" quick-links block into the dark sidebar (once).
        if (!navSidebar.querySelector('.ink-side-quick')) {
            var quick = document.createElement('div');
            quick.className = 'ink-side-quick';

            var metaPending = document.querySelector('meta[name="ink-pending-comments"]');
            var pending = metaPending ? parseInt(metaPending.getAttribute('content'), 10) || 0 : 0;

            var html = '<span class="ink-side-label">Workspace</span>' +
                '<a class="ink-side-link ink-side-link-primary" href="/admin/"><span>Original Django Admin</span><span aria-hidden="true">⚙</span></a>' +
                '<a class="ink-side-link" href="/dashboard/"><span>Studio Dashboard</span><span aria-hidden="true">↗</span></a>' +
                '<a class="ink-side-link" href="/admin/blog/post/add/"><span>+ New Post</span></a>' +
                '<a class="ink-side-link" href="/admin/blog/comment/?is_approved__exact=0"><span>Pending Comments</span>' +
                    (pending > 0 ? '<span class="ink-side-badge">' + pending + '</span>' : '') + '</a>' +
                '<a class="ink-side-link" href="/"><span>View Live Blog</span><span aria-hidden="true">↗</span></a>';

            quick.innerHTML = html;
            var navFilter = document.getElementById('nav-filter');
            if (navFilter && navFilter.nextSibling) {
                navSidebar.insertBefore(quick, navFilter.nextSibling);
            } else {
                navSidebar.appendChild(quick);
            }
        }

        // Mobile backdrop to dismiss the slide-over sidebar cleanly.
        var backdrop = document.createElement('div');
        backdrop.className = 'ink-admin-backdrop';
        backdrop.style.cssText = 'display:none;position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:1040;backdrop-filter:blur(2px);';
        body.appendChild(backdrop);

        function syncBackdrop() {
            if (window.innerWidth <= 767 && main.classList.contains('shifted')) {
                backdrop.style.display = 'block';
            } else {
                backdrop.style.display = 'none';
            }
        }

        function closeDrawer() {
            if (main.classList.contains('shifted')) {
                if (toggleBtn) {
                    toggleBtn.click();
                } else {
                    main.classList.remove('shifted');
                }
            }
            syncBackdrop();
        }

        backdrop.addEventListener('click', closeDrawer);
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && window.innerWidth <= 767) {
                closeDrawer();
            }
        });

        if (toggleBtn) {
            toggleBtn.addEventListener('click', function () {
                setTimeout(syncBackdrop, 0);
            });
        }
        window.addEventListener('resize', syncBackdrop);
        syncBackdrop();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
