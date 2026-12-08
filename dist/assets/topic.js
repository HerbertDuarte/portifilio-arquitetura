const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

function setupPlayer(player) {
  const figure = player.closest('figure');
  const toggle = figure.querySelector('[data-topic-toggle]');
  let wantsAutoplay = true;

  const playScene = () => player.play().catch(() => {});

  player.addEventListener('play', () => {
    wantsAutoplay = false;
    toggle.textContent = 'Pausar';
  });
  player.addEventListener('pause', () => { toggle.textContent = 'Reproduzir'; });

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
}

document.querySelectorAll('[data-topic-player]').forEach(setupPlayer);
