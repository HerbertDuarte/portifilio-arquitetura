const demo = document.querySelector('.demo');
const steps = window.paymentSteps;
const events = Array.from(demo.querySelectorAll('[data-event]'));
const previous = demo.querySelector('[data-previous]');
const next = demo.querySelector('[data-next]');
const play = demo.querySelector('[data-play]');
const caption = demo.querySelector('[data-caption]');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const lastStep = steps.length - 1;
let stepIndex = lastStep;
let scenario = 'with';
let timer;

function sceneStep(index) {
  const step = steps[index];
  return scenario === 'without' ? { ...step, ...step.without } : step;
}

function renderStep() {
  const step = sceneStep(stepIndex);
  const stepNumber = String(stepIndex + 1).padStart(2, '0');
  demo.toggleAttribute('data-duplicate', step.charges > 1);
  demo.querySelector('[data-count]').textContent = String(step.charges).padStart(2, '0');
  demo.querySelector('[data-count-unit]').textContent = step.charges === 1 ? 'cobrança' : 'cobranças';
  demo.querySelector('[data-step-number]').textContent = `${stepNumber} / ${String(steps.length).padStart(2, '0')}`;
  demo.querySelector('[data-step-copy]').textContent = step.caption;

  events.forEach((event, index) => {
    const eventStep = sceneStep(index);
    event.dataset.visibility = index > stepIndex ? 'future' : index === stepIndex ? 'active' : 'past';
    event.dataset.tone = eventStep.tone;
    event.classList.toggle('event-left', eventStep.lane === 'left');
    event.classList.toggle('event-right', eventStep.lane === 'right');
    event.classList.toggle('event-return', Boolean(eventStep.returning));
    event.querySelector('.event-label').textContent = eventStep.label;
  });

  previous.disabled = stepIndex === 0;
  next.disabled = stepIndex === lastStep;
}

function stopPlayback() {
  window.clearTimeout(timer);
  timer = undefined;
  demo.removeAttribute('data-playing');
  play.setAttribute('aria-label', 'Reproduzir');
  play.title = 'Reproduzir';
  caption.setAttribute('aria-live', 'polite');
}

function playCurrentStep() {
  renderStep();
  const delay = stepIndex === lastStep ? 3100 : sceneStep(stepIndex).duration;
  timer = window.setTimeout(() => {
    stepIndex = (stepIndex + 1) % steps.length;
    playCurrentStep();
  }, delay);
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

demo.querySelectorAll('input[name="scenario"]').forEach((input) => {
  input.addEventListener('change', () => {
    scenario = input.value;
    renderStep();
  });
});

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
