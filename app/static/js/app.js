/**
 * FixFlow — Client-side JavaScript
 * Sidebar toggle, modals, flash messages, search, KPI animations
 */

document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initModals();
    initFlashMessages();
    initKPICounters();
    initSearch();
    initCart();
});

/* ═══════════════════════════════════
   SIDEBAR
   ═══════════════════════════════════ */
function initSidebar() {
    const toggle = document.getElementById('menu-toggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');

    if (!toggle || !sidebar) return;

    toggle.addEventListener('click', () => {
        sidebar.classList.toggle('open');
        if (overlay) overlay.classList.toggle('active');
    });

    if (overlay) {
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('open');
            overlay.classList.remove('active');
        });
    }
}

/* ═══════════════════════════════════
   MODALS
   ═══════════════════════════════════ */
function initModals() {
    // Open modal buttons
    document.querySelectorAll('[data-modal]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            const modalId = btn.getAttribute('data-modal');
            const modal = document.getElementById(modalId);
            if (modal) modal.classList.add('active');
        });
    });

    // Close modal buttons
    document.querySelectorAll('.modal-close, [data-modal-close]').forEach(btn => {
        btn.addEventListener('click', () => {
            const modal = btn.closest('.modal-overlay');
            if (modal) modal.classList.remove('active');
        });
    });

    // Close on overlay click
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) overlay.classList.remove('active');
        });
    });

    // Close on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal-overlay.active').forEach(m => {
                m.classList.remove('active');
            });
        }
    });
}

/* ═══════════════════════════════════
   FLASH MESSAGES
   ═══════════════════════════════════ */
function initFlashMessages() {
    document.querySelectorAll('.flash').forEach(flash => {
        // Auto-remove after animation
        setTimeout(() => {
            flash.remove();
        }, 4000);

        // Click to dismiss
        flash.addEventListener('click', () => flash.remove());
    });
}

/* ═══════════════════════════════════
   KPI ANIMATED COUNTERS
   ═══════════════════════════════════ */
function initKPICounters() {
    const counters = document.querySelectorAll('.kpi-value[data-count]');

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    counters.forEach(counter => observer.observe(counter));
}

function animateCounter(el) {
    const target = parseInt(el.getAttribute('data-count'), 10);
    const prefix = el.getAttribute('data-prefix') || '';
    const duration = 1200;
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);

        // Ease out cubic
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.floor(eased * target);

        el.textContent = prefix + current.toLocaleString();

        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            el.textContent = prefix + target.toLocaleString();
        }
    }

    requestAnimationFrame(update);
}

/* ═══════════════════════════════════
   SEARCH / FILTER
   ═══════════════════════════════════ */
function initSearch() {
    const searchInput = document.getElementById('table-search');
    if (!searchInput) return;

    searchInput.addEventListener('input', (e) => {
        const query = e.target.value.toLowerCase();
        const rows = document.querySelectorAll('tbody tr');

        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? '' : 'none';
        });
    });
}

/* ═══════════════════════════════════
   UTILITY — Format Naira
   ═══════════════════════════════════ */
function formatNaira(amount) {
    return '₦' + Number(amount).toLocaleString('en-NG');
}

/* ═══════════════════════════════════
   THEME TOGGLER (LIGHT / DARK)
   ═══════════════════════════════════ */
function initTheme() {
    const toggle = document.getElementById('theme-toggle');
    if (!toggle) return;

    toggle.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
    });
}

/* ═══════════════════════════════════
   SHOPPING CART LOGIC (LOCAL STORAGE)
   ═══════════════════════════════════ */
function initCart() {
    updateCartBadge();
    setupCatalogButtons();
    renderCartPage();
}

function getCart() {
    try {
        return JSON.parse(localStorage.getItem('cart')) || [];
    } catch (e) {
        return [];
    }
}

function saveCart(cart) {
    localStorage.setItem('cart', JSON.stringify(cart));
    updateCartBadge();
}

function updateCartBadge() {
    const badge = document.getElementById('cart-count-badge');
    if (!badge) return;
    const cart = getCart();
    const totalQty = cart.reduce((sum, item) => sum + item.qty, 0);
    badge.textContent = totalQty;
}

function setupCatalogButtons() {
    document.querySelectorAll('.add-to-cart-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const id = btn.getAttribute('data-id');
            const name = btn.getAttribute('data-name');
            const price = parseInt(btn.getAttribute('data-price'), 10);
            
            addToCart(id, name, price);
            
            // Visual feedback
            const originalText = btn.textContent;
            btn.textContent = 'Added ✓';
            btn.classList.add('btn-success');
            btn.classList.remove('btn-primary');
            btn.disabled = true;
            
            setTimeout(() => {
                btn.textContent = originalText;
                btn.classList.remove('btn-success');
                btn.classList.add('btn-primary');
                btn.disabled = false;
            }, 800);
        });
    });
}

function addToCart(id, name, price) {
    let cart = getCart();
    const itemIndex = cart.findIndex(item => item.id === id);
    
    if (itemIndex > -1) {
        cart[itemIndex].qty += 1;
    } else {
        cart.push({ id, name, price, qty: 1 });
    }
    
    saveCart(cart);
}

function renderCartPage() {
    const tbody = document.getElementById('cart-items-tbody');
    const emptyContainer = document.getElementById('cart-container-empty');
    const activeContainer = document.getElementById('cart-container-active');
    
    if (!tbody) return; // Not on cart page
    
    const cart = getCart();
    
    if (cart.length === 0) {
        emptyContainer.style.display = 'block';
        activeContainer.style.display = 'none';
        return;
    }
    
    emptyContainer.style.display = 'none';
    activeContainer.style.display = 'block';
    tbody.innerHTML = '';
    
    let subtotal = 0;
    
    cart.forEach((item, index) => {
        const itemTotal = item.price * item.qty;
        subtotal += itemTotal;
        
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>
                <div class="client-name">${item.name}</div>
            </td>
            <td style="text-align: center; white-space: nowrap;">
                <button class="cart-qty-btn decrease-qty-btn" data-index="${index}">&minus;</button>
                <span style="display: inline-block; width: 30px; text-align: center; font-weight: 600; font-variant-numeric: tabular-nums;">${item.qty}</span>
                <button class="cart-qty-btn increase-qty-btn" data-index="${index}">&plus;</button>
            </td>
            <td>₦${item.price.toLocaleString()}</td>
            <td class="font-semibold">₦${itemTotal.toLocaleString()}</td>
            <td>
                <button class="btn btn-ghost btn-sm remove-cart-item-btn" data-index="${index}" style="color: var(--accent-danger); border-color: transparent; padding: 4px 8px;">&times;</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    document.getElementById('cart-total-price').textContent = '₦' + subtotal.toLocaleString();
    
    // Wire up quantity adjustments
    tbody.querySelectorAll('.decrease-qty-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const index = parseInt(btn.getAttribute('data-index'), 10);
            updateCartItemQty(index, -1);
        });
    });
    
    tbody.querySelectorAll('.increase-qty-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const index = parseInt(btn.getAttribute('data-index'), 10);
            updateCartItemQty(index, 1);
        });
    });
    
    tbody.querySelectorAll('.remove-cart-item-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const index = parseInt(btn.getAttribute('data-index'), 10);
            removeCartItem(index);
        });
    });
    
    // Setup WhatsApp redirection URL
    setupWhatsAppUrl(cart, subtotal);
}

function updateCartItemQty(index, delta) {
    let cart = getCart();
    if (cart[index]) {
        cart[index].qty += delta;
        if (cart[index].qty <= 0) {
            cart.splice(index, 1);
        }
        saveCart(cart);
        renderCartPage();
    }
}

function removeCartItem(index) {
    let cart = getCart();
    if (cart[index]) {
        cart.splice(index, 1);
        saveCart(cart);
        renderCartPage();
    }
}

function setupWhatsAppUrl(cart, total) {
    const btn = document.getElementById('whatsapp-checkout-btn');
    if (!btn) return;
    
    const phoneNumber = '2348012345678'; // WhatsApp business placeholder phone number
    
    let text = `Hello! I would like to place an order from FixFlow Store:\n\n`;
    cart.forEach((item, i) => {
        text += `${i + 1}. ${item.name} (Qty: ${item.qty}) - ₦${(item.price * item.qty).toLocaleString()}\n`;
    });
    text += `\n*Total Order Value:* ₦${total.toLocaleString()}\n\n`;
    text += `Please confirm parts availability and delivery details. Thanks!`;
    
    btn.href = `https://wa.me/${phoneNumber}?text=${encodeURIComponent(text)}`;
}
