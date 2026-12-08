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
