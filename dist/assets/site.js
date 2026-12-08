const filters = Array.from(document.querySelectorAll('[data-filter]'));
const topics = Array.from(document.querySelectorAll('[data-topic]'));
const topicCount = document.querySelector('[data-topic-count]');
const previewAllowed = matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
let playingPreview;

function stopPreview() {
  if (!playingPreview) return;
  playingPreview.pause();
  playingPreview.classList.remove('is-playing');
  playingPreview = undefined;
}

for (const card of topics) {
  const preview = card.querySelector('[data-preview-src]');
  card.addEventListener('pointerenter', (event) => {
    if (!previewAllowed.matches || event.pointerType === 'touch') return;
    stopPreview();
    playingPreview = preview;
    if (!preview.hasAttribute('src')) preview.src = preview.dataset.previewSrc;
    else if (preview.readyState >= 1) preview.currentTime = 0;
    preview.play().then(() => {
      if (playingPreview === preview) preview.classList.add('is-playing');
    }).catch(() => {});
  });
  card.addEventListener('pointerleave', () => {
    if (playingPreview === preview) stopPreview();
  });
}
previewAllowed.addEventListener('change', stopPreview);
window.addEventListener('pagehide', stopPreview);

filters.forEach((button) => {
  button.addEventListener('click', () => {
    stopPreview();
    filters.forEach((filter) => filter.setAttribute('aria-pressed', String(filter === button)));
    const category = button.dataset.filter;
    let visible = 0;
    topics.forEach((topic) => {
      topic.hidden = category !== 'all' && topic.dataset.topic !== category;
      if (!topic.hidden) visible += 1;
    });
    topicCount.textContent = visible === 1 ? '1 tema' : `${visible} temas`;
  });
});

document.querySelector('[data-filters]').hidden = false;
