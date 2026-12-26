(() => {
    const widget = document.querySelector(".ai-widget");
    if (!widget) return;
    const toggle = widget.querySelector(".ai-toggle");
    const panel = widget.querySelector(".ai-panel");
    const close = widget.querySelector(".ai-close");
    const form = widget.querySelector(".ai-input-form");
    const input = widget.querySelector(".ai-input");
    const messages = widget.querySelector(".ai-messages");
    const status = widget.querySelector(".ai-status");
    const kk = widget.dataset.language === "kk";
    const t = kk ? {
        hello: "Сәлеметсіз бе! Қандай өнім іздеп жүрсіз?",
        wait: "Жауап дайындалуда…",
        error: "Кеңесші қазір қолжетімсіз. Кейінірек қайталап көріңіз.",
        limit: "Сұрау санының шегі жетті. Кейінірек қайталаңыз.",
        add: "Себетке қосу", qty: "Саны", open: "Каталогта ашу"
    } : {
        hello: "Здравствуйте! Какой товар вы ищете?",
        wait: "Готовлю ответ…",
        error: "Консультант сейчас недоступен. Попробуйте позже.",
        limit: "Лимит запросов исчерпан. Попробуйте позже.",
        add: "В корзину", qty: "Количество", open: "Открыть в каталоге"
    };
    const history = [];
    let busy = false;

    function show(open) {
        panel.hidden = !open;
        toggle.setAttribute("aria-expanded", String(open));
        if (open) input.focus();
        else toggle.focus();
    }
    function addMessage(role, text) {
        const node = document.createElement("div");
        node.className = "ai-message " + role;
        node.textContent = text;
        messages.append(node);
        messages.scrollTop = messages.scrollHeight;
    }
    function addProduct(product) {
        const card = document.createElement("div");
        card.className = "ai-card";
        const link = document.createElement("a");
        link.href = product.url;
        link.textContent = product.name;
        link.title = t.open;
        const price = document.createElement("div");
        const number = new Intl.NumberFormat(kk ? "kk-KZ" : "ru-KZ", {
            maximumFractionDigits: 2
        }).format(product.price);
        price.textContent = number + " ₸ / " + product.unit;
        const cartForm = document.createElement("form");
        cartForm.method = "post";
        cartForm.action = widget.dataset.cartUrl;
        const id = document.createElement("input");
        id.type = "hidden";
        id.name = "product_id";
        id.value = product.id;
        const quantity = document.createElement("input");
        quantity.type = "number";
        quantity.name = "quantity";
        quantity.value = "1";
        quantity.min = "0.01";
        quantity.step = "0.01";
        quantity.required = true;
        quantity.setAttribute("aria-label", t.qty);
        const submit = document.createElement("button");
        submit.type = "submit";
        submit.textContent = t.add;
        cartForm.append(id, quantity, submit);
        card.append(link, price, cartForm);
        messages.append(card);
    }
    toggle.addEventListener("click", () => show(panel.hidden));
    close.addEventListener("click", () => show(false));
    widget.addEventListener("keydown", event => {
        if (event.key === "Escape" && !panel.hidden) show(false);
    });
    addMessage("assistant", t.hello);
    form.addEventListener("submit", async event => {
        event.preventDefault();
        const content = input.value.trim();
        if (!content || busy) return;
        busy = true;
        input.value = "";
        input.disabled = true;
        form.querySelector("button").disabled = true;
        addMessage("user", content);
        history.push({ role: "user", content });
        status.textContent = t.wait;
        try {
            const response = await fetch(widget.dataset.endpoint, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ messages: history.slice(-9) })
            });
            if (!response.ok) {
                history.pop();
                status.textContent = response.status === 429 ? t.limit : t.error;
                return;
            }
            const data = await response.json();
            addMessage("assistant", data.answer);
            history.push({ role: "assistant", content: data.answer.slice(0, 1600) });
            (data.products || []).forEach(addProduct);
            status.textContent = "";
            messages.scrollTop = messages.scrollHeight;
        } catch (_) {
            history.pop();
            status.textContent = t.error;
        } finally {
            busy = false;
            input.disabled = false;
            form.querySelector("button").disabled = false;
            if (!panel.hidden) input.focus();
        }
    });
})();
