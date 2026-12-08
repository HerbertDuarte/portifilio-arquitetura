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

const carousel = document.querySelector('[data-carousel]');
const rotationControl = carousel.querySelector('[data-carousel-toggle]');
const slide = carousel.querySelector('[data-carousel-slide]');
const slideLink = carousel.querySelector('[data-carousel-link]');
const slideArt = carousel.querySelector('[data-carousel-art]');
const slideTitle = carousel.querySelector('[data-carousel-title]');
const position = carousel.querySelector('[data-carousel-position]');
const reduceRotation = matchMedia('(prefers-reduced-motion: reduce)');
let activeArt = slideArt.querySelector('img');
let slideIndex = 0;
let requestedIndex = 0;
let requestVersion = 0;
let visible = false;
let hovering = false;
let rotating = !reduceRotation.matches;
let rotationTimer;

function canRotate() {
  return rotating && visible && !hovering && !document.hidden;
}

function syncRotation() {
  clearInterval(rotationTimer);
  rotationControl.textContent = rotating ? 'Pausar' : 'Retomar';
  rotationControl.setAttribute('aria-label', rotating ? 'Pausar rotação automática' : 'Retomar rotação automática');
  slide.setAttribute('aria-live', rotating ? 'off' : 'polite');
  if (canRotate()) rotationTimer = setInterval(() => showTopic(1, true), 5200);
}

async function showTopic(increment, automatic = false) {
  requestedIndex = (requestedIndex + increment + topics.length) % topics.length;
  const index = requestedIndex;
  const version = ++requestVersion;
  const topic = topics[index];
  const title = topic.querySelector('.topic-text strong').textContent;
  const nextArt = new Image(720, 900);
  nextArt.alt = '';
  nextArt.src = topic.querySelector('img').src;
  try {
    await nextArt.decode();
  } catch {
    if (version === requestVersion) requestedIndex = slideIndex;
    return;
  }
  if (version !== requestVersion) return;
  if (automatic && !canRotate()) {
    requestedIndex = slideIndex;
    return;
  }

  const previousArt = activeArt;
  activeArt = nextArt;
  slideIndex = index;
  slideArt.append(nextArt);
  slideLink.href = `${topic.pathname}#demonstracao`;
  slideTitle.textContent = title;
  slide.setAttribute('aria-label', `${title}, ${index + 1} de ${topics.length}`);
  position.textContent = `${String(index + 1).padStart(2, '0')} / ${topics.length}`;

  if (reduceRotation.matches) {
    previousArt.remove();
  } else {
    const fade = nextArt.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 300, easing: 'ease-out' });
    fade.finished.then(() => previousArt.remove(), () => previousArt.remove());
  }
}

function selectTopic(increment) {
  rotating = false;
  syncRotation();
  showTopic(increment);
}

carousel.querySelector('[data-carousel-previous]').addEventListener('click', () => selectTopic(-1));
carousel.querySelector('[data-carousel-next]').addEventListener('click', () => selectTopic(1));
rotationControl.addEventListener('click', () => {
  rotating = !rotating;
  syncRotation();
});
carousel.addEventListener('focusin', (event) => {
  if (!event.target.matches(':focus-visible')) return;
  rotating = false;
  syncRotation();
});
carousel.addEventListener('pointerenter', (event) => {
  if (event.pointerType !== 'mouse') return;
  hovering = true;
  syncRotation();
});
carousel.addEventListener('pointerleave', () => {
  hovering = false;
  syncRotation();
});
reduceRotation.addEventListener('change', (event) => {
  if (event.matches) rotating = false;
  syncRotation();
});
document.addEventListener('visibilitychange', syncRotation);
window.addEventListener('pagehide', () => clearInterval(rotationTimer));
window.addEventListener('pageshow', syncRotation);
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  syncRotation();
}, { threshold: .25 }).observe(carousel);
carousel.querySelector('[data-carousel-controls]').hidden = false;
syncRotation();
