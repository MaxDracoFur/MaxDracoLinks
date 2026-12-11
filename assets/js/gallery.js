// Gallery Shuffle (layouts/partials/gallery-nav.html): go to a random photo other than this one.
// Without JS the link still works: it points at a fixed photo picked at build time.
document.querySelectorAll('.gal-shuffle').forEach(function (a) {
  a.addEventListener('click', function (e) {
    var pool = (a.dataset.pool || '').split(' ').filter(function (u) { return u && u !== location.pathname; });
    if (!pool.length) return;
    e.preventDefault();
    location.href = pool[Math.floor(Math.random() * pool.length)];
  });
});
