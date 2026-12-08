const INDEX_URL = '/assets/search-index.json';
const isApple = /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent);
const normalize = (text) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();

let entries = null;
let loadFailed = false;
let loading = null;
let dialog = null;
let input;
let list;
let status;
let results = [];
let activeIndex = -1;

function loadIndex() {
  if (!loading) {
    loading = fetch(INDEX_URL)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((data) => { entries = data; })
      .catch(() => { loadFailed = true; });
  }
  return loading;
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function search(query) {
  const terms = normalize(query).trim().split(/\s+/).filter(Boolean);
  if (!terms.length) return entries;
  return entries
    .map((entry) => {
      const title = normalize(entry.title);
      const haystack = normalize([entry.title, entry.question, entry.intro, entry.group, ...entry.videos].join(' '));
      if (!terms.every((term) => haystack.includes(term))) return null;
      const score = terms.reduce((total, term) => total + (title.includes(term) ? 2 : 0), 0);
      return { entry, score };
    })
    .filter(Boolean)
    .sort((a, b) => b.score - a.score)
    .map(({ entry }) => entry);
}

function updateActive() {
  Array.from(list.children).forEach((item, index) => {
    item.setAttribute('aria-selected', String(index === activeIndex));
  });
  if (activeIndex >= 0) {
    input.setAttribute('aria-activedescendant', `busca-opcao-${activeIndex}`);
    list.children[activeIndex].scrollIntoView({ block: 'nearest' });
  } else {
    input.removeAttribute('aria-activedescendant');
  }
}

function go(index) {
  const target = results[index];
  if (target) window.location.href = target.url;
}

function option(entry, index) {
  const item = element('li', 'search-result');
  item.id = `busca-opcao-${index}`;
  item.setAttribute('role', 'option');
  item.setAttribute('aria-selected', 'false');
  item.append(
    element('strong', '', entry.title),
    element('span', '', entry.question),
    element('span', 'search-group', entry.group),
  );
  item.addEventListener('pointermove', () => {
    if (activeIndex !== index) {
      activeIndex = index;
      updateActive();
    }
  });
  item.addEventListener('click', () => go(index));
  return item;
}

function render(query) {
  if (!entries) {
    results = [];
    list.replaceChildren();
    status.textContent = loadFailed ? 'Não foi possível carregar o catálogo.' : 'Carregando catálogo…';
    return;
  }
  results = search(query);
  list.replaceChildren(...results.map(option));
  activeIndex = results.length ? 0 : -1;
  updateActive();
  if (!results.length) status.textContent = 'Nenhum tema encontrado.';
  else if (results.length === 1) status.textContent = '1 tema encontrado.';
  else status.textContent = `${results.length} temas encontrados.`;
}

function build() {
  if (dialog) return;
  dialog = element('dialog', 'search-dialog');
  dialog.setAttribute('aria-labelledby', 'busca-titulo');

  const panel = element('div', 'search-panel');
  const head = element('div', 'search-head');
  const heading = element('h2', 'search-heading', 'Buscar no catálogo');
  heading.id = 'busca-titulo';
  const close = element('button', 'search-close', 'Fechar');
  close.type = 'button';
  close.addEventListener('click', () => dialog.close());
  head.append(heading, close);

  input = element('input', 'search-input');
  input.type = 'search';
  input.id = 'busca-input';
  input.placeholder = 'Ex.: retry, saga, SLO';
  input.autocomplete = 'off';
  input.spellcheck = false;
  input.setAttribute('aria-label', 'Buscar temas do catálogo');
  input.setAttribute('role', 'combobox');
  input.setAttribute('aria-autocomplete', 'list');
  input.setAttribute('aria-expanded', 'true');
  input.setAttribute('aria-controls', 'busca-resultados');

  status = element('p', 'search-status');
  status.setAttribute('aria-live', 'polite');

  list = element('ul', 'search-results');
  list.id = 'busca-resultados';
  list.setAttribute('role', 'listbox');
  list.setAttribute('aria-label', 'Temas encontrados');

  panel.append(head, input, status, list);
  dialog.append(panel);
  document.body.append(dialog);

  input.addEventListener('input', () => render(input.value));
  input.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      if (!results.length) return;
      event.preventDefault();
      const step = event.key === 'ArrowDown' ? 1 : -1;
      activeIndex = (activeIndex + step + results.length) % results.length;
      updateActive();
    } else if (event.key === 'Enter' && activeIndex >= 0) {
      event.preventDefault();
      go(activeIndex);
    }
  });
  // Clicar fora do painel, na área do fundo, fecha a busca.
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) dialog.close();
  });
}

function open() {
  build();
  input.value = '';
  if (!dialog.open) dialog.showModal();
  input.focus();
  render('');
  if (!entries) loadIndex().then(() => render(input.value));
}

document.addEventListener('keydown', (event) => {
  if (event.key.toLowerCase() !== 'k' || event.altKey || event.shiftKey) return;
  if (!(event.ctrlKey || event.metaKey)) return;
  event.preventDefault();
  if (dialog && dialog.open) dialog.close();
  else open();
});

document.querySelectorAll('[data-search-open]').forEach((button) => {
  button.addEventListener('click', open);
  const shortcut = button.querySelector('kbd');
  if (shortcut && isApple) shortcut.textContent = '⌘K';
});
