const btn = document.getElementById('nav-toggle');
const menu = document.getElementById('nav-menu');

if (btn && menu) {
    btn.addEventListener('click', () => {
        document.body.classList.toggle('nav-open');
        btn.setAttribute(
            'aria-expanded',
            document.body.classList.contains('nav-open') ? 'true' : 'false'
        );
    });

    document.addEventListener('click', (e) => {
        if (!btn.contains(e.target) && !menu.contains(e.target)) {
            document.body.classList.remove('nav-open');
            btn.setAttribute('aria-expanded', 'false');
        }
    });
}
