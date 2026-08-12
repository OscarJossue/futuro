(() => {
  const body = document.body;
  document.querySelectorAll('[data-menu-toggle]').forEach((el) => {
    el.addEventListener('click', () => body.classList.toggle('menu-open'));
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') body.classList.remove('menu-open');
  });

  document.querySelectorAll('[data-file-input]').forEach((input) => {
    const target = document.querySelector(input.dataset.fileTarget || '');
    input.addEventListener('change', () => {
      if (!target) return;
      target.textContent = input.files && input.files[0] ? input.files[0].name : 'Seleccionar archivo';
    });
  });
})();
