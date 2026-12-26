(() => {
    const form = document.getElementById("product-picker");
    const search = document.getElementById("itemSearch");
    const body = document.getElementById("picker-rows");
    const selected = new Map();
    const previous = document.getElementById("picker-previous");
    const next = document.getElementById("picker-next");
    const pageLabel = document.getElementById("picker-page");
    const summary = document.getElementById("picker-selection");
    const message = document.getElementById("picker-message");
    let page = 1;
    let controller;
    let timer;

    function updateSelection() {
        summary.replaceChildren();
        selected.forEach((item, id) => {
            const chip = document.createElement("span");
            chip.className = "picker-chip";
            chip.textContent = `${item.name}: ${item.quantity} `;
            const remove = document.createElement("button");
            remove.type = "button";
            remove.textContent = "×";
            remove.setAttribute("aria-label", `${uiText("Убрать")} ${item.name}`);
            remove.addEventListener("click", () => {
                selected.delete(id);
                const input = body.querySelector(`[data-product-id="${id}"]`);
                if (input) input.value = "";
                updateSelection();
            });
            chip.append(remove);
            summary.append(chip);
        });
        document.getElementById("picker-count").textContent = selected.size;
    }

    function renderRows(items) {
        body.replaceChildren();
        items.forEach(item => {
            const row = document.createElement("tr");
            [item.name, item.price, item.unit, item.category].forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value ?? "";
                row.append(cell);
            });
            const cell = document.createElement("td");
            const input = document.createElement("input");
            input.type = "number";
            input.min = "0.01";
            input.step = "0.01";
            input.placeholder = uiText("Количество");
            input.dataset.productId = item.id;
            input.setAttribute("aria-label", `${uiText("Количество")} ${item.name}`);
            input.value = selected.get(item.id)?.quantity || "";
            input.addEventListener("input", () => {
                if (input.value && Number(input.value) > 0) {
                    selected.set(item.id, { name: item.name, quantity: input.value });
                } else {
                    selected.delete(item.id);
                }
                updateSelection();
            });
            cell.append(input);
            row.append(cell);
            body.append(row);
        });
    }

    async function loadProducts() {
        controller?.abort();
        controller = new AbortController();
        message.textContent = uiText("Загрузка товаров…");
        previous.disabled = next.disabled = true;
        try {
            const url = new URL(form.dataset.searchUrl, window.location.origin);
            url.searchParams.set("q", search.value.trim());
            url.searchParams.set("page", String(page));
            const response = await fetch(url, { signal: controller.signal });
            if (!response.ok) throw new Error("request failed");
            const data = await response.json();
            renderRows(data.items);
            message.textContent = data.items.length ? "" : uiText("Товары не найдены");
            pageLabel.textContent = `${uiText("Страница")} ${page}`;
            previous.disabled = page === 1;
            next.disabled = !data.has_next;
        } catch (error) {
            if (error.name !== "AbortError") message.textContent = uiText("Не удалось загрузить товары. Обновите страницу.");
        }
    }

    search.addEventListener("input", () => {
        clearTimeout(timer);
        controller?.abort();
        page = 1;
        timer = setTimeout(loadProducts, 250);
    });
    previous.addEventListener("click", () => { if (page > 1) { page--; loadProducts(); } });
    next.addEventListener("click", () => { page++; loadProducts(); });
    form.addEventListener("submit", () => {
        const fields = document.getElementById("picker-fields");
        fields.replaceChildren();
        selected.forEach((item, id) => {
            const field = document.createElement("input");
            field.type = "hidden";
            field.name = `qty_${id}`;
            field.value = item.quantity;
            fields.append(field);
        });
    });
    loadProducts();
})();
