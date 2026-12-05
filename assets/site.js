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

/* Formulário de inscrição (envia para o Google Forms) */
(function () {
  var form = document.getElementById('inscricao');
  if (!form) return;
  var frame = document.getElementById('gf-alvo');
  var err = form.querySelector('.form-error');
  var ok = document.querySelector('.form-ok');
  var sent = false;
  form.addEventListener('submit', function (ev) {
    var msgs = [];
    form.querySelectorAll('input').forEach(function (i) { i.classList.remove('invalid'); });
    ['entry.1869042731', 'entry.1498274965'].forEach(function (n) {
      var i = form.elements[n]; if (!i.value.trim()) { i.classList.add('invalid'); msgs.push('nome'); }
    });
    var em = form.elements['entry.810462571'];
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em.value.trim())) { em.classList.add('invalid'); msgs.push('email'); }
    var consent = form.querySelector('input[type=radio]:checked');
    if (!consent) msgs.push('autorização');
    if (msgs.length) {
      ev.preventDefault();
      err.textContent = 'É necessário indicar o primeiro e o último nome, um email válido e responder à questão sobre a autorização.';
      err.hidden = false; return;
    }
    err.hidden = true; sent = true;
    var b = form.querySelector('button'); b.disabled = true; b.textContent = 'A enviar…';
  });
  frame.addEventListener('load', function () {
    if (!sent) return;
    form.hidden = true; ok.hidden = false;
  });
})();
