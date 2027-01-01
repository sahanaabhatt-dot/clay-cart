/**
 * CLAY CART — Frontend Interactions, Animations & Cart Management
 */

/* ── Reload on bfcache restore ───────────────────────────────────────── */
window.addEventListener('pageshow', function (event) {
  if (event.persisted) {
    window.location.reload();
  }
});

/* ── Bootstrap ───────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', function () {
  initNavbar();
  initAddToCartButtons();
  initCartPageControls();
  initProductDetailQty();
  initFormValidations();
  initScrollEffects();
  initAlertDismiss();
  initPasswordToggles();
  initPasswordStrength();
  initProductTabs();
  initProductLightbox();
  initContactInquiryForm();
  initWishlistButtons();
});

/* ================================================================
   NAVBAR — sticky state · mobile menu · search drawer · account menu
   ================================================================ */
function initNavbar() {
  var navbar       = document.getElementById('siteNavbar');
  var mobileBtn    = document.getElementById('mobileMenuBtn');
  var navLinks     = document.getElementById('navLinks');
  var searchBtn    = document.getElementById('searchToggleBtn');
  var searchDrawer = document.getElementById('searchDrawer');
  var accountBtn   = document.getElementById('accountDropdownBtn');
  var accountMenu  = document.getElementById('accountMenu');

  /* ── Scrolled header elevation ── */
  if (navbar) {
    var onScroll = function () {
      navbar.classList.toggle('scrolled', window.scrollY > 18);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ── Mobile nav ── */
  if (mobileBtn && navLinks) {
    mobileBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var isOpen = navLinks.classList.toggle('open');
      mobileBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });

    navLinks.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        navLinks.classList.remove('open');
        mobileBtn.setAttribute('aria-expanded', 'false');
      });
    });

    document.addEventListener('click', function (e) {
      if (!navLinks.contains(e.target) && !mobileBtn.contains(e.target)) {
        navLinks.classList.remove('open');
        mobileBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /* ── Search drawer ── */
  if (searchBtn && searchDrawer) {
    searchBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var opening = !searchDrawer.classList.contains('open');
      if (accountMenu) {
        accountMenu.classList.remove('open');
        if (accountBtn) accountBtn.setAttribute('aria-expanded', 'false');
      }
      searchDrawer.classList.toggle('open');
      searchBtn.setAttribute('aria-expanded', opening ? 'true' : 'false');
      if (opening) {
        var inp = searchDrawer.querySelector('input');
        if (inp) { setTimeout(function () { inp.focus(); }, 60); }
      }
    });

    document.addEventListener('click', function (e) {
      if (!searchDrawer.contains(e.target) && !searchBtn.contains(e.target)) {
        searchDrawer.classList.remove('open');
        searchBtn.setAttribute('aria-expanded', 'false');
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        searchDrawer.classList.remove('open');
        searchBtn.setAttribute('aria-expanded', 'false');
        if (accountMenu) {
          accountMenu.classList.remove('open');
          if (accountBtn) accountBtn.setAttribute('aria-expanded', 'false');
        }
      }
    });

    /* ── Live suggestions ── */
    var searchInput = searchDrawer.querySelector('input[name="q"]');
    if (searchInput) {
      var suggestBox = document.createElement('div');
      suggestBox.id = 'searchSuggestBox';
      suggestBox.className = 'search-suggest-box';
      searchDrawer.style.position = 'relative';
      searchDrawer.appendChild(suggestBox);

      var SUGGESTIONS = [
        'Clay Handi', 'Biryani Handi', 'Terracotta Pot', 'Water Matka', 'Surahi',
        'Earthen Diya', 'Diya Set', 'Lotus Diya', 'Kulhad', 'Chai Kulhad',
        'Clay Tawa', 'Serving Bowl', 'Kitchenware', 'Casserole', 'Roti Warmer',
        'Decorative Vase', 'Planter', 'Table Fountain', 'Wind Chime', 'Urli Bowl',
        'Traditional Pottery', 'Gullak', 'Havan Kund', 'Kalash', 'Martaban Jar'
      ];

      searchInput.addEventListener('input', function () {
        var val = searchInput.value.trim().toLowerCase();
        if (val.length < 2) {
          suggestBox.style.display = 'none';
          return;
        }
        var matches = SUGGESTIONS.filter(function (s) {
          return s.toLowerCase().indexOf(val) !== -1;
        }).slice(0, 6);

        if (!matches.length) {
          suggestBox.style.display = 'none';
          return;
        }

        suggestBox.innerHTML = matches.map(function (s) {
          return '<div class="sg-item">' + s + '</div>';
        }).join('');

        suggestBox.style.display = 'block';

        suggestBox.querySelectorAll('.sg-item').forEach(function (item) {
          item.addEventListener('mousedown', function (e) {
            e.preventDefault();
            searchInput.value = item.textContent;
            suggestBox.style.display = 'none';
            var form = searchDrawer.querySelector('form');
            if (form) { form.submit(); }
          });
        });
      });

      searchInput.addEventListener('blur', function () {
        setTimeout(function () {
          suggestBox.style.display = 'none';
        }, 200);
      });
    }
  }

  /* ── Account dropdown ── */
  if (accountBtn && accountMenu) {
    accountBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      if (searchDrawer) {
        searchDrawer.classList.remove('open');
        if (searchBtn) searchBtn.setAttribute('aria-expanded', 'false');
      }
      var isOpen = accountMenu.classList.toggle('open');
      accountBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });

    document.addEventListener('click', function (e) {
      if (!accountMenu.contains(e.target) && !accountBtn.contains(e.target)) {
        accountMenu.classList.remove('open');
        accountBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }
}

/* ================================================================
   SCROLL REVEAL ANIMATIONS & BACK TO TOP
   ================================================================ */
function initScrollEffects() {
  var backBtn = document.getElementById('backToTopBtn');
  if (backBtn) {
    var toggleBackBtn = function () {
      backBtn.classList.toggle('visible', window.scrollY > 420);
    };
    window.addEventListener('scroll', toggleBackBtn, { passive: true });
    toggleBackBtn();
    backBtn.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  var revealEls = document.querySelectorAll('.reveal');
  if (!revealEls.length) { return; }

  var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced || !('IntersectionObserver' in window)) {
    revealEls.forEach(function (el) { el.classList.add('revealed'); });
    return;
  }

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('revealed');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -32px 0px' });

  revealEls.forEach(function (el) { observer.observe(el); });
}

/* ================================================================
   ALERT DISMISS
   ================================================================ */
function initAlertDismiss() {
  document.querySelectorAll('.alert-close').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var alert = btn.closest('.alert');
      if (alert) {
        alert.style.opacity = '0';
        alert.style.transform = 'translateY(-6px)';
        setTimeout(function () { alert.remove(); }, 200);
      }
    });
  });
}

/* ================================================================
   TOAST NOTIFICATION
   ================================================================ */
function showToast(message, type) {
  type = type || 'success';
  var container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }
  var toast = document.createElement('div');
  toast.className = 'toast toast-' + type;

  var iconSvg = type === 'error'
    ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>'
    : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>';

  var iconSpan = document.createElement('span');
  iconSpan.className = 'toast-icon';
  iconSpan.innerHTML = iconSvg;

  var textSpan = document.createElement('span');
  textSpan.textContent = message;

  toast.appendChild(iconSpan);
  toast.appendChild(textSpan);
  container.appendChild(toast);

  setTimeout(function () {
    toast.classList.add('toast-hide');
    setTimeout(function () {
      if (toast.parentNode) { toast.parentNode.removeChild(toast); }
    }, 300);
  }, 3200);
}

/* ================================================================
   CART BADGE
   ================================================================ */
function updateCartBadge(count) {
  var badge = document.getElementById('cartBadge');
  if (!badge) { return; }
  badge.textContent = count;
  badge.style.display = count > 0 ? 'grid' : 'none';
  badge.classList.remove('bump');
  void badge.offsetWidth;
  if (count > 0) { badge.classList.add('bump'); }
}

/* ================================================================
   ADD TO CART BUTTONS  (.js-add-to-cart)
   ================================================================ */
function initAddToCartButtons() {
  var buttons = document.querySelectorAll('.js-add-to-cart');
  buttons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var productId = parseInt(btn.dataset.productId, 10);
      var quantity  = 1;
      var qtyInputId = btn.dataset.qtyInput;
      if (qtyInputId) {
        var inp = document.getElementById(qtyInputId);
        if (inp) { quantity = parseInt(inp.value, 10) || 1; }
      }

      var originalHtml = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = 'Adding…';

      fetch('/api/cart/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (document.querySelector('meta[name=csrf-token]') || {}).content || '' },
        body: JSON.stringify({ product_id: productId, quantity: quantity })
      })
      .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
      .then(function (result) {
        if (result.ok && result.data.success) {
          updateCartBadge(result.data.cart_count);
          showToast(result.data.message || 'Added to cart', 'success');
          btn.innerHTML = 'Added ✓';
          btn.classList.add('is-added');
          setTimeout(function () {
            btn.classList.remove('is-added');
            btn.innerHTML = originalHtml;
            btn.disabled = false;
          }, 950);
          return;
        } else {
          showToast(result.data.message || 'Could not add item', 'error');
        }
        btn.disabled = false;
        btn.innerHTML = originalHtml;
      })
      .catch(function () {
        showToast('Network error — please try again', 'error');
        btn.disabled = false;
        btn.innerHTML = originalHtml;
      });
    });
  });
}

/* ================================================================
   CART PAGE — quantity +/- and remove
   ================================================================ */
function initCartPageControls() {
  var container = document.getElementById('cartItemsList');
  if (!container) { return; }

  container.addEventListener('click', function (e) {
    var decBtn    = e.target.closest('.js-cart-dec');
    var incBtn    = e.target.closest('.js-cart-inc');
    var removeBtn = e.target.closest('.js-cart-remove');

    if (decBtn || incBtn) {
      var row       = e.target.closest('.cart-item');
      var productId = parseInt(row.dataset.productId, 10);
      var maxStock  = parseInt(row.dataset.maxStock, 10);
      var input     = row.querySelector('.js-cart-qty');
      var newQty    = parseInt(input.value, 10) + (incBtn ? 1 : -1);

      if (newQty < 1) { return; }
      if (newQty > maxStock) {
        showToast('Only ' + maxStock + ' units available in stock', 'error');
        return;
      }
      updateCartItem(productId, newQty, row);
    }

    if (removeBtn) {
      var row2       = e.target.closest('.cart-item');
      var productId2 = parseInt(row2.dataset.productId, 10);
      removeCartItem(productId2, row2);
    }
  });
}

function formatINR(num) {
  return '₹' + Number(num).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
}

function updateCartItem(productId, quantity, row) {
  row.classList.add('is-updating');
  fetch('/api/cart/update', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (document.querySelector('meta[name=csrf-token]') || {}).content || '' },
    body: JSON.stringify({ product_id: productId, quantity: quantity })
  })
  .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, data: d }; }); })
  .then(function (result) {
    if (result.ok && result.data.success) {
      row.querySelector('.js-cart-qty').value = quantity;
      row.querySelector('.js-item-subtotal').textContent = formatINR(result.data.item_subtotal);
      var subtotal  = document.getElementById('cartSubtotal');
      var tax       = document.getElementById('cartTax');
      var total     = document.getElementById('cartTotal');
      var itemCount = document.getElementById('cartItemCount');
      if (subtotal)  { subtotal.textContent  = formatINR(result.data.cart_total); }
      if (tax && typeof result.data.tax_total === 'number') { tax.textContent = formatINR(result.data.tax_total); }
      if (total)     { total.textContent     = formatINR(typeof result.data.grand_total === 'number' ? result.data.grand_total : result.data.cart_total); }
      if (itemCount) { itemCount.textContent = result.data.cart_count; }
      updateCartBadge(result.data.cart_count);
    } else {
      showToast(result.data.message || 'Unable to update quantity', 'error');
    }
  })
  .catch(function () {
    showToast('Error updating cart', 'error');
  })
  .finally(function () {
    row.classList.remove('is-updating');
  });
}

function removeCartItem(productId, row) {
  row.style.opacity = '0.45';
  fetch('/api/cart/remove', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (document.querySelector('meta[name=csrf-token]') || {}).content || '' },
    body: JSON.stringify({ product_id: productId })
  })
  .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, data: d }; }); })
  .then(function (result) {
    if (result.ok && result.data.success) {
      if (row.parentNode) { row.parentNode.removeChild(row); }
      updateCartBadge(result.data.cart_count);
      var subtotal  = document.getElementById('cartSubtotal');
      var tax       = document.getElementById('cartTax');
      var total     = document.getElementById('cartTotal');
      var itemCount = document.getElementById('cartItemCount');
      if (subtotal)  { subtotal.textContent  = formatINR(result.data.cart_total); }
      if (tax && typeof result.data.tax_total === 'number') { tax.textContent = formatINR(result.data.tax_total); }
      if (total)     { total.textContent     = formatINR(typeof result.data.grand_total === 'number' ? result.data.grand_total : result.data.cart_total); }
      if (itemCount) { itemCount.textContent = result.data.cart_count; }
      showToast('Item removed from cart', 'success');
      if (result.data.cart_count === 0) {
        window.location.reload();
      }
    } else {
      row.style.opacity = '1';
      showToast(result.data.message || 'Could not remove item', 'error');
    }
  })
  .catch(function () {
    row.style.opacity = '1';
    showToast('Error removing item', 'error');
  });
}

/* ================================================================
   PRODUCT DETAIL — quantity selector · tabs · image lightbox
   ================================================================ */
function initProductDetailQty() {
  var qtyInput = document.getElementById('detailQtyInput');
  var decBtn   = document.getElementById('detailQtyDec');
  var incBtn   = document.getElementById('detailQtyInc');
  if (!qtyInput || !decBtn || !incBtn) { return; }

  var maxStock = parseInt(qtyInput.dataset.maxStock || '1', 10);

  function clampQty(val) {
    var n = parseInt(val, 10);
    if (isNaN(n) || n < 1) { n = 1; }
    if (n > maxStock) {
      n = maxStock;
      showToast('Maximum available stock is ' + maxStock, 'error');
    }
    qtyInput.value = n;
    var buyQty = document.getElementById('buyNowQty');
    if (buyQty) { buyQty.value = n; }
  }

  decBtn.addEventListener('click', function () { clampQty(parseInt(qtyInput.value, 10) - 1); });
  incBtn.addEventListener('click', function () { clampQty(parseInt(qtyInput.value, 10) + 1); });
  qtyInput.addEventListener('change', function () { clampQty(qtyInput.value); });

  var buyQtyInit = document.getElementById('buyNowQty');
  if (buyQtyInit) { buyQtyInit.value = qtyInput.value; }
}

function initProductTabs() {
  var tabButtons = document.querySelectorAll('.js-pd-tab');
  if (!tabButtons.length) { return; }

  tabButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var targetId = btn.dataset.tab;
      tabButtons.forEach(function (b) {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      document.querySelectorAll('.pd-tab-panel').forEach(function (panel) {
        panel.classList.remove('active');
      });
      btn.classList.add('active');
      btn.setAttribute('aria-selected', 'true');
      var target = document.getElementById(targetId);
      if (target) { target.classList.add('active'); }
    });
  });
}

function initProductLightbox() {
  var trigger = document.getElementById('pdLightboxTrigger');
  var modal   = document.getElementById('pdLightbox');
  var close   = document.getElementById('pdLightboxClose');
  if (!trigger || !modal) { return; }

  var openModal = function () {
    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
  };
  var closeModal = function () {
    modal.classList.remove('open');
    document.body.style.overflow = '';
  };

  trigger.addEventListener('click', openModal);
  if (close) { close.addEventListener('click', closeModal); }
  modal.addEventListener('click', function (e) {
    if (e.target === modal) { closeModal(); }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && modal.classList.contains('open')) { closeModal(); }
  });
}

/* ================================================================
   PASSWORD VISIBILITY TOGGLE & STRENGTH METER
   ================================================================ */
function initPasswordToggles() {
  document.querySelectorAll('.js-toggle-pass').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var target = document.getElementById(btn.dataset.target);
      if (!target) { return; }
      var isHidden = target.type === 'password';
      target.type = isHidden ? 'text' : 'password';
      btn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
      btn.classList.toggle('is-visible', isHidden);
    });
  });
}

function initPasswordStrength() {
  var passInput = document.getElementById('regPass');
  var bar = document.getElementById('passStrengthBar');
  var label = document.getElementById('passStrengthLabel');
  if (!passInput || !bar || !label) return;

  function update() {
    var v = passInput.value;
    var score = [v.length >= 8 && v.length <= 128, /[A-Z]/.test(v), /[a-z]/.test(v), /[0-9]/.test(v), /[^A-Za-z0-9]/.test(v)].filter(Boolean).length;
    bar.className = 'pass-strength-fill';
    if (!v) { bar.style.width = '0%'; label.textContent = ''; return; }
    if (score <= 2) { bar.style.width = '25%'; bar.classList.add('strength-weak'); label.textContent = 'Weak'; }
    else if (score === 3) { bar.style.width = '50%'; bar.classList.add('strength-fair'); label.textContent = 'Fair'; }
    else if (score === 4) { bar.style.width = '75%'; bar.classList.add('strength-good'); label.textContent = 'Good'; }
    else { bar.style.width = '100%'; bar.classList.add('strength-strong'); label.textContent = 'Strong'; }
  }
  passInput.addEventListener('input', update);
  update();
}

/* ================================================================
   CONTACT INQUIRY FORM (Frontend-only email composer & feedback)
   ================================================================ */
function initContactInquiryForm() {
  var form = document.getElementById('contactInquiryForm');
  if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var errBox = document.getElementById('contactFormError');
    var okBox = document.getElementById('contactFormSuccess');
    if (errBox) errBox.style.display = 'none';
    if (okBox) okBox.style.display = 'none';
    var payload = {
      cname: (form.querySelector('[name="cname"]').value || '').trim(),
      cemail: (form.querySelector('[name="cemail"]').value || '').trim(),
      ctopic: (form.querySelector('[name="ctopic"]').value || '').trim(),
      cmessage: (form.querySelector('[name="cmessage"]').value || '').trim()
    };
    var token = (document.querySelector('meta[name="csrf-token"]') || {}).content || '';
    fetch('/contact', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token }, body: JSON.stringify(payload) })
      .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
      .then(function (result) {
        if (!result.ok || !result.data.success) throw new Error(result.data.message || 'Unable to send message.');
        if (okBox) { okBox.textContent = result.data.message; okBox.style.display = 'flex'; }
        showToast('Message sent successfully.', 'success');
        form.reset();
      })
      .catch(function (err) { if (errBox) { errBox.textContent = err.message || 'Please try again.'; errBox.style.display = 'flex'; } });
  });
}

/* ================================================================
   FORM VALIDATIONS — register & checkout
   ================================================================ */
function initFormValidations() {
  /* Register */
  var regForm = document.getElementById('registerForm');
  if (regForm) {
    regForm.addEventListener('submit', function (e) {
      var phone   = regForm.querySelector('input[name="phone"]').value.trim();
      var pass    = regForm.querySelector('input[name="password"]').value;
      var confirm = regForm.querySelector('input[name="confirm_password"]').value;
      var errBox  = document.getElementById('regClientError');

      function showErr(msg) {
        e.preventDefault();
        if (errBox) { errBox.textContent = msg; errBox.style.display = 'flex'; }
      }

      if (!/^[0-9]{10}$/.test(phone)) {
        showErr('Please enter a valid 10-digit mobile number.'); return;
      }
      if (pass.length < 8 || pass.length > 128) {
        showErr('Password must be 8–128 characters long.'); return;
      }
      if (!/[A-Z]/.test(pass) || !/[a-z]/.test(pass) || !/[0-9]/.test(pass) || !/[^A-Za-z0-9]/.test(pass)) {
        showErr('Password must include uppercase, lowercase, a number and a special character.'); return;
      }
      if (pass !== confirm) {
        showErr('Passwords do not match.'); return;
      }
    });
  }

  /* Checkout */
  var checkoutForm = document.getElementById('checkoutForm');
  if (checkoutForm) {
    checkoutForm.addEventListener('submit', function (e) {
      var phone  = checkoutForm.querySelector('input[name="phone"]').value.trim();
      var pin    = checkoutForm.querySelector('input[name="pincode"]').value.trim();
      var errBox = document.getElementById('checkoutClientError');

      function showErr(msg) {
        e.preventDefault();
        if (errBox) { errBox.textContent = msg; errBox.style.display = 'flex'; }
      }

      if (!/^[0-9]{10}$/.test(phone)) {
        showErr('Please enter a valid 10-digit phone number.'); return;
      }
      if (!/^[0-9]{6}$/.test(pin)) {
        showErr('Please enter a valid 6-digit PIN code.'); return;
      }
    });

    /* Saved address autofill */
    var addrSelect = document.getElementById('savedAddressSelect');
    if (addrSelect) {
      addrSelect.addEventListener('change', function () {
        var opt = addrSelect.options[addrSelect.selectedIndex];
        if (!addrSelect.value) { return; }
        var map = {
          shipName:    'recipient',
          shipPhone:   'phone',
          shipAddress: 'address',
          shipCity:    'city',
          shipState:   'state',
          shipPin:     'pincode'
        };
        Object.keys(map).forEach(function (id) {
          var el = document.getElementById(id);
          if (el) { el.value = opt.dataset[map[id]] || ''; }
        });
      });
    }
  }
}


function initWishlistButtons() {
  document.querySelectorAll('.js-wishlist-toggle').forEach(function (button) {
    button.addEventListener('click', function (event) {
      event.preventDefault(); event.stopPropagation();
      var token = (document.querySelector('meta[name="csrf-token"]') || {}).content || '';
      fetch('/api/wishlist/toggle', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token }, body: JSON.stringify({ product_id: Number(button.dataset.productId) }) })
        .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
        .then(function (result) {
          if (!result.ok || !result.data.success) throw new Error(result.data.message || 'Unable to update wishlist.');
          var card = button.closest('[data-wishlist-card]');
          if (card && !result.data.saved) card.remove();
          button.classList.toggle('saved', !!result.data.saved);
          showToast(result.data.message, 'success');
        }).catch(function (err) { showToast(err.message || 'Please sign in to use your wishlist.', 'error'); });
    });
  });
}
