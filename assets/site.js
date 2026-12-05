/* formaAI — comportamento partilhado */
(function () {
  // Menu em ecrãs pequenos
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.querySelector('.site-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // Datas, horários e salas (assets/config.js)
  var sessoes = window.FORMAAI_SESSOES || {};
  var prazos = window.FORMAAI_PRAZOS || {};
  document.querySelectorAll('[data-sessao]').forEach(function (el) {
    var s = sessoes[el.getAttribute('data-sessao')] || {};
    var v = (s[el.getAttribute('data-campo')] || '').trim();
    if (v) { el.textContent = v; el.classList.remove('tbd'); }
  });
  document.querySelectorAll('[data-prazo]').forEach(function (el) {
    var v = (prazos[el.getAttribute('data-prazo')] || '').trim();
    if (v) { el.textContent = v; el.classList.remove('tbd'); }
  });

  // Botões de copiar
  document.querySelectorAll('.copy').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var target = document.getElementById(btn.getAttribute('data-target'));
      if (!target) return;
      var text = target.innerText;
      var done = function () {
        var old = btn.textContent; btn.textContent = 'Copiado';
        setTimeout(function () { btn.textContent = old; }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { fallback(text); done(); });
      } else { fallback(text); done(); }
    });
  });
  function fallback(text) {
    var ta = document.createElement('textarea');
    ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(ta);
  }

  // Filtro de ferramentas por etapa
  var filterBtns = document.querySelectorAll('.filters button');
  filterBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var f = btn.getAttribute('data-filter');
      filterBtns.forEach(function (b) { b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'); });
      document.querySelectorAll('.tool-stage').forEach(function (st) {
        st.hidden = !(f === 'all' || st.getAttribute('data-stage') === f);
      });
    });
  });

  // Lista de verificação (guarda o progresso neste navegador, se possível)
  var list = document.querySelector('.checklist');
  if (list) {
    var key = 'formaai-checklist-' + (list.id || 'default');
    var boxes = list.querySelectorAll('input[type=checkbox]');
    var saved = {};
    try { saved = JSON.parse(localStorage.getItem(key) || '{}'); } catch (e) {}
    var out = document.querySelector('.progress');
    var update = function () {
      var n = 0, state = {};
      boxes.forEach(function (b, i) { if (b.checked) { n++; state[i] = 1; } });
      if (out) out.textContent = n + ' de ' + boxes.length + ' itens verificados';
      try { localStorage.setItem(key, JSON.stringify(state)); } catch (e) {}
    };
    boxes.forEach(function (b, i) { if (saved[i]) b.checked = true; b.addEventListener('change', update); });
    update();
  }
})();
