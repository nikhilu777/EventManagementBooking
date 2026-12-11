(function () {
  "use strict";

  const state = {
    token: sessionStorage.getItem("gather_access_token"),
    user: JSON.parse(sessionStorage.getItem("gather_user") || "null"),
    events: [],
    editingEventId: null,
  };

  const panels = ["events", "auth", "bookings", "admin"];
  const $ = (selector) => document.querySelector(selector);

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
  }

  function showNotice(message, type = "success") {
    const notice = $("#notice");
    notice.className = `alert alert-${type}`;
    notice.textContent = message;
    notice.classList.remove("hidden");
    window.scrollTo({ top: 0, behavior: "smooth" });
    window.setTimeout(() => notice.classList.add("hidden"), 5000);
  }

  function showView(name) {
    panels.forEach((panel) => {
      $(`#${panel}-panel`).classList.toggle("hidden", panel !== name);
    });
    if (name === "bookings") loadBookings();
    if (name === "events") loadEvents();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function updateNavigation() {
    const loggedIn = Boolean(state.token && state.user);
    $("#bookings-nav").classList.toggle("hidden", !loggedIn);
    $("#admin-nav").classList.toggle("hidden", !loggedIn || state.user.role !== "admin");
    $("#logout-button").classList.toggle("hidden", !loggedIn);
    $("#account-button").classList.toggle("hidden", loggedIn);
  }

  function clearSession() {
    state.token = null;
    state.user = null;
    sessionStorage.removeItem("gather_access_token");
    sessionStorage.removeItem("gather_user");
    updateNavigation();
  }

  async function api(path, options = {}) {
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    if (state.token) headers.Authorization = `Bearer ${state.token}`;
    const response = await fetch(path, { ...options, headers });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      if (response.status === 401 && state.token) clearSession();
      throw new Error(payload.message || payload.msg || "Something went wrong. Please try again.");
    }
    return payload;
  }

  function formatDate(dateValue, options = {}) {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
      ...options,
    }).format(new Date(dateValue));
  }

  function formatMoney(value) {
    return new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" }).format(value);
  }

  function renderEvent(event) {
    const starts = new Date(event.starts_at);
    const started = starts.getTime() <= Date.now();
    const soldOut = event.seats_available < 1;
    const dateParts = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" }).formatToParts(starts);
    const month = dateParts.find((part) => part.type === "month")?.value || "";
    const day = dateParts.find((part) => part.type === "day")?.value || "";
    const status = soldOut ? "Sold out" : started ? "Event started" : `${event.seats_available} seats left`;
    const bookLabel = soldOut ? "Sold out" : started ? "Started" : "Book tickets";

    return `
      <div class="col-12 col-md-6 col-xl-4">
        <article class="event-card">
          <div class="event-art" data-category="${escapeHtml(event.category)}">
            <div class="event-date"><strong>${escapeHtml(day)}</strong><small>${escapeHtml(month)}</small></div>
            <span class="category-pill">${escapeHtml(event.category)}</span>
          </div>
          <div class="event-card-body">
            <h3>${escapeHtml(event.name)}</h3>
            <p class="event-meta mb-1">${escapeHtml(event.venue)}</p>
            <p class="event-meta">${escapeHtml(formatDate(event.starts_at))}</p>
            <div class="event-footer">
              <span class="event-price">${formatMoney(event.ticket_price)}<small>per ticket · ${escapeHtml(status)}</small></span>
              <button class="btn btn-dark btn-sm" data-book="${event.id}" ${soldOut || started ? "disabled" : ""}>${bookLabel}</button>
            </div>
            ${state.user?.role === "admin" ? `
              <div class="admin-actions">
                <button class="btn btn-outline-secondary btn-sm" data-edit="${event.id}">Edit</button>
                <button class="btn btn-outline-secondary btn-sm" data-add-seats="${event.id}">Add seats</button>
                <button class="btn btn-outline-danger btn-sm" data-delete="${event.id}">Delete</button>
              </div>` : ""}
          </div>
        </article>
      </div>`;
  }

  function searchParameters() {
    const form = $("#search-form");
    const params = new URLSearchParams();
    ["name", "venue", "category", "min_price", "max_price"].forEach((name) => {
      const value = form.elements[name].value.trim();
      if (value) params.set(name, value);
    });
    const from = form.elements.date_from.value;
    const to = form.elements.date_to.value;
    if (from) params.set("date_from", `${from}T00:00:00`);
    if (to) params.set("date_to", `${to}T23:59:59`);
    return params.toString();
  }

  async function loadEvents() {
    const grid = $("#events-grid");
    grid.innerHTML = '<div class="col-12"><p class="muted-copy">Finding good things to do…</p></div>';
    try {
      const query = searchParameters();
      const payload = await api(`/api/events/search${query ? `?${query}` : ""}`);
      state.events = payload.events;
      grid.innerHTML = state.events.map(renderEvent).join("");
      $("#event-count").textContent = `${state.events.length} ${state.events.length === 1 ? "event" : "events"}`;
      $("#events-empty").classList.toggle("hidden", state.events.length > 0);
    } catch (error) {
      grid.innerHTML = "";
      $("#events-empty").classList.remove("hidden");
      showNotice(error.message, "danger");
    }
  }

  async function loadBookings() {
    const list = $("#bookings-list");
    list.innerHTML = '<div class="col-12"><p class="muted-copy">Loading your bookings…</p></div>';
    try {
      const payload = await api("/api/bookings/me");
      if (!payload.bookings.length) {
        list.innerHTML = "";
        $("#bookings-empty").classList.remove("hidden");
        return;
      }
      $("#bookings-empty").classList.add("hidden");
      list.innerHTML = payload.bookings.map((booking) => {
        const canCancel = booking.status === "confirmed" && new Date(booking.event.starts_at) > new Date();
        return `
          <div class="col-12 col-lg-6">
            <article class="booking-card">
              <div class="d-flex justify-content-between gap-3">
                <div>
                  <p class="eyebrow text-accent mb-2">${escapeHtml(booking.event.event_code)}</p>
                  <h3>${escapeHtml(booking.event.name)}</h3>
                  <p class="event-meta mb-1">${escapeHtml(booking.event.venue)}</p>
                  <p class="event-meta">${escapeHtml(formatDate(booking.event.starts_at))}</p>
                </div>
                <span class="booking-status ${escapeHtml(booking.status)}">${escapeHtml(booking.status)}</span>
              </div>
              <div class="event-footer">
                <span class="muted-copy">${booking.tickets} ${booking.tickets === 1 ? "ticket" : "tickets"} · ${formatMoney(booking.total_price)}</span>
                ${canCancel ? `<button class="btn btn-outline-danger btn-sm" data-cancel="${booking.id}">Cancel booking</button>` : ""}
              </div>
            </article>
          </div>`;
      }).join("");
    } catch (error) {
      list.innerHTML = "";
      showNotice(error.message, "danger");
    }
  }

  function storeSession(payload) {
    state.token = payload.access_token;
    state.user = payload.user;
    sessionStorage.setItem("gather_access_token", state.token);
    sessionStorage.setItem("gather_user", JSON.stringify(state.user));
    updateNavigation();
  }

  function eventFormPayload(form) {
    const data = Object.fromEntries(new FormData(form).entries());
    data.starts_at = new Date(data.starts_at).toISOString();
    data.ticket_price = Number(data.ticket_price);
    data.seats_available = Number(data.seats_available);
    return data;
  }

  function beginEdit(eventId) {
    const event = state.events.find((item) => item.id === Number(eventId));
    if (!event) return;
    state.editingEventId = event.id;
    const form = $("#event-form");
    form.elements.event_code.value = event.event_code;
    form.elements.name.value = event.name;
    form.elements.venue.value = event.venue;
    form.elements.category.value = event.category;
    const startsAt = new Date(event.starts_at);
    startsAt.setMinutes(startsAt.getMinutes() - startsAt.getTimezoneOffset());
    form.elements.starts_at.value = startsAt.toISOString().slice(0, 16);
    form.elements.ticket_price.value = event.ticket_price;
    form.elements.seats_available.value = event.seats_available;
    $("#event-form-title").textContent = "Edit event";
    $("#cancel-edit").classList.remove("hidden");
    showView("admin");
  }

  document.addEventListener("click", async (event) => {
    const viewButton = event.target.closest("[data-view]");
    if (viewButton) showView(viewButton.dataset.view);

    const bookButton = event.target.closest("[data-book]");
    if (bookButton) {
      if (!state.user) {
        showNotice("Log in or create an account to book tickets.", "info");
        showView("auth");
        return;
      }
      const chosenEvent = state.events.find((item) => item.id === Number(bookButton.dataset.book));
      $("#booking-event-id").value = chosenEvent.id;
      $("#booking-event-label").textContent = `${chosenEvent.name} · ${formatDate(chosenEvent.starts_at)}`;
      $("#ticket-count").max = chosenEvent.seats_available;
      $("#ticket-count").value = 1;
      bootstrap.Modal.getOrCreateInstance($("#booking-modal")).show();
    }

    const editButton = event.target.closest("[data-edit]");
    if (editButton && state.user?.role === "admin") beginEdit(editButton.dataset.edit);

    const seatButton = event.target.closest("[data-add-seats]");
    if (seatButton && state.user?.role === "admin") {
      $("#seats-event-id").value = seatButton.dataset.addSeats;
      $("#seats-count").value = "";
      bootstrap.Modal.getOrCreateInstance($("#seats-modal")).show();
    }

    const deleteButton = event.target.closest("[data-delete]");
    if (deleteButton && state.user?.role === "admin") {
      if (!window.confirm("Delete this event? Events with booking history cannot be deleted.")) return;
      try {
        await api(`/api/events/${deleteButton.dataset.delete}`, { method: "DELETE" });
        showNotice("Event deleted.");
        await loadEvents();
      } catch (error) {
        showNotice(error.message, "danger");
      }
    }

    const cancelButton = event.target.closest("[data-cancel]");
    if (cancelButton) {
      if (!window.confirm("Cancel this booking? The tickets will be returned to event inventory.")) return;
      try {
        await api(`/api/bookings/${cancelButton.dataset.cancel}/cancel`, { method: "POST" });
        showNotice("Booking cancelled and seats returned.");
        await loadBookings();
      } catch (error) {
        showNotice(error.message, "danger");
      }
    }
  });

  $("#search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    loadEvents();
  });
  $("#search-form").addEventListener("reset", () => window.setTimeout(loadEvents, 0));

  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      const payload = await api("/api/auth/login", { method: "POST", body: JSON.stringify(data) });
      storeSession(payload);
      form.reset();
      showNotice(`Welcome back, ${payload.user.name}.`);
      showView("events");
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  $("#register-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      await api("/api/auth/register", { method: "POST", body: JSON.stringify(data) });
      const login = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: data.email, password: data.password }),
      });
      storeSession(login);
      form.reset();
      showNotice("Your account is ready. Happy exploring!");
      showView("events");
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  $("#logout-button").addEventListener("click", () => {
    clearSession();
    showNotice("You have been logged out.");
    showView("events");
  });

  $("#booking-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const eventId = $("#booking-event-id").value;
    try {
      await api(`/api/events/${eventId}/book`, {
        method: "POST",
        body: JSON.stringify({ tickets: Number(form.elements.tickets.value) }),
      });
      bootstrap.Modal.getOrCreateInstance($("#booking-modal")).hide();
      showNotice("You're booked! Your tickets are in My bookings.");
      await loadEvents();
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  $("#event-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const method = state.editingEventId ? "PUT" : "POST";
    const path = state.editingEventId ? `/api/events/${state.editingEventId}` : "/api/events";
    try {
      await api(path, { method, body: JSON.stringify(eventFormPayload(form)) });
      form.reset();
      state.editingEventId = null;
      $("#event-form-title").textContent = "Add an event";
      $("#cancel-edit").classList.add("hidden");
      showNotice("Event saved.");
      showView("events");
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  $("#cancel-edit").addEventListener("click", () => {
    $("#event-form").reset();
    state.editingEventId = null;
    $("#event-form-title").textContent = "Add an event";
    $("#cancel-edit").classList.add("hidden");
  });

  $("#seats-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const amount = Number($("#seats-count").value);
    try {
      await api(`/api/events/${$("#seats-event-id").value}/add-seats`, {
        method: "POST",
        body: JSON.stringify({ seats: amount }),
      });
      bootstrap.Modal.getOrCreateInstance($("#seats-modal")).hide();
      showNotice("Seats added to the event.");
      await loadEvents();
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  updateNavigation();
  loadEvents();
})();
