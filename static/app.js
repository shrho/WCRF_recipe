/* WCRF recipe app — client-side behaviour (mobile-first + PWA). */
(function () {
  'use strict';

  // ---- Mobile overflow menu (auth + admin) ----
  var menuBtn = document.getElementById('menu-btn');
  var mobileMenu = document.getElementById('mobile-menu');
  if (menuBtn && mobileMenu) {
    menuBtn.addEventListener('click', function () {
      var open = mobileMenu.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    mobileMenu.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () {
        mobileMenu.classList.remove('open');
        menuBtn.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // ---- PWA: service worker + install prompt ----
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('/sw.js').catch(function (err) {
        console.warn('SW register failed', err);
      });
    });
  }
  var deferredPrompt = null;
  var banner = document.getElementById('install-banner');
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferredPrompt = e;
    if (banner) banner.classList.add('show');
  });
  window.addEventListener('appinstalled', function () {
    deferredPrompt = null;
    if (banner) banner.classList.remove('show');
  });
  if (banner) {
    var installBtn = banner.querySelector('.install-btn');
    var installDismiss = banner.querySelector('.install-dismiss');
    if (installBtn) {
      installBtn.addEventListener('click', function () {
        if (!deferredPrompt) return;
        deferredPrompt.prompt();
        deferredPrompt.userChoice.then(function () {
          deferredPrompt = null;
          banner.classList.remove('show');
        });
      });
    }
    if (installDismiss) {
      installDismiss.addEventListener('click', function () { banner.classList.remove('show'); });
    }
  }

  // ---- Favorite + share (any page with these buttons) ----
  document.querySelectorAll('.fav-btn').forEach(function (btn) {
    btn.addEventListener('click', async function () {
      var id = btn.dataset.id;
      var res = await fetch('/recipe/' + id + '/favorite', { method: 'POST' });
      var data = await res.json();
      if (data.error) { alert(data.error); return; }
      var heart = btn.querySelector('.heart');
      var count = btn.querySelector('.fav-count');
      heart.textContent = data.favorited ? '♥' : '♡';
      count.textContent = data.favorite_count;
      btn.classList.toggle('on', data.favorited);
      btn.dataset.favorited = data.favorited ? '1' : '0';
      // On the "My Recipes" page, hide the card when unfavouriting.
      if (!data.favorited && btn.closest('#favorite-grid')) {
        var card = btn.closest('.recipe-card');
        if (card) card.style.display = 'none';
      }
    });
  });
  document.querySelectorAll('.share-btn').forEach(function (btn) {
    btn.addEventListener('click', async function () {
      var id = btn.dataset.id;
      var res = await fetch('/recipe/' + id + '/share', { method: 'POST' });
      var data = await res.json();
      if (data.error) { alert(data.error); return; }
      btn.querySelector('.share-count').textContent = data.share_count;
    });
  });

  // ---- Whole card tappable (ignore the action buttons) ----
  document.querySelectorAll('.recipe-card').forEach(function (card) {
    card.addEventListener('click', function (e) {
      if (e.target.closest('.card-actions')) return;
      var link = card.querySelector('h2 a');
      if (link) window.location.href = link.getAttribute('href');
    });
  });

  // ---- Cooking checklist (recipe detail page) ----
  document.querySelectorAll('[data-checklist]').forEach(function (list) {
    var key = 'wcrf-check-' + list.dataset.recipe + '-' + list.dataset.section;
    var checked = new Set();
    try {
      var raw = localStorage.getItem(key);
      if (raw) checked = new Set(JSON.parse(raw));
    } catch (e) {}
    var items = Array.prototype.slice.call(list.querySelectorAll('.check-item'));
    var section = list.closest('.checklist-section');
    var counter = section ? section.querySelector('.check-progress') : null;
    function persist() {
      try { localStorage.setItem(key, JSON.stringify(Array.from(checked))); } catch (e) {}
    }
    function refresh() {
      if (counter) counter.textContent = checked.size + ' / ' + items.length;
    }
    items.forEach(function (item, i) {
      var box = item.querySelector('input[type=checkbox]');
      if (!box) return;
      if (checked.has(i)) { box.checked = true; item.classList.add('done'); }
      box.addEventListener('change', function () {
        if (box.checked) checked.add(i); else checked.delete(i);
        item.classList.toggle('done', box.checked);
        persist();
        refresh();
      });
    });
    refresh();
    if (section) {
      var reset = section.querySelector('.check-reset');
      if (reset) {
        reset.addEventListener('click', function () {
          checked = new Set();
          items.forEach(function (item) {
            var box = item.querySelector('input[type=checkbox]');
            if (box) box.checked = false;
            item.classList.remove('done');
          });
          persist();
          refresh();
        });
      }
    }
  });

  // ---- Home list: filter + sort + mobile sheet (index page only) ----
  var recipesEl = document.getElementById('recipes-data');
  if (recipesEl) {
    var recipes = JSON.parse(recipesEl.textContent);
    var byId = {};
    recipes.forEach(function (r) { byId[r.id] = r; });

    var grid = document.getElementById('recipe-grid');
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.recipe-card'));
    var categoryCheckboxes = document.querySelectorAll('#category-list input[data-filter="category"]');
    var ingredientSearch = document.getElementById('ingredient-search');
    var clearBtn = document.getElementById('clear-filters');
    var countEls = document.querySelectorAll('.result-count');
    var sortSelect = document.getElementById('sort-select');
    var total = cards.length;

    cards.forEach(function (c, i) { c.dataset.orig = i; });

    function getSelectedCategories() {
      return Array.prototype.slice.call(categoryCheckboxes)
        .filter(function (cb) { return cb.checked; })
        .map(function (cb) { return cb.value; });
    }
    function matchesIngredient(card, term) {
      if (!term) return true;
      var recipe = byId[card.dataset.id];
      if (!recipe) return true;
      var blob = [recipe.title, recipe.description, (recipe.ingredients || [])].join(' ');
      return blob.toLowerCase().indexOf(term.toLowerCase()) !== -1;
    }
    function applyFilter() {
      var selected = getSelectedCategories();
      var term = (ingredientSearch && ingredientSearch.value || '').trim();
      var showing = 0;
      cards.forEach(function (card) {
        var catMatch = selected.length === 0 || selected.indexOf(card.dataset.category) !== -1;
        var ingMatch = matchesIngredient(card, term);
        var show = catMatch && ingMatch;
        card.style.display = show ? '' : 'none';
        if (show) showing++;
      });
      countEls.forEach(function (el) { el.textContent = showing + ' / ' + total + '개'; });
    }
    function applySort() {
      var mode = sortSelect ? sortSelect.value : 'default';
      var sorted = cards.slice();
      if (mode === 'name') {
        sorted.sort(function (a, b) {
          return (a.dataset.title || '').localeCompare(b.dataset.title || '', 'ko');
        });
      } else if (mode === 'category') {
        sorted.sort(function (a, b) {
          return (a.dataset.category || '').localeCompare(b.dataset.category || '');
        });
      } else {
        sorted.sort(function (a, b) { return (+a.dataset.orig) - (+b.dataset.orig); });
      }
      sorted.forEach(function (c) { grid.appendChild(c); });
    }
    categoryCheckboxes.forEach(function (cb) { cb.addEventListener('change', applyFilter); });
    if (ingredientSearch) ingredientSearch.addEventListener('input', applyFilter);
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        categoryCheckboxes.forEach(function (cb) { cb.checked = false; });
        if (ingredientSearch) ingredientSearch.value = '';
        applyFilter();
      });
    }
    if (sortSelect) sortSelect.addEventListener('change', applySort);

    // Mobile filter sheet
    var filterToggle = document.getElementById('filter-toggle');
    var filterClose = document.getElementById('filter-close');
    var backdrop = document.getElementById('sheet-backdrop');
    var filters = document.getElementById('filters');
    function openSheet() {
      if (filters) filters.classList.add('open');
      if (backdrop) backdrop.classList.add('open');
    }
    function closeSheet() {
      if (filters) filters.classList.remove('open');
      if (backdrop) backdrop.classList.remove('open');
    }
    if (filterToggle) filterToggle.addEventListener('click', openSheet);
    if (filterClose) filterClose.addEventListener('click', closeSheet);
    if (backdrop) backdrop.addEventListener('click', closeSheet);

    applyFilter();
  }
})();
