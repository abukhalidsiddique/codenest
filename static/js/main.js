(function () {
    const header = document.querySelector('[data-site-header]');
    const menuToggle = document.querySelector('[data-nav-toggle]');
    const menuPanel = document.querySelector('[data-nav-panel]');
    const backToTop = document.querySelector('[data-back-to-top]');

    const syncHeaderState = () => {
        if (window.scrollY > 12) {
            header?.classList.add('is-scrolled');
        } else {
            header?.classList.remove('is-scrolled');
        }

        if (window.scrollY > 300) {
            backToTop?.classList.add('is-visible');
        } else {
            backToTop?.classList.remove('is-visible');
        }
    };

    const closeMenu = () => {
        if (!menuPanel || !menuToggle) {
            return;
        }

        menuPanel.classList.remove('is-open');
        menuToggle.setAttribute('aria-expanded', 'false');
    };

    menuToggle?.addEventListener('click', () => {
        const expanded = menuToggle.getAttribute('aria-expanded') === 'true';
        menuToggle.setAttribute('aria-expanded', String(!expanded));
        menuPanel?.classList.toggle('is-open');
    });

    backToTop?.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });

    document.addEventListener('click', (event) => {
        if (!menuPanel || !menuToggle) {
            return;
        }

        const target = event.target;
        if (!(target instanceof Element)) {
            return;
        }

        if (!menuPanel.contains(target) && !menuToggle.contains(target)) {
            closeMenu();
        }
    });

    window.addEventListener('resize', () => {
        if (window.innerWidth > 820) {
            closeMenu();
        }
    });

    window.addEventListener('scroll', syncHeaderState, { passive: true });
    syncHeaderState();
})();