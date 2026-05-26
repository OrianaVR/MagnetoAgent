// ── SISTEMA DE TEMA GLOBAL — Magneto Empleos ──
(function() {
  const TK = 'magneto_theme';

  function applyTheme(theme) {
    const r = document.documentElement.style;
    const isDark = theme === 'dark';

    r.setProperty('--bg',      isDark ? '#0a0a0a'              : '#F3F4F8');
    r.setProperty('--nav',     isDark ? 'rgba(10,10,10,0.96)'  : 'rgba(255,255,255,0.96)');
    r.setProperty('--card',    isDark ? '#141414'              : '#FFFFFF');
    r.setProperty('--card2',   isDark ? '#1c1c1c'              : '#F8F9FB');
    r.setProperty('--card3',   isDark ? '#252525'              : '#EAECF0');
    r.setProperty('--bdr',     isDark ? 'rgba(255,255,255,.06)' : '#E4E7EE');
    r.setProperty('--bdr-s',   isDark ? 'rgba(255,255,255,.13)' : '#C9CDD9');
    r.setProperty('--txt',     isDark ? '#F0F2F8'  : '#111827');
    r.setProperty('--txt2',    isDark ? '#888'     : '#4B5563');
    r.setProperty('--txt3',    isDark ? '#4a4a4a'  : '#9CA3AF');
    r.setProperty('--grid-c',  isDark ? 'rgba(0,196,106,.025)' : 'rgba(0,196,106,.04)');
    r.setProperty('--green',   '#00C46A');
    r.setProperty('--green-dk','#009E55');
    r.setProperty('--green-10', isDark ? 'rgba(0,196,106,.1)'  : 'rgba(0,196,106,.08)');
    r.setProperty('--green-20', isDark ? 'rgba(0,196,106,.18)' : 'rgba(0,196,106,.15)');
    r.setProperty('--green-30', isDark ? 'rgba(0,196,106,.28)' : 'rgba(0,196,106,.25)');

    document.documentElement.setAttribute('data-theme', theme);
    document.querySelectorAll('.theme-btn, #theme-btn, .theme-float').forEach(btn => {
      if (btn) btn.textContent = isDark ? '☀️' : '🌙';
    });
  }

  function toggleTheme() {
    const next = (localStorage.getItem(TK) || 'dark') === 'dark' ? 'light' : 'dark';
    localStorage.setItem(TK, next);
    applyTheme(next);
  }

  applyTheme(localStorage.getItem(TK) || 'dark');
  window.toggleTheme = toggleTheme;
  window.getCurrentTheme = () => localStorage.getItem(TK) || 'dark';
})();