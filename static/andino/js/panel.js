document.querySelector('.menu-toggle')?.addEventListener('click', () => document.body.classList.toggle('sidebar-collapsed'));
document.querySelectorAll('[data-auto-submit]').forEach(el => el.addEventListener('change', () => el.form.requestSubmit()));
