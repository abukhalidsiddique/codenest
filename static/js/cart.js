(function () {
    const drawer = document.querySelector('[data-cart-drawer]');
    const toggleButtons = Array.from(document.querySelectorAll('[data-cart-toggle]'));
    const closeButtons = Array.from(document.querySelectorAll('[data-cart-close]'));
    const itemsRoot = document.querySelector('[data-cart-items]');
    const countBadges = Array.from(document.querySelectorAll('[data-cart-count]'));
    const totalNode = document.querySelector('[data-cart-total]');

    const endpoints = {
        items: '/store/cart/items/',
        add: '/store/cart/add/',
        update: '/store/cart/update/',
        remove: '/store/cart/remove/',
    };

    const state = {
        items: [],
        count: 0,
        total: 0,
    };

    const formatMoney = (value) => `$${Number(value || 0).toFixed(2)}`;

    const getCookie = (name) => {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        if (parts.length === 2) {
            return parts.pop().split(';').shift();
        }
        return '';
    };

    const sendPost = async (url, payload) => {
        const formData = new URLSearchParams(payload);
        const response = await fetch(url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: formData.toString(),
        });
        return response.json();
    };

    const closeDrawer = () => {
        drawer?.classList.remove('is-open');
    };

    const openDrawer = () => {
        drawer?.classList.add('is-open');
    };

    const updateState = (payload) => {
        state.items = payload.items || [];
        state.count = payload.count || 0;
        state.total = payload.total || 0;

        countBadges.forEach((node) => {
            node.textContent = String(state.count);
        });

        if (totalNode) {
            totalNode.textContent = formatMoney(state.total);
        }
    };

    const renderItems = () => {
        if (!itemsRoot) {
            return;
        }

        if (!state.items.length) {
            itemsRoot.innerHTML = '<p class="cart-drawer__empty">Your cart is empty.</p>';
            return;
        }

        const html = state.items
            .map((item) => {
                const qtyControls = item.editable_quantity
                    ? `<div class="cart-drawer__qty">
                            <button type="button" data-cart-dec data-type="${item.type}" data-id="${item.id}">-</button>
                            <span>${item.quantity}</span>
                            <button type="button" data-cart-inc data-type="${item.type}" data-id="${item.id}">+</button>
                       </div>`
                    : `<span>Qty: ${item.quantity}</span>`;

                return `<article class="cart-drawer__item">
                    <p class="cart-drawer__name">${item.name}</p>
                    <p class="cart-drawer__meta">${item.meta || ''}</p>
                    <div class="cart-drawer__line">
                        ${qtyControls}
                        <strong>${formatMoney(item.line_total)}</strong>
                    </div>
                    <button type="button" class="cart-drawer__remove" data-cart-remove data-type="${item.type}" data-id="${item.id}">Remove</button>
                </article>`;
            })
            .join('');

        itemsRoot.innerHTML = html;
    };

    const refresh = async () => {
        const response = await fetch(endpoints.items, {
            credentials: 'same-origin',
        });
        const payload = await response.json();
        updateState(payload);
        renderItems();
    };

    const addItem = async (itemType, itemId, quantity) => {
        const payload = await sendPost(endpoints.add, {
            type: itemType,
            id: itemId,
            quantity: String(quantity || 1),
        });

        if (payload.ok === false) {
            return;
        }

        updateState(payload);
        renderItems();
    };

    const updateQty = async (itemType, itemId, quantity) => {
        const payload = await sendPost(endpoints.update, {
            type: itemType,
            id: itemId,
            quantity: String(quantity),
        });

        if (payload.ok === false) {
            return;
        }

        updateState(payload);
        renderItems();
    };

    const removeItem = async (itemType, itemId) => {
        const payload = await sendPost(endpoints.remove, {
            type: itemType,
            id: itemId,
        });

        if (payload.ok === false) {
            return;
        }

        updateState(payload);
        renderItems();
    };

    toggleButtons.forEach((button) => {
        button.addEventListener('click', openDrawer);
    });

    closeButtons.forEach((button) => {
        button.addEventListener('click', closeDrawer);
    });

    document.addEventListener('click', (event) => {
        const target = event.target;
        if (!(target instanceof Element)) {
            return;
        }

        const addButton = target.closest('[data-add-cart]');
        if (addButton) {
            const itemType = addButton.getAttribute('data-item-type');
            const itemId = addButton.getAttribute('data-item-id');
            const qty = Number(addButton.getAttribute('data-quantity') || '1');
            if (itemType && itemId) {
                addItem(itemType, itemId, qty).then(openDrawer);
            }
            return;
        }

        const removeButton = target.closest('[data-cart-remove]');
        if (removeButton) {
            const itemType = removeButton.getAttribute('data-type');
            const itemId = removeButton.getAttribute('data-id');
            if (itemType && itemId) {
                removeItem(itemType, itemId);
            }
            return;
        }

        const incButton = target.closest('[data-cart-inc]');
        if (incButton) {
            const itemType = incButton.getAttribute('data-type');
            const itemId = incButton.getAttribute('data-id');
            const current = incButton.parentElement?.querySelector('span')?.textContent || '1';
            updateQty(itemType, itemId, Number(current) + 1);
            return;
        }

        const decButton = target.closest('[data-cart-dec]');
        if (decButton) {
            const itemType = decButton.getAttribute('data-type');
            const itemId = decButton.getAttribute('data-id');
            const current = decButton.parentElement?.querySelector('span')?.textContent || '1';
            updateQty(itemType, itemId, Number(current) - 1);
        }
    });

    refresh();
})();
