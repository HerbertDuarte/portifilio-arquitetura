const demo = document.querySelector('.demo');
const { key, motionDuration, fadeDuration, steps } = window.paymentScene;
const scenarios = Array.from(demo.querySelectorAll('[data-scenario]'), (panel) => ({
  panel,
  withoutKey: panel.dataset.scenario === 'without',
  event: panel.querySelector('[data-event]'),
  eventLabel: panel.querySelector('[data-event-label]'),
  count: panel.querySelector('[data-count]'),
  countUnit: panel.querySelector('[data-count-unit]'),
  keyNote: panel.querySelector('[data-key-note]'),
  keyToken: panel.querySelector('[data-key-token]'),
}));
const previous = demo.querySelector('[data-previous]');
const next = demo.querySelector('[data-next]');
const play = demo.querySelector('[data-play]');
const caption = demo.querySelector('[data-caption]');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const lastStep = steps.length - 1;
let stepIndex = lastStep;
let timer;
let stepFade;

function renderStep() {
  const step = steps[stepIndex];
  const animate = demo.hasAttribute('data-playing') && !reducedMotion.matches;
  const stepNumber = String(stepIndex + 1).padStart(2, '0');
  demo.querySelector('[data-step-number]').textContent = `${stepNumber} / ${String(steps.length).padStart(2, '0')}`;
  demo.querySelector('[data-step-copy]').textContent = step.caption;

  for (const scenario of scenarios) {
    const state = scenario.withoutKey ? { ...step, ...step.without } : step;
    const note = state.keyNote?.replace('{key}', key) ?? '';
    scenario.panel.dataset.tone = state.tone;
    scenario.count.textContent = String(state.charges).padStart(2, '0');
    scenario.countUnit.textContent = state.charges === 1 ? 'cobrança' : 'cobranças';
    scenario.eventLabel.textContent = state.label;
    scenario.keyNote.textContent = note;
    scenario.keyNote.hidden = note === '';
    if (scenario.keyToken) {
      scenario.keyToken.textContent = key;
      scenario.keyToken.hidden = !state.carriesKey;
    }
    scenario.panel.toggleAttribute('data-carries-key', Boolean(state.carriesKey));
    scenario.event.classList.toggle('event-left', state.lane === 'left');
    scenario.event.classList.toggle('event-right', state.lane === 'right');
    scenario.event.classList.toggle('event-return', Boolean(state.returning));

    if (animate) {
      scenario.event.animate(
        [{ '--arrow-progress': '0%' }, { '--arrow-progress': '100%' }],
        { duration: motionDuration, easing: 'ease-in-out' },
      );
    }
  }

  previous.disabled = stepIndex === 0;
  next.disabled = stepIndex === lastStep;
}

function stopPlayback() {
  window.clearTimeout(timer);
  timer = undefined;
  stepFade?.cancel();
  stepFade = undefined;
  demo.removeAttribute('data-playing');
  for (const { event } of scenarios) {
    event.getAnimations().forEach((animation) => animation.cancel());
  }
  play.setAttribute('aria-label', 'Reproduzir');
  play.title = 'Reproduzir';
  caption.setAttribute('aria-live', 'polite');
}

function playCurrentStep(fadeIn = false) {
  renderStep();
  const duration = steps[stepIndex].duration;
  if (!reducedMotion.matches) {
    const fadeOffset = fadeDuration / duration;
    stepFade?.cancel();
    stepFade = demo.animate(
      [
        { '--step-opacity': fadeIn ? 0 : 1, offset: 0, easing: 'ease-in-out' },
        { '--step-opacity': 1, offset: fadeOffset },
        { '--step-opacity': 1, offset: 1 - fadeOffset, easing: 'ease-in-out' },
        { '--step-opacity': 0, offset: 1 },
      ],
      { duration, fill: 'both' },
    );
  }
  timer = window.setTimeout(() => {
    stepIndex = (stepIndex + 1) % steps.length;
    playCurrentStep(true);
  }, duration);
}

function startPlayback() {
  if (stepIndex === lastStep) stepIndex = 0;
  demo.setAttribute('data-playing', '');
  play.setAttribute('aria-label', 'Pausar');
  play.title = 'Pausar';
  caption.setAttribute('aria-live', 'off');
  playCurrentStep();
}

function moveStep(delta) {
  stopPlayback();
  stepIndex = Math.max(0, Math.min(lastStep, stepIndex + delta));
  renderStep();
}

play.addEventListener('click', () => {
  if (timer !== undefined) stopPlayback();
  else startPlayback();
});
previous.addEventListener('click', () => moveStep(-1));
next.addEventListener('click', () => moveStep(1));

document.querySelector('[data-start-demo]').addEventListener('click', () => {
  stopPlayback();
  stepIndex = 0;
  if (reducedMotion.matches) renderStep();
  else startPlayback();
});

demo.querySelector('[data-controls]').hidden = false;
if (reducedMotion.matches) renderStep();
else startPlayback();

reducedMotion.addEventListener('change', (event) => {
  if (event.matches) stopPlayback();
});

const filters = Array.from(document.querySelectorAll('[data-filter]'));
const topics = Array.from(document.querySelectorAll('[data-topic]'));
const topicCount = document.querySelector('[data-topic-count]');

filters.forEach((button) => {
  button.addEventListener('click', () => {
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
