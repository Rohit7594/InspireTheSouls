(() => {
  const root = document.documentElement;
  const key = 'its_theme';
  const prefersDark = matchMedia('(prefers-color-scheme: dark)');
  let preference;
  try { preference = localStorage.getItem(key); } catch { /* Storage may be disabled. */ }

  function applyTheme() {
    const dark = preference ? preference === 'dark' : prefersDark.matches;
    root.dataset.theme = dark ? 'dark' : 'light';
    document.getElementById('theme')?.setAttribute('aria-pressed', String(dark));
  }
  applyTheme();
  prefersDark.addEventListener('change', applyTheme);

  document.addEventListener('DOMContentLoaded', () => {
    const theme = document.getElementById('theme');
    theme.hidden = false;
    applyTheme();
    theme.addEventListener('click', () => {
      preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
      applyTheme();
      try { localStorage.setItem(key, preference); } catch { /* Session only. */ }
    });

    const finder = document.getElementById('finder');
    if (!finder) return;
    const form = finder.querySelector('form');
    const focus = form.elements.focus;
    const [empty, ...options] = focus.options;
    focus.disabled = false;

    function refreshFocus(reset = false) {
      const goal = form.elements.intention.value;
      const current = reset ? '' : focus.value;
      focus.replaceChildren(empty, ...options.filter(opt => opt.dataset.for === goal));
      focus.value = current;
      if (focus.selectedIndex < 0) focus.selectedIndex = 0;
      document.getElementById('focus-field').hidden = !goal;
    }
    refreshFocus();
    form.addEventListener('change', event => {
      if (event.target.name === 'intention') refreshFocus(true);
    });
    window.addEventListener('pageshow', () => refreshFocus());
    document.getElementById('edit')?.addEventListener('click', event => {
      event.preventDefault();
      document.getElementById('reading').hidden = true;
      finder.hidden = false;
      document.title = 'Crystal Finder | Inspire The Souls';
      window.scrollTo(0, 0);
      form.querySelector('input:checked').focus({ preventScroll: true });
    });
    form.querySelector('[aria-invalid="true"]')?.focus();
  });
})();
