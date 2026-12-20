/**
 * CLAY CART — Frontend Interactions & Cart Management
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
});

/* ================================================================
   NAVBAR — mobile menu · search drawer · account dropdown · suggestions
   ================================================================ */
function initNavbar() {
  var mobileBtn    = document.getElementById('mobileMenuBtn');
  var navLinks     = document.getElementById('navLinks');
  var searchBtn    = document.getElementById('searchToggleBtn');
  var searchDrawer = document.getElementById('searchDrawer');
  var accountBtn   = document.getElementById('accountDropdownBtn');
  var accountMenu  = document.getElementById('accountMenu');

  /* ── Mobile nav ── */
  if (mobileBtn && navLinks) {
    mobileBtn.addEventListener('click', function () {
      navLinks.classList.toggle('open');
    });
    document.addEventListener('click', function (e) {
      if (!navLinks.contains(e.target) && !mobileBtn.contains(e.target)) {
        navLinks.classList.remove('open');
      }
    });
  }

  /* ── Search drawer ── */
  if (searchBtn && searchDrawer) {
    searchBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var opening = !searchDrawer.classList.contains('open');
      if (accountMenu) { accountMenu.classList.remove('open'); }
      searchDrawer.classList.toggle('open');
      if (opening) {
        var inp = searchDrawer.querySelector('input');
        if (inp) { inp.focus(); }
      }
    });

    document.addEventListener('click', function (e) {
      if (!searchDrawer.contains(e.target) && !searchBtn.contains(e.target)) {
        searchDrawer.classList.remove('open');
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        searchDrawer.classList.remove('open');
        if (accountMenu) { accountMenu.classList.remove('open'); }
      }
    });

    /* ── Live suggestions ── */
    var searchInput = searchDrawer.querySelector('input[name="q"]');
    if (searchInput) {
      var suggestBox = document.createElement('div');
      suggestBox.id = 'searchSuggestBox';
      suggestBox.style.cssText = [
        'position:absolute',
        'z-index:200',
        'background:#fff',
        'border:1px solid var(--color-border)',
        'border-radius:var(--radius-md)',
        'box-shadow:var(--shadow-md)',
        'width:calc(100% - 48px)',
        'max-width:632px',
        'left:50%',
        'transform:translateX(-50%)',
        'display:none',
        'overflow:hidden',
        'top:100%',
        'margin-top:4px'
      ].join(';');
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
          return '<div class="sg-item" style="padding:10px 18px;cursor:pointer;font-size:0.9rem;' +
                 'border-bottom:1px solid var(--color-border);">' + s + '</div>';
        }).join('');

        suggestBox.style.display = 'block';

        var items = suggestBox.querySelectorAll('.sg-item');
        items.forEach(function (item) {
          item.addEventListener('mouseover', function () {
            item.style.background = 'var(--color-secondary)';
          });
          item.addEventListener('mouseout', function () {
            item.style.background = '';
          });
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
      if (searchDrawer) { searchDrawer.classList.remove('open'); }
      accountMenu.classList.toggle('open');
    });

    document.addEventListener('click', function (e) {
      if (!accountMenu.contains(e.target) && !accountBtn.contains(e.target)) {
        accountMenu.classList.remove('open');
      }
    });
  }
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
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(function () {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.25s ease';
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
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: productId, quantity: quantity })
      })
      .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
      .then(function (result) {
        if (result.ok && result.data.success) {
          updateCartBadge(result.data.cart_count);
          showToast(result.data.message || 'Added to cart', 'success');
        } else {
          showToast(result.data.message || 'Could not add item', 'error');
        }
      })
      .catch(function () {
        showToast('Network error — please try again', 'error');
      })
      .finally(function () {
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
      var row2      = e.target.closest('.cart-item');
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
  fetch('/api/cart/update', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: productId, quantity: quantity })
  })
  .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, data: d }; }); })
  .then(function (result) {
    if (result.ok && result.data.success) {
      row.querySelector('.js-cart-qty').value = quantity;
      row.querySelector('.js-item-subtotal').textContent = formatINR(result.data.item_subtotal);
      var subtotal = document.getElementById('cartSubtotal');
      var total    = document.getElementById('cartTotal');
      if (subtotal) { subtotal.textContent = formatINR(result.data.cart_total); }
      if (total)    { total.textContent    = formatINR(result.data.cart_total); }
      updateCartBadge(result.data.cart_count);
    } else {
      showToast(result.data.message || 'Unable to update quantity', 'error');
    }
  })
  .catch(function () {
    showToast('Error updating cart', 'error');
  });
}

function removeCartItem(productId, row) {
  fetch('/api/cart/remove', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: productId })
  })
  .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, data: d }; }); })
  .then(function (result) {
    if (result.ok && result.data.success) {
      if (row.parentNode) { row.parentNode.removeChild(row); }
      updateCartBadge(result.data.cart_count);
      var subtotal = document.getElementById('cartSubtotal');
      var total    = document.getElementById('cartTotal');
      if (subtotal) { subtotal.textContent = formatINR(result.data.cart_total); }
      if (total)    { total.textContent    = formatINR(result.data.cart_total); }
      showToast('Item removed from cart', 'success');
      if (result.data.cart_count === 0) {
        window.location.reload();
      }
    } else {
      showToast(result.data.message || 'Could not remove item', 'error');
    }
  })
  .catch(function () {
    showToast('Error removing item', 'error');
  });
}

/* ================================================================
   PRODUCT DETAIL — quantity selector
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
    /* sync buy-now hidden field */
    var buyQty = document.getElementById('buyNowQty');
    if (buyQty) { buyQty.value = n; }
  }

  decBtn.addEventListener('click', function () { clampQty(parseInt(qtyInput.value, 10) - 1); });
  incBtn.addEventListener('click', function () { clampQty(parseInt(qtyInput.value, 10) + 1); });
  qtyInput.addEventListener('change', function () { clampQty(qtyInput.value); });

  /* initial sync */
  var buyQtyInit = document.getElementById('buyNowQty');
  if (buyQtyInit) { buyQtyInit.value = qtyInput.value; }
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
        if (errBox) { errBox.textContent = msg; errBox.style.display = 'block'; }
      }

      if (!/^[0-9]{10}$/.test(phone)) {
        showErr('Please enter a valid 10-digit mobile number.'); return;
      }
      if (pass.length < 6) {
        showErr('Password must be at least 6 characters.'); return;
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
        if (errBox) { errBox.textContent = msg; errBox.style.display = 'block'; }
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
