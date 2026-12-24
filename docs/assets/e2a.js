/* Four small interactive parts. Without JavaScript the page still shows its tables. They send nothing. */
(function () {
  function el(tag, props, kids) {
    var n = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) { if (k === 'text') n.textContent = props[k]; else if (k === 'on') n.addEventListener('click', props[k]); else n.setAttribute(k, props[k]); });
    (kids || []).forEach(function (c) { n.appendChild(c); });
    return n;
  }
  function base() { var s = document.querySelector('script[src*="assets/e2a.js"]'); return s ? s.src.split('assets/e2a.js')[0] : './'; }
  var GH = 'https://github.com/subhamviky/';
  var TREE = {
    q: 'What are you here to do?', a: [
      ['Run an AI application', { q: 'What does the model do?', a: [
        ['Explains facts my code reads', { r: 'E2A Core, with create_governed_agent', why: 'One call. Your check decides whether the answer is used.', u: 'core/quickstart/' }],
        ['Its answer leads to a change', { r: 'E2A Core, with a workflow', why: 'The action runs once, after an approval you define.', u: 'core/guides/#change-data-with-an-approval' }],
        ['Chooses what to look up', { r: 'The orchestration extension', why: 'A LangChain agent gathers evidence inside E2A limits.', u: GH + 'e2a-orchestration' }],
        ['Nothing, there is no model', { r: 'E2A CQRS', why: 'The same safety rules for ordinary commands and queries.', u: GH + 'e2a-framework/blob/main/docs/CQRS_IMPLEMENTATION_PLAYBOOK.md' }]] }],
      ['Build software with AI', { q: 'Where are you starting?', a: [
        ['From nothing', { r: 'P0', why: 'It creates the project skeleton.', u: GH + 'a2c-framework/blob/main/docs/P0_FRAMEWORK_REFERENCE.md' }],
        ['From a contract or base class', { r: 'G2C', why: 'It generates classes and checks them.', u: GH + 'a2c-framework/blob/main/docs/G2C_FRAMEWORK_REFERENCE.md' }],
        ['From a design', { r: 'A2C', why: 'It turns the design into code, infrastructure and CI.', u: GH + 'a2c-framework/blob/main/docs/A2C_FRAMEWORK_REFERENCE.md' }],
        ['I want the whole pipeline', { r: 'E2A AI-DLC', why: 'It runs P0, G2C and A2C as one pipeline that can resume.', u: GH + 'e2a-framework/blob/main/docs/AIDLC_IMPLEMENTATION_PLAYBOOK.md' }]] }],
      ['Connect a provider', { r: 'Managed providers', why: 'Six profiles for models and cloud services.', u: 'providers/' }]]
  };
  function chooser(box) {
    var path = [];
    function draw(focus) {
      var node = path.reduce(function (n, i) { return n.a[i][1]; }, TREE), kids = [];
      if (node.r) {
        kids = [el('h4', { text: node.r, tabindex: '-1' }), el('p', { text: node.why }),
          el('p', {}, [el('a', { href: /^http/.test(node.u) ? node.u : base() + node.u, text: 'Open it' })])];
      } else {
        kids = [el('h4', { text: node.q, tabindex: '-1' }), el('div', { class: 'e2a-row' }, node.a.map(function (a, i) {
          return el('button', { type: 'button', text: a[0], on: function () { path.push(i); draw(true); } }); }))];
      }
      if (path.length) kids.push(el('button', { type: 'button', text: 'Back', on: function () { path.pop(); draw(true); } }));
      box.replaceChildren(el('div', { class: 'e2a-w', role: 'group', 'aria-label': 'Which one do I need?' }, kids));
      if (focus) box.querySelector('h4').focus();
    }
    draw(false);
  }
  function walk(box) {
    var rows = Array.prototype.map.call(box.querySelectorAll('tbody tr'), function (r) { return Array.prototype.map.call(r.cells, function (c) { return c.innerHTML; }); });
    if (!rows.length) return;
    var at = 0, bar = el('div', { class: 'e2a-steps' }), body = el('div', { 'aria-live': 'polite' });
    var prev = el('button', { type: 'button', text: 'Previous', on: function () { go(at - 1); } });
    var next = el('button', { type: 'button', class: 'go', text: 'Next', on: function () { go(at + 1); } });
    rows.forEach(function (r, i) { bar.appendChild(el('button', { type: 'button', class: r[1] === 'E2A' ? 'e2a-own' : 'e2a-you', 'aria-label': 'Step ' + (i + 1) + ', ' + r[0], on: function () { go(i); } })); });
    function go(i) {
      if (i < 0 || i >= rows.length) return;
      at = i; var r = rows[i], own = r[1] === 'E2A';
      Array.prototype.forEach.call(bar.children, function (b, j) { if (j === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
      var tag = el('span', { class: 'e2a-tag ' + (own ? 'e2a-own' : 'e2a-you') }); tag.innerHTML = r[1];
      var what = el('p'), stop = el('p'); what.innerHTML = r[2]; stop.innerHTML = '<strong>If it stops here:</strong> ' + r[3];
      body.replaceChildren(el('h4', { text: (i + 1) + ' of ' + rows.length + ': ' + r[0] }), tag, what, stop);
      prev.disabled = i === 0; next.disabled = i === rows.length - 1;
    }
    var all = el('details', {}, [el('summary', { text: 'Show all steps as a table' })]);
    while (box.firstChild) all.appendChild(box.firstChild);
    box.appendChild(el('div', { class: 'e2a-w' }, [bar, body, el('div', { class: 'e2a-row' }, [prev, next])]));
    box.appendChild(all); go(0);
  }
  var CODE = "agent = create_governed_agent(\n    name='invoice_review',\n    instructions=RULES,\n    prepare=read_facts,\n    evaluate=check_answer)\n\nbindings = bindings_from_profile()\nagent.run({'query': question},\n          config=bindings.config(),\n          tenant_id='t1')";
  function page(name) { return base() + 'providers/' + name + '/'; }
  function providers(box) {
    var list = window.E2A_PROVIDERS; if (!list) return;
    var row = el('div', { class: 'e2a-row', role: 'group', 'aria-label': 'Provider' }), right = el('div', { 'aria-live': 'polite' });
    function pick(p, b) {
      Array.prototype.forEach.call(row.children, function (x) { x.setAttribute('aria-pressed', x === b); });
      var dl = el('dl'); p.services.forEach(function (s) { dl.appendChild(el('dt', { text: s[0], class: s[1] ? '' : 'e2a-off' })); dl.appendChild(el('dd', { text: s[1] || 'your own, or the E2A default', class: s[1] ? '' : 'e2a-off' })); });
      right.replaceChildren(el('h4', { text: 'What changes' }),
        el('pre', { text: 'E2A_PROVIDER_PROFILE=' + p.name + '\n\n# inside the profile\nllm_service: ' + p.binding.split(':')[1] + '\nmodel_id: ' + p.modelId, tabindex: '0' }), dl,
        el('p', { text: p.live ? 'Tested offline, and run live once with synthetic data.' : 'Tested offline with the real SDK. Not run live.' }),
        el('p', {}, [el('a', { href: page(p.name), text: 'More about ' + p.button })]));
    }
    list.forEach(function (p) { var b = el('button', { type: 'button', text: p.button, on: function () { pick(p, b); } }); row.appendChild(b); });
    box.replaceChildren(el('div', { class: 'e2a-w' }, [row, el('div', { class: 'e2a-two' }, [
      el('div', {}, [el('h4', { text: 'What stays the same' }), el('pre', { text: CODE, tabindex: '0' })]), right])]));
    pick(list[0], row.firstChild);
  }
  function remembered(name) { try { if (name === undefined) return sessionStorage.getItem('e2a-tab'); sessionStorage.setItem('e2a-tab', name); } catch (e) { return null; } }
  function tabs(box) {
    var parts = Array.prototype.slice.call(box.querySelectorAll(':scope > details')); if (!parts.length) return;
    var row = el('div', { class: 'e2a-tabs', role: 'tablist', 'aria-label': 'Provider' });
    var pairs = parts.map(function (d, i) {
      var name = d.querySelector('summary').textContent, id = 'e2a-tab-' + i;
      var panel = el('div', { role: 'tabpanel', id: id, 'aria-label': name }); d.querySelector('summary').remove();
      while (d.firstChild) panel.appendChild(d.firstChild);
      var tab = el('button', { type: 'button', role: 'tab', 'aria-controls': id, text: name, on: function () { show(i, true); } });
      row.appendChild(tab); return { name: name, tab: tab, panel: panel };
    });
    function show(at, keep) {
      pairs.forEach(function (p, i) { p.tab.setAttribute('aria-selected', i === at); p.tab.tabIndex = i === at ? 0 : -1; p.panel.hidden = i !== at; });
      var t = pairs[at].tab; row.scrollLeft = Math.max(0, t.offsetLeft - row.offsetLeft - 24);
      if (keep) remembered(pairs[at].name);
    }
    row.addEventListener('keydown', function (e) {
      var at = pairs.findIndex(function (p) { return p.tab === document.activeElement; }), go = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: pairs.length - 1 }[e.key];
      if (go === undefined) return; e.preventDefault(); go = (go + pairs.length) % pairs.length; show(go, true); pairs[go].tab.focus();
    });
    box.replaceChildren(row); pairs.forEach(function (p) { box.appendChild(p.panel); });
    var last = remembered(); show(Math.max(0, pairs.findIndex(function (p) { return p.name === last; })), false);
  }
  var KIND = { tabs: tabs, chooser: chooser, walk: walk, providers: providers };
  function start() { document.querySelectorAll('[data-widget]').forEach(function (b) { if (!b.dataset.on) { b.dataset.on = '1'; KIND[b.dataset.widget](b); } }); }
  if (window.document$ && window.document$.subscribe) window.document$.subscribe(start);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
