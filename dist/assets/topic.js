const player = document.querySelector('[data-topic-player]');
const toggle = document.querySelector('[data-topic-toggle]');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let wantsAutoplay = true;

player.addEventListener('play', () => {
  wantsAutoplay = false;
  toggle.textContent = 'Pausar';
});
player.addEventListener('pause', () => { toggle.textContent = 'Reproduzir'; });

function playScene() {
  player.play().catch(() => {});
}

player.controls = false;
toggle.hidden = false;
toggle.addEventListener('click', () => {
  wantsAutoplay = false;
  if (player.paused) playScene();
  else player.pause();
});
const onScreen = new IntersectionObserver(([entry]) => {
  if (!entry.isIntersecting) return;
  onScreen.disconnect();
  if (wantsAutoplay && !reducedMotion.matches) playScene();
}, { threshold: .35 });
onScreen.observe(player);

reducedMotion.addEventListener('change', ({ matches }) => {
  if (matches) player.pause();
});

for (const button of document.querySelectorAll('[data-seek]')) {
  button.hidden = false;
  button.addEventListener('click', () => {
    wantsAutoplay = false;
    player.pause();
    player.currentTime = Number(button.dataset.seek) + .05;
    player.scrollIntoView({ block: 'center' });
    toggle.focus({ preventScroll: true });
  });
}
