(function () {
  "use strict";

  const state = {
    token: sessionStorage.getItem("gather_access_token"),
    user: JSON.parse(sessionStorage.getItem("gather_user") || "null"),
    events: [],
    adminEvents: [],
    bookings: [],
    savedEvents: new Set(
      JSON.parse(localStorage.getItem("gather_watchlist") || "[]")
    ),
    editingEventId: null,
    adminBookings: [],
  };

  const panels = ["events", "auth", "bookings", "booking-detail", "profile", "admin", "careers", "ceo"];
  const $ = (selector) => document.querySelector(selector);
  const categoryPhotos = {
    concert: JSON.parse(document.body.dataset.photosConcert),
    conference: JSON.parse(document.body.dataset.photosConference),
    sports: JSON.parse(document.body.dataset.photosSports),
    theatre: JSON.parse(document.body.dataset.photosTheatre),
  };
  const categoryIllustrations = {
    concert: `
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
        <rect x="9" y="2.5" width="6" height="12" rx="3"></rect>
        <path d="M5.5 10.5v1a6.5 6.5 0 0 0 13 0v-1M12 18v3m-3 0h6"></path>
      </svg>`,
    conference: `
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
        <path d="M8.2 14.7A7 7 0 1 1 15.8 14.7c-.9.7-1.3 1.6-1.3 2.3h-5c0-.7-.4-1.6-1.3-2.3ZM9.7 20h4.6M10.4 17h3.2"></path>
        <path d="M12 1.8v2M4.6 4.7 6 6.1m12-1.4-1.4 1.4"></path>
      </svg>`,
    sports: `
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="9"></circle>
        <path d="M12 3v18M3.3 8.5c5.8.8 11.6 6.2 13.7 12.1M6.7 4.1c5.8 1.2 10.9 6.4 13.6 12.1M4 17.5c4.3-3.1 9.5-4.1 16.3-2.8"></path>
      </svg>`,
    theatre: `
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
        <path d="M3 5.2c3.5-1.3 6.7-.8 9 1.1v12c-2.3-1.9-5.5-2.4-9-1.1v-12ZM21 5.2c-3.5-1.3-6.7-.8-9 1.1v12c2.3-1.9 5.5-2.4 9-1.1v-12Z"></path>
        <path d="M6 9.5h.01M9 10.2h.01m-2.7 4.1c.8.5 1.8.6 2.6.1m5.1-4.9h.01m2.8-.7h.01m-2.5 5.1c.8.5 1.8.4 2.6-.1"></path>
      </svg>`,
    default: `
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
        <path d="m12 2.8 2.55 6.65L21.2 12l-6.65 2.55L12 21.2l-2.55-6.65L2.8 12l6.65-2.55L12 2.8Z"></path>
      </svg>`,
  };
  let currentView = "events";

  function viewFromLocation() {
    const view = window.location.hash.slice(1).split("/")[0];
    return panels.includes(view) ? view : "events";
  }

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
    if (window.EventsUI?.showToast) {
      window.EventsUI.showToast(message, type);
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
    window.setTimeout(() => notice.classList.add("hidden"), 5000);
  }

  function showView(name, { updateHistory = true } = {}) {
    const requestedView = name;
    if (name === "profile" && !state.token) {
      showNotice("Sign in to view your profile.", "info");
      name = "auth";
    }
    if (name === "bookings" && !state.token) {
      showNotice("Sign in to view your bookings.", "info");
      name = "auth";
    }
    if (name === "admin" && state.user?.role !== "admin") {
      showNotice("Administrator access is required.", "danger");
      name = "events";
    }
    if (!panels.includes(name)) name = "events";

    const redirected = name !== requestedView;
    if (updateHistory && name !== currentView) {
      const url = `${window.location.pathname}${window.location.search}${name === "events" ? "" : `#${name}`}`;
      window.history.pushState({ appView: name }, "", url);
    } else if (redirected && !updateHistory) {
      const url = `${window.location.pathname}${window.location.search}${name === "events" ? "" : `#${name}`}`;
      window.history.replaceState({ appView: name }, "", url);
    }
    currentView = name;

    panels.forEach((panel) => {
      const panelElement = $(`#${panel}-panel`);
      if (panelElement) panelElement.classList.toggle("hidden", panel !== name);
    });
    const isAdminWorkspace = name === "admin";
    document.body.classList.toggle("admin-mode", isAdminWorkspace);
    $("#workspace-sidebar")?.classList.toggle("hidden", !isAdminWorkspace);
    if (isAdminWorkspace && state.user) {
      $("#workspace-name").textContent = state.user.name;
      $("#workspace-avatar").textContent = state.user.name.trim().charAt(0).toUpperCase() || "A";
    }
    document.body.classList.toggle("auth-mode", name === "auth");
    document.body.classList.toggle("company-mode", name === "careers" || name === "ceo");
    document.querySelectorAll(".navbar-nav [data-view]").forEach((button) => {
      button.classList.toggle("active", button.dataset.view === name);
    });
    if (name === "bookings") loadBookings();
    if (name === "booking-detail") {
      loadBookingDetail();
    }
    if (name === "profile") loadProfile();
    if (name === "admin") loadAdminDashboard();
    if (name === "events") loadEvents();
    const navigation = $("#mainNav");
    if (navigation.classList.contains("show")) {
      bootstrap.Collapse.getOrCreateInstance(navigation).hide();
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function showAuthTab(name) {
    document.querySelectorAll("[data-auth-tab]").forEach((button) => {
      const active = button.dataset.authTab === name;
      if (button.getAttribute("role") === "tab") {
        button.classList.toggle("active", active);
        button.setAttribute("aria-selected", String(active));
      }
    });
    ["login", "register", "admin"].forEach((tab) => {
      const view = $(`#${tab}-view`);
      const active = tab === name;
      view.hidden = !active;
      view.classList.toggle("hidden", !active);
    });
  }

  function updateNavigation() {
    const loggedIn = Boolean(state.token && state.user);
    $("#bookings-nav").classList.toggle("hidden", !loggedIn);
    $("#profile-nav").classList.toggle("hidden", !loggedIn);
    $("#admin-nav").classList.toggle("hidden", !loggedIn || state.user.role !== "admin");
    $("#logout-button").classList.toggle("hidden", !loggedIn);
    $("#account-button").classList.toggle("hidden", loggedIn);
    $("#signed-in-banner").classList.toggle("hidden", !loggedIn);
    if (loggedIn) $("#welcome-name").textContent = state.user.name;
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
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    }).format(value);
  }

  function relativeDate(dateValue) {
    const daysUntil = Math.ceil((new Date(dateValue).getTime() - Date.now()) / 86400000);
    if (daysUntil <= 0) return "Happening soon";
    if (daysUntil === 1) return "Tomorrow";
    return `In ${daysUntil} days`;
  }

  function renderEvent(event, index = 0, photoIndex = 0) {
    const starts = new Date(event.starts_at);
    const started = starts.getTime() <= Date.now();
    const soldOut = event.seats_available < 1;
    const saved = state.savedEvents.has(event.id);
    const categoryLabels = {
      concert: "Concert",
      conference: "Conference",
      sports: "Sports",
      theatre: "Theatre",
    };
    const categoryLabel = categoryLabels[event.category] || event.category;
    const categoryIllustration = categoryIllustrations[event.category] || categoryIllustrations.default;
    const photos = categoryPhotos[event.category] || categoryPhotos.concert;
    const photo = photos[photoIndex % photos.length];
    const availability = soldOut ? "Sold out" : `${event.seats_available} ${event.seats_available === 1 ? "seat" : "seats"} left`;
    const bookLabel = soldOut ? "Sold out" : started ? "Started" : "Book now";

    return `
      <div class="col-12 col-md-6 col-xl-4" style="animation-delay:${Math.min(index * 70, 350)}ms">
        <article class="event-card">
          <div class="event-card-header">
            <div class="event-brand-mark" data-category="${escapeHtml(event.category)}" aria-hidden="true">${categoryIllustration}</div>
            <div class="event-organizer">
              <span>${escapeHtml(categoryLabel)}</span>
              <small>${escapeHtml(relativeDate(event.starts_at))}</small>
            </div>
            <button class="save-event ${saved ? "is-saved" : ""}" type="button" data-save="${event.id}" aria-pressed="${saved}" aria-label="${saved ? "Remove saved event" : "Save event"}: ${escapeHtml(event.name)}">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 4.5h11v16l-5.5-3.3-5.5 3.3v-16Z"></path></svg>
              <span class="save-label">${saved ? "Saved" : "Save"}</span>
            </button>
          </div>
          <div class="event-card-art" data-category="${escapeHtml(event.category)}" data-event-detail="${event.id}" role="button" tabindex="0" aria-label="View ${escapeHtml(event.name)} details">
            <img src="${escapeHtml(photo)}" alt="" loading="lazy" decoding="async">
            <span class="event-art-label"><span></span> LIVE IN YOUR CITY</span>
          </div>
          <div class="event-card-content">
            <p class="event-code">${escapeHtml(event.event_code)}</p>
            <h3 data-event-detail="${event.id}" role="button" tabindex="0">${escapeHtml(event.name)}</h3>
            <div class="event-tags">
              <span class="event-tag">${escapeHtml(categoryLabel)}</span>
              <span class="event-tag ${soldOut ? "is-sold-out" : ""}">${escapeHtml(availability)}</span>
            </div>
          </div>
          <div class="event-card-footer">
            <div class="event-offer">
              <div class="event-price-line"><span class="event-price">${formatMoney(event.ticket_price)}</span><small>per ticket</small></div>
              <p class="event-meta">
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"></path><circle cx="12" cy="10" r="2.2"></circle></svg>
                <span>${escapeHtml(event.venue)}</span>
              </p>
              <p class="event-meta">
                <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15" rx="2"></rect><path d="M7.5 3.5v3M16.5 3.5v3M3.5 9.5h17"></path></svg>
                <span>${escapeHtml(formatDate(event.starts_at))}</span>
              </p>
            </div>
            <button class="btn btn-dark btn-sm event-book-button" data-book="${event.id}" ${soldOut || started ? "disabled" : ""}>${bookLabel}<span aria-hidden="true">↗</span></button>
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

  function renderEventSkeleton() {
    return Array.from({ length: 3 }, () => `
      <div class="col-12 col-md-6 col-xl-4" aria-hidden="true">
        <div class="event-skeleton">
          <div class="skeleton-art"></div>
          <div class="skeleton-body">
            <div class="skeleton-line medium"></div>
            <div class="skeleton-line short"></div>
            <div class="skeleton-line"></div>
          </div>
        </div>
      </div>`).join("");
  }

  function formatCalendarDate(dateValue) {
    return new Date(dateValue).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  }

  function downloadCalendar(event) {
    const starts = new Date(event.starts_at);
    const ends = new Date(starts.getTime() + 2 * 60 * 60 * 1000);
    const ics = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//Events//Booking//EN",
      "BEGIN:VEVENT",
      `UID:event-${event.id}@events.local`,
      `DTSTAMP:${formatCalendarDate(new Date())}`,
      `DTSTART:${formatCalendarDate(starts)}`,
      `DTEND:${formatCalendarDate(ends)}`,
      `SUMMARY:${escapeHtml(event.name).replace(/&#39;/g, "'")}`,
      `LOCATION:${escapeHtml(event.venue).replace(/&#39;/g, "'")}`,
      "END:VEVENT",
      "END:VCALENDAR",
    ].join("\r\n");
    const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `${event.event_code || "event"}.ics`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function openEventDetail(eventId) {
    const chosenEvent = state.events.find((item) => item.id === eventId);
    if (!chosenEvent) return;

    const photoIndex = Math.max(0, state.events
      .filter((item) => item.category === chosenEvent.category)
      .findIndex((item) => item.id === chosenEvent.id));
    const photos = categoryPhotos[chosenEvent.category] || categoryPhotos.concert;
    const photo = photos[photoIndex % photos.length];
    const soldOut = chosenEvent.seats_available < 1;
    const related = state.events
      .filter((item) => item.id !== chosenEvent.id)
      .filter((item) => item.category === chosenEvent.category)
      .slice(0, 3);

    $("#event-detail-content").innerHTML = `
      <div class="event-detail-hero">
        <img src="${escapeHtml(photo)}" alt="${escapeHtml(chosenEvent.name)}" width="1200" height="750" loading="eager">
        <div class="event-detail-hero-copy">
          <p class="eyebrow">${escapeHtml(chosenEvent.category)}</p>
          <h2 id="event-detail-title">${escapeHtml(chosenEvent.name)}</h2>
          <p>${escapeHtml(chosenEvent.event_code)}</p>
        </div>
      </div>
      <div class="event-detail-layout">
        <div>
          <p class="eyebrow text-accent">EVENT DETAILS</p>
          <h3>About this event</h3>
          <p class="muted-copy">Join the ${escapeHtml(chosenEvent.category)} experience at ${escapeHtml(chosenEvent.venue)}. Seats are limited and availability is confirmed when you complete your booking.</p>
          <div class="event-detail-meta">
            <div><i class="bi bi-calendar3" aria-hidden="true"></i><span>${escapeHtml(formatDate(chosenEvent.starts_at))}</span></div>
            <div><i class="bi bi-geo-alt" aria-hidden="true"></i><span>${escapeHtml(chosenEvent.venue)}</span></div>
            <div><i class="bi bi-ticket-perforated" aria-hidden="true"></i><span>${soldOut ? "Sold out" : `${chosenEvent.seats_available} seats available`}</span></div>
          </div>
          <div class="event-detail-actions">
            <button class="btn btn-outline-secondary" type="button" data-share-event="${chosenEvent.id}"><i class="bi bi-share"></i> Share</button>
            <button class="btn btn-outline-secondary" type="button" data-calendar-event="${chosenEvent.id}"><i class="bi bi-calendar-plus"></i> Add to calendar</button>
          </div>
          ${related.length ? `
            <h3 class="mt-5">Related events</h3>
            <div class="related-events">
              ${related.map((item) => `
                <button class="related-event text-start" type="button" data-event-detail="${item.id}">
                  <strong>${escapeHtml(item.name)}</strong>
                  <span class="small muted-copy">${escapeHtml(formatDate(item.starts_at))}</span>
                  <span class="mt-2 fw-bold">${formatMoney(item.ticket_price)}</span>
                </button>`).join("")}
            </div>` : ""}
        </div>
        <aside class="booking-summary-card">
          <p class="eyebrow text-accent">RESERVE YOUR SPOT</p>
          <h3>${formatMoney(chosenEvent.ticket_price)} <small class="text-muted fs-6">per ticket</small></h3>
          <div class="seat-progress" aria-label="${chosenEvent.seats_available} seats remaining">
            <span style="width:${Math.min(100, chosenEvent.seats_available)}%"></span>
          </div>
          <p class="small mt-2 ${soldOut ? "text-danger" : ""}">${soldOut ? "Sold out" : `${chosenEvent.seats_available} seats remaining`}</p>
          <div class="quantity-stepper" aria-label="Ticket quantity">
            <button type="button" data-detail-quantity="-1" aria-label="Decrease ticket quantity"><i class="bi bi-dash"></i></button>
            <output id="detail-ticket-count">1</output>
            <button type="button" data-detail-quantity="1" aria-label="Increase ticket quantity"><i class="bi bi-plus"></i></button>
          </div>
          <div class="booking-total"><span>Total</span><strong id="detail-total">${formatMoney(chosenEvent.ticket_price)}</strong></div>
          <button class="btn btn-accent w-100" type="button" data-detail-book="${chosenEvent.id}" ${soldOut ? "disabled" : ""}>Book now</button>
        </aside>
      </div>`;

    bootstrap.Modal.getOrCreateInstance($("#event-detail-modal")).show();
  }

  function updateDetailQuantity(delta) {
    const output = $("#detail-ticket-count");
    if (!output) return;
    const eventId = document.querySelector("[data-detail-book]")?.dataset.detailBook;
    const chosenEvent = state.events.find((item) => item.id === Number(eventId));
    if (!chosenEvent) return;
    const quantity = Math.max(1, Math.min(chosenEvent.seats_available, Number(output.value || output.textContent) + delta));
    output.textContent = String(quantity);
    $("#detail-total").textContent = formatMoney(chosenEvent.ticket_price * quantity);
  }

  function updateFilterControls() {
    const form = $("#search-form");
    const selectedCategory = form.elements.category.value;
    document.querySelectorAll("[data-category-filter]").forEach((button) => {
      const active = button.dataset.categoryFilter === selectedCategory;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });

    const activeFilters = [
      form.elements.venue.value,
      selectedCategory,
      form.elements.min_price.value,
      form.elements.max_price.value,
      form.elements.date_from.value,
      form.elements.date_to.value,
    ].filter(Boolean).length;
    $("#filter-count").textContent = String(activeFilters);
    $("#filter-count").classList.toggle("hidden", activeFilters === 0);
  }

  async function loadEvents() {
    const grid = $("#events-grid");
    grid.innerHTML = renderEventSkeleton();
    try {
      const query = searchParameters();
      const payload = await api(`/api/events/search${query ? `?${query}` : ""}`);
      state.events = payload.events;
      const sort = $("#event-sort")?.value || "soonest";
      if (sort === "price-low") {
        state.events.sort((a, b) => a.ticket_price - b.ticket_price);
      } else if (sort === "price-high") {
        state.events.sort((a, b) => b.ticket_price - a.ticket_price);
      } else {
        state.events.sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at));
      }
      const photoIndexes = {};
      grid.innerHTML = state.events.map((event, index) => {
        const photoIndex = photoIndexes[event.category] || 0;
        photoIndexes[event.category] = photoIndex + 1;
        return renderEvent(event, index, photoIndex);
      }).join("");
      $("#event-count").textContent = `${state.events.length} ${state.events.length === 1 ? "event" : "events"}`;
      $("#events-empty").classList.toggle("hidden", state.events.length > 0);
      updateFilterControls();
    } catch (error) {
      grid.innerHTML = "";
      $("#events-empty").classList.remove("hidden");
      showNotice(error.message, "danger");
    }
  }

  function renderBookingRow(booking) {
    const canCancel = booking.status === "confirmed" && new Date(booking.event.starts_at) > new Date();
    const statusClass = booking.status === "confirmed" ? "confirmed" : "cancelled";
    const statusLabel = booking.status === "confirmed" ? "Confirmed" : "Cancelled";
    return `
      <tr class="booking-table-row">
        <td data-label="Booking">
          <strong>#BK-${String(booking.id).padStart(4, "0")}</strong>
          <small>Booked ${escapeHtml(formatDate(booking.booked_at, { dateStyle: "medium" }))}</small>
        </td>
        <td data-label="Event & venue">
          <strong>${escapeHtml(booking.event.name)}</strong>
          <small>${escapeHtml(booking.event.venue)} · ${escapeHtml(booking.event.event_code)}</small>
        </td>
        <td data-label="Date">
          <strong>${escapeHtml(formatDate(booking.event.starts_at, { dateStyle: "medium" }))}</strong>
          <small>${escapeHtml(formatDate(booking.event.starts_at, { timeStyle: "short" }))}</small>
        </td>
        <td data-label="Tickets"><strong>${booking.tickets}</strong></td>
        <td data-label="Total"><strong>${formatMoney(booking.total_price)}</strong></td>
        <td data-label="Status"><span class="booking-status ${statusClass}">${statusLabel}</span></td>
        <td data-label="Actions">
          <div class="booking-row-actions">
            ${booking.status === "confirmed" ? `
              <button class="booking-icon-button" type="button" data-booking-qr="${booking.id}" aria-label="Download QR codes for this booking" title="Download ticket QR codes">
                <i class="bi bi-qr-code"></i>
              </button>` : ""}
            <button class="booking-icon-button" type="button" data-booking-details="${booking.id}" aria-label="View booking details" title="View details">
              <i class="bi bi-eye"></i>
            </button>
            ${canCancel ? `
              <button class="booking-icon-button danger" type="button" data-cancel="${booking.id}" aria-label="Cancel booking" title="Cancel booking">
                <i class="bi bi-x-lg"></i>
              </button>` : ""}
          </div>
        </td>
      </tr>`;
  }

  function renderBookingCard(booking) {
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
            <span class="muted-copy">${booking.tickets} ${booking.tickets === 1 ? "ticket" : "tickets"} · ${formatMoney(booking.total_price)}
              <small class="booking-date">Booked ${escapeHtml(formatDate(booking.booked_at))}</small>
            </span>
            ${canCancel ? `<button class="btn btn-outline-danger btn-sm" data-cancel="${booking.id}">Cancel booking</button>` : ""}
          </div>
        </article>
      </div>`;
  }

  async function loadBookings() {
    const list = $("#bookings-list");
    list.innerHTML = '<tr><td colspan="7" class="booking-table-loading">Loading your bookings…</td></tr>';
    try {
      const payload = await api("/api/bookings/me");
      state.bookings = payload.bookings;
      updateBookingStats();
      renderBookingTable();
      if (!payload.bookings.length) {
        list.innerHTML = "";
        $("#bookings-empty").classList.remove("hidden");
        return;
      }
      $("#bookings-empty").classList.add("hidden");
    } catch (error) {
      list.innerHTML = "";
      showNotice(error.message, "danger");
    }
  }

  function updateBookingStats() {
    const confirmed = state.bookings.filter((booking) => booking.status === "confirmed");
    const upcoming = confirmed.filter((booking) => new Date(booking.event.starts_at) > new Date());
    const cancelled = state.bookings.filter((booking) => booking.status === "cancelled");
    $("#booking-stat-all").textContent = String(state.bookings.length);
    $("#booking-stat-confirmed").textContent = String(confirmed.length);
    $("#booking-stat-upcoming").textContent = String(upcoming.length);
    $("#booking-stat-cancelled").textContent = String(cancelled.length);
  }

  function renderBookingTable() {
    const list = $("#bookings-list");
    if (!list) return;
    const query = ($("#booking-search")?.value || "").trim().toLowerCase();
    const status = $("#booking-status-filter")?.value || "all";
    const filtered = state.bookings.filter((booking) => {
      const textMatch = `${booking.event.name} ${booking.event.venue} ${booking.event.event_code}`
        .toLowerCase()
        .includes(query);
      const statusMatch = status === "all"
        || (status === "upcoming" && booking.status === "confirmed" && new Date(booking.event.starts_at) > new Date())
        || booking.status === status;
      return textMatch && statusMatch;
    });

    list.innerHTML = filtered.length
      ? filtered.map(renderBookingRow).join("")
      : `<tr><td colspan="7" class="booking-table-loading">No bookings match these filters.</td></tr>`;
  }

  function openBookingDetail(bookingId) {
    window.location.hash = `booking-detail/${bookingId}`;
  }

  async function loadBookingDetail() {
    const content = $("#booking-detail-content");
    if (!content) return;
    const parts = window.location.hash.slice(1).split("/");
    const bookingId = Number(parts[1]);
    content.innerHTML = '<div class="booking-table-loading">Loading booking details…</div>';
    try {
      const payload = await api("/api/bookings/me");
      state.bookings = payload.bookings;
      const booking = state.bookings.find((item) => item.id === bookingId);
      if (!booking) {
        content.innerHTML = '<div class="empty-state"><h3>Booking not found</h3><button class="btn btn-accent" type="button" data-view="bookings">Back to bookings</button></div>';
        return;
      }
      const canCancel = booking.status === "confirmed" && new Date(booking.event.starts_at) > new Date();
      content.innerHTML = `
        <article class="booking-detail-card">
          <div class="booking-detail-hero">
            <div>
              <p class="eyebrow">BOOKING #BK-${String(booking.id).padStart(4, "0")}</p>
              <h1>${escapeHtml(booking.event.name)}</h1>
              <span class="booking-status ${escapeHtml(booking.status)}">${escapeHtml(booking.status)}</span>
            </div>
            <div class="booking-detail-code">${escapeHtml(booking.event.event_code)}</div>
          </div>
          <div class="booking-detail-layout">
            <section>
              <p class="eyebrow text-accent">EVENT INFORMATION</p>
              <div class="booking-detail-grid">
                <div><i class="bi bi-calendar3"></i><small>Date & time</small><strong>${escapeHtml(formatDate(booking.event.starts_at))}</strong></div>
                <div><i class="bi bi-geo-alt"></i><small>Venue</small><strong>${escapeHtml(booking.event.venue)}</strong></div>
                <div><i class="bi bi-ticket-perforated"></i><small>Tickets</small><strong>${booking.tickets}</strong></div>
                <div><i class="bi bi-currency-rupee"></i><small>Total amount</small><strong>${formatMoney(booking.total_price)}</strong></div>
              </div>
              <section class="ticket-qr-section">
                <div>
                  <p class="eyebrow text-accent">YOUR EVENT TICKETS</p>
                  <h2>Show your QR at entry</h2>
                  <p class="muted-copy">Each ticket has its own unique QR. Save the image or take a screenshot to present at the event.</p>
                </div>
                ${booking.status === "confirmed" ? `
                  <div class="ticket-qr-list">
                    ${booking.ticket_codes.map((ticketCode, index) => `
                      <article class="ticket-qr-card">
                        <img src="/api/tickets/${encodeURIComponent(ticketCode)}/qr.svg" alt="QR code for ticket ${index + 1}" width="176" height="176">
                        <div>
                          <strong>Ticket ${index + 1}</strong>
                          <small>Booking #BK-${String(booking.id).padStart(4, "0")}</small>
                          <a class="btn btn-outline-secondary btn-sm mt-2" href="/api/tickets/${encodeURIComponent(ticketCode)}/download.svg" download="event-ticket-${booking.id}-${index + 1}.svg">
                            <i class="bi bi-download" aria-hidden="true"></i> Download QR
                          </a>
                        </div>
                      </article>`).join("")}
                  </div>` : `<p class="ticket-cancelled-note">These tickets are cancelled and their QR codes are no longer valid.</p>`}
              </section>
            </section>
            <aside class="booking-detail-summary">
              <p class="eyebrow text-accent">BOOKING SUMMARY</p>
              <div><span>Booking ID</span><strong>#BK-${String(booking.id).padStart(4, "0")}</strong></div>
              <div><span>Booked on</span><strong>${escapeHtml(formatDate(booking.booked_at))}</strong></div>
              <div><span>Status</span><strong>${escapeHtml(booking.status)}</strong></div>
              ${canCancel ? `<button class="btn btn-outline-danger w-100 mt-3" type="button" data-cancel="${booking.id}"><i class="bi bi-x-circle"></i> Cancel booking</button><small class="cancellation-policy-note">50% cancellation fee applies.</small>` : ""}
            </aside>
          </div>
        </article>`;
    } catch (error) {
      content.innerHTML = '<div class="empty-state"><h3>Unable to load booking</h3><p class="muted-copy"></p></div>';
      content.querySelector("p").textContent = error.message;
    }
  }

  async function loadProfile() {
    const form = $("#profile-form");
    const list = $("#profile-bookings-list");
    list.innerHTML = '<div class="col-12"><p class="muted-copy">Loading your profile and booking history…</p></div>';
    try {
      const [profilePayload, bookingsPayload] = await Promise.all([
        api("/api/users/me"),
        api("/api/bookings/me"),
      ]);
      const user = profilePayload.user;
      form.elements.name.value = user.name;
      form.elements.email.value = user.email;
      form.elements.phone_number.value = user.phone_number || "";
      form.elements.date_of_birth.value = user.date_of_birth || "";
      $("#profile-avatar").textContent = user.name.trim().charAt(0).toUpperCase() || "E";

      const bookings = bookingsPayload.bookings;
      const confirmed = bookings.filter((booking) => booking.status === "confirmed");
      $("#profile-booking-total").textContent = String(bookings.length);
      $("#profile-ticket-total").textContent = String(
        confirmed.reduce((total, booking) => total + booking.tickets, 0)
      );
      $("#profile-value-total").textContent = formatMoney(
        confirmed.reduce((total, booking) => total + booking.total_price, 0)
      );
      list.innerHTML = bookings.map(renderBookingCard).join("");
      $("#profile-bookings-empty").classList.toggle("hidden", bookings.length > 0);
    } catch (error) {
      list.innerHTML = "";
      showNotice(error.message, "danger");
    }
  }

  function renderAdminEvents(events) {
    state.adminEvents = events;
    $("#admin-event-count").textContent = String(events.length);
    const list = $("#admin-event-list");
    const query = ($("#admin-event-search")?.value || "").trim().toLowerCase();
    const filtered = events.filter((event) => `${event.name} ${event.event_code} ${event.venue} ${event.category}`.toLowerCase().includes(query));
    list.innerHTML = filtered.length
      ? filtered.map((event) => `
          <tr>
            <td><strong>${escapeHtml(event.name)}</strong><small>${escapeHtml(event.event_code)}</small></td>
            <td><strong>${escapeHtml(event.category)}</strong><small>${escapeHtml(event.venue)}</small></td>
            <td>${escapeHtml(formatDate(event.starts_at))}</td>
            <td>${formatMoney(event.ticket_price)}</td>
            <td>${event.seats_available}</td>
            <td>
              <div class="admin-event-actions">
                <button class="btn btn-outline-secondary btn-sm" type="button" data-edit="${event.id}">Edit</button>
                <button class="btn btn-outline-secondary btn-sm" type="button" data-add-seats="${event.id}">Seats</button>
                <button class="btn btn-outline-danger btn-sm" type="button" data-delete="${event.id}">Delete</button>
              </div>
            </td>
          </tr>`).join("")
      : '<tr><td colspan="6" class="admin-empty-row">No events have been added yet.</td></tr>';
  }

  function renderAdminBookings() {
    const list = $("#admin-bookings-list");
    if (!list) return;
    const query = ($("#admin-booking-search")?.value || "").trim().toLowerCase();
    const bookings = state.adminBookings.filter((booking) =>
      `${booking.customer.name} ${booking.customer.email} ${booking.event.name} ${booking.event.event_code} ${booking.event.venue}`
        .toLowerCase()
        .includes(query)
    );
    $("#admin-booking-count").textContent = String(state.adminBookings.length);
    list.innerHTML = bookings.length
      ? bookings.map((booking) => `
          <tr>
            <td data-label="Booking"><strong>#BK-${String(booking.id).padStart(4, "0")}</strong><small>${escapeHtml(formatDate(booking.booked_at))}</small></td>
            <td data-label="Customer"><strong>${escapeHtml(booking.customer.name)}</strong><small><a href="mailto:${encodeURIComponent(booking.customer.email)}">${escapeHtml(booking.customer.email)}</a></small></td>
            <td data-label="Event"><strong>${escapeHtml(booking.event.name)}</strong><small>${escapeHtml(booking.event.event_code)} · ${escapeHtml(booking.event.venue)}</small></td>
            <td data-label="Date"><strong>${escapeHtml(formatDate(booking.event.starts_at))}</strong></td>
            <td data-label="Tickets"><strong>${booking.tickets}</strong></td>
            <td data-label="Total"><strong>${formatMoney(booking.total_price)}</strong></td>
            <td data-label="Status"><span class="booking-status ${escapeHtml(booking.status)}">${escapeHtml(booking.status)}</span></td>
          </tr>`).join("")
      : '<tr><td colspan="7" class="booking-table-loading">No bookings match this search.</td></tr>';
  }

  async function loadAdminDashboard() {
    if (state.user?.role !== "admin") return;
    try {
      const [payload, eventPayload, messagePayload, bookingPayload] = await Promise.all([
        api("/api/admin/dashboard"),
        api("/api/admin/events"),
        api("/api/admin/messages"),
        api("/api/admin/bookings"),
      ]);
      renderAdminEvents(eventPayload.events);
      renderAdminMessages(messagePayload.messages);
      state.adminBookings = bookingPayload.bookings;
      renderAdminBookings();
      const metrics = payload.metrics;
      $("#metric-upcoming-events").textContent = String(metrics.upcoming_events);
      $("#metric-total-events").textContent = `${metrics.total_events} total events`;
      $("#metric-active-bookings").textContent = String(metrics.active_bookings);
      $("#metric-confirmed-tickets").textContent = String(metrics.confirmed_tickets);
      $("#metric-confirmed-bookings").textContent = String(metrics.confirmed_bookings);
      $("#metric-booking-value").textContent = formatMoney(metrics.confirmed_booking_value);
      $("#metric-total-bookings").textContent = String(metrics.total_bookings);
      $("#metric-cancelled-bookings").textContent = String(metrics.cancelled_bookings);
      $("#metric-cancelled-value").textContent = formatMoney(metrics.cancelled_booking_value);
      $("#metric-total-booking-value").textContent = formatMoney(metrics.total_booking_value);

      const topEvents = $("#admin-top-events");
      topEvents.innerHTML = payload.top_events.length
        ? payload.top_events.map((item) => `
            <tr>
              <td><strong>${escapeHtml(item.event_name)}</strong><small>${escapeHtml(item.event_code)}</small></td>
              <td>${item.confirmed_tickets}</td>
              <td>${item.seats_available}</td>
              <td>${formatMoney(item.confirmed_booking_value)}</td>
            </tr>`).join("")
        : '<tr><td colspan="4" class="admin-empty-row">No confirmed ticket bookings yet.</td></tr>';

      const recentBookings = $("#admin-recent-bookings");
      recentBookings.innerHTML = bookingPayload.bookings.length
        ? bookingPayload.bookings.slice(0, 10).map((booking) => `
            <tr>
              <td><strong>${escapeHtml(booking.event.name)}</strong><small>${escapeHtml(booking.event.event_code)}</small></td>
              <td><strong>${escapeHtml(booking.customer.name)}</strong><small><a href="mailto:${encodeURIComponent(booking.customer.email)}">${escapeHtml(booking.customer.email)}</a></small></td>
              <td>${escapeHtml(formatDate(booking.booked_at))}</td>
              <td>${booking.tickets}</td>
              <td><span class="admin-booking-status ${escapeHtml(booking.status)}">${escapeHtml(booking.status)}</span></td>
              <td>${formatMoney(booking.total_price)}</td>
            </tr>`).join("")
        : '<tr><td colspan="6" class="admin-empty-row">No bookings yet.</td></tr>';
    } catch (error) {
      showNotice(error.message, "danger");
    }
  }

  function renderAdminMessages(messages) {
    $("#admin-message-count").textContent = String(messages.length);
    $("#admin-sidebar-message-count").textContent = String(messages.length);
    const list = $("#admin-message-list");
    list.innerHTML = messages.length
      ? messages.map((message) => `
          <article class="admin-message-card">
            <div class="admin-message-heading">
              <div>
                <h4>${escapeHtml(message.name)}</h4>
                <a href="mailto:${encodeURIComponent(message.email)}">${escapeHtml(message.email)}</a>
              </div>
              <time datetime="${escapeHtml(message.submitted_at)}">${escapeHtml(formatDate(message.submitted_at))}</time>
            </div>
            <p>${escapeHtml(message.message).replace(/\n/g, "<br>")}</p>
            <button class="btn btn-outline-danger btn-sm" type="button" data-delete-message="${message.id}">
              Delete after reading
            </button>
          </article>`).join("")
      : '<p class="admin-empty-row">No career messages yet.</p>';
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
    const event = state.adminEvents.find((item) => item.id === Number(eventId));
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
    $("#event-form").scrollIntoView({ behavior: "smooth", block: "center" });
  }

  document.addEventListener("click", async (event) => {
    const authTab = event.target.closest("[data-auth-tab]");
    if (authTab) showAuthTab(authTab.dataset.authTab);

    const viewButton = event.target.closest("[data-view]");
    if (viewButton) {
      event.preventDefault();
      showView(viewButton.dataset.view);
    }

    const adminSection = event.target.closest("[data-admin-section]");
    if (adminSection) {
      document.querySelectorAll("[data-admin-section]").forEach((item) => {
        item.classList.toggle("active", item === adminSection);
      });
      const sectionName = adminSection.dataset.adminSection;
      const targets = {
        overview: "#admin-dashboard",
        events: ".admin-event-management",
        bookings: "#admin-booking-management",
        inbox: ".admin-inbox-card",
      };
      document.querySelector(targets[sectionName])?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }

    const categoryButton = event.target.closest("[data-category-filter]");
    if (categoryButton) {
      $("#search-form").elements.category.value = categoryButton.dataset.categoryFilter;
      updateFilterControls();
      loadEvents();
    }

    const saveButton = event.target.closest("[data-save]");
    if (saveButton) {
      const eventId = Number(saveButton.dataset.save);
      const saved = !state.savedEvents.has(eventId);
      if (saved) state.savedEvents.add(eventId);
      else state.savedEvents.delete(eventId);
      localStorage.setItem(
        "gather_watchlist",
        JSON.stringify(Array.from(state.savedEvents))
      );
      saveButton.classList.toggle("is-saved", saved);
      saveButton.setAttribute("aria-pressed", String(saved));
      saveButton.setAttribute("aria-label", `${saved ? "Remove saved event" : "Save event"}: ${saveButton.closest(".event-card").querySelector("h3").textContent}`);
      saveButton.querySelector(".save-label").textContent = saved ? "Saved" : "Save";
    }

    const detailTrigger = event.target.closest("[data-event-detail]");
    if (detailTrigger) {
      openEventDetail(Number(detailTrigger.dataset.eventDetail));
    }

    const quantityButton = event.target.closest("[data-detail-quantity]");
    if (quantityButton) {
      updateDetailQuantity(Number(quantityButton.dataset.detailQuantity));
    }

    const shareButton = event.target.closest("[data-share-event]");
    if (shareButton) {
      const chosenEvent = state.events.find((item) => item.id === Number(shareButton.dataset.shareEvent));
      if (chosenEvent) {
        const url = `${window.location.origin}${window.location.pathname}#event-${chosenEvent.id}`;
        if (navigator.share) {
          navigator.share({ title: chosenEvent.name, text: `View ${chosenEvent.name}`, url }).catch(() => {});
        } else if (navigator.clipboard) {
          navigator.clipboard.writeText(url).then(
            () => showNotice("Event link copied."),
            () => showNotice("Unable to copy the event link.", "danger")
          );
        }
      }
    }

    const calendarButton = event.target.closest("[data-calendar-event]");
    if (calendarButton) {
      const chosenEvent = state.events.find((item) => item.id === Number(calendarButton.dataset.calendarEvent));
      if (chosenEvent) downloadCalendar(chosenEvent);
    }

    const detailBookButton = event.target.closest("[data-detail-book]");
    if (detailBookButton) {
      const chosenEvent = state.events.find((item) => item.id === Number(detailBookButton.dataset.detailBook));
      if (!chosenEvent) return;
      bootstrap.Modal.getOrCreateInstance($("#event-detail-modal")).hide();
      $("#booking-event-id").value = chosenEvent.id;
      $("#booking-event-label").textContent = `${chosenEvent.name} · ${formatDate(chosenEvent.starts_at)}`;
      $("#ticket-count").max = chosenEvent.seats_available;
      $("#ticket-count").value = $("#detail-ticket-count")?.textContent || 1;
      bootstrap.Modal.getOrCreateInstance($("#booking-modal")).show();
    }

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
        await loadAdminDashboard();
      } catch (error) {
        showNotice(error.message, "danger");
      }
    }

    const deleteMessageButton = event.target.closest("[data-delete-message]");
    if (deleteMessageButton && state.user?.role === "admin") {
      if (!window.confirm("Delete this message permanently?")) return;
      try {
        await api(`/api/admin/messages/${deleteMessageButton.dataset.deleteMessage}`, {
          method: "DELETE",
        });
        showNotice("Message deleted.");
        const payload = await api("/api/admin/messages");
        renderAdminMessages(payload.messages);
      } catch (error) {
        showNotice(error.message, "danger");
      }
    }

    const bookingDetailsButton = event.target.closest("[data-booking-details]");
    if (bookingDetailsButton) {
      openBookingDetail(Number(bookingDetailsButton.dataset.bookingDetails));
    }

    const bookingQrButton = event.target.closest("[data-booking-qr]");
    if (bookingQrButton) {
      const booking = state.bookings.find((item) => item.id === Number(bookingQrButton.dataset.bookingQr));
      if (booking && booking.status === "confirmed") {
        const qrList = $("#booking-qr-list");
        qrList.innerHTML = booking.ticket_codes.map((ticketCode, index) => `
          <article class="ticket-qr-card">
            <img src="/api/tickets/${encodeURIComponent(ticketCode)}/qr.svg" alt="QR code for ticket ${index + 1}" width="176" height="176">
            <div>
              <strong>Ticket ${index + 1}</strong>
              <small>#BK-${String(booking.id).padStart(4, "0")} · ${escapeHtml(booking.event.name)}</small>
              <a class="btn btn-outline-secondary btn-sm mt-2" href="/api/tickets/${encodeURIComponent(ticketCode)}/download.svg" download="event-ticket-${booking.id}-${index + 1}.svg">
                <i class="bi bi-download" aria-hidden="true"></i> Download QR
              </a>
            </div>
          </article>`).join("");
        bootstrap.Modal.getOrCreateInstance($("#booking-qr-modal")).show();
      }
    }

    const cancelButton = event.target.closest("[data-cancel]");
    if (cancelButton) {
      const bookingId = Number(cancelButton.dataset.cancel);
      const booking = state.bookings.find((item) => item.id === bookingId);
      const total = Number(booking?.total_price || 0);
      const fee = Math.round(total * 50) / 100;
      const estimatedRefund = Math.round((total - fee) * 100) / 100;
      const cancellationMessage = `A 50% cancellation fee (${formatMoney(fee)}) applies to this booking. Estimated refund: ${formatMoney(estimatedRefund)}. This application does not process payments or issue refunds; the amount shown is an estimate only. Your tickets will be cancelled and seats returned to inventory.`;
      const confirmed = window.EventsUI?.openModal
        ? await window.EventsUI.openModal({
          title: "Review cancellation",
          body: cancellationMessage,
          confirmText: "Confirm cancellation",
          cancelText: "Keep booking",
          danger: true,
        })
        : window.confirm(cancellationMessage);
      if (confirmed) {
        try {
          await api(`/api/bookings/${bookingId}/cancel`, { method: "POST" });
          showNotice(`Booking cancelled. 50% fee: ${formatMoney(fee)}; estimated refund: ${formatMoney(estimatedRefund)}. No payment was processed.`);
          await loadBookings();
          if (currentView === "booking-detail") await loadBookingDetail();
          if (!$("#profile-panel").classList.contains("hidden")) await loadProfile();
        } catch (error) {
          showNotice(error.message, "danger");
        }
      }
    }
  });

  document.addEventListener("keydown", (event) => {
    if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-event-detail]")) {
      event.preventDefault();
      openEventDetail(Number(event.target.dataset.eventDetail));
    }
  });

  let searchDebounce;
  if ($("#filter-name")) {
    $("#filter-name").addEventListener("input", () => {
      window.clearTimeout(searchDebounce);
      searchDebounce = window.setTimeout(loadEvents, 300);
    });
  }

  if ($("#event-sort")) {
    $("#event-sort").addEventListener("change", loadEvents);
  }

  $("#search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    loadEvents();
  });
  $("#search-form").addEventListener("change", updateFilterControls);
  $("#filters-toggle").addEventListener("click", () => {
    const filters = $("#advanced-filters");
    const isOpen = $("#filters-toggle").getAttribute("aria-expanded") === "true";
    $("#filters-toggle").setAttribute("aria-expanded", String(!isOpen));
    $("#filters-toggle").classList.toggle("is-open", !isOpen);
    filters.classList.toggle("hidden", isOpen);
  });
  $("#search-form").addEventListener("reset", () => window.setTimeout(() => {
    updateFilterControls();
    loadEvents();
  }, 0));

  $("#booking-search")?.addEventListener("input", renderBookingTable);
  $("#booking-status-filter")?.addEventListener("change", renderBookingTable);

  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      const payload = await api("/api/auth/login", { method: "POST", body: JSON.stringify(data) });
      storeSession(payload);
      form.reset();
      showNotice(`Welcome back, ${payload.user.name}.`);
      showView(payload.user.role === "admin" ? "admin" : "events");
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  $("#admin-login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      const payload = await api("/api/auth/admin-login", {
        method: "POST",
        body: JSON.stringify(data),
      });
      storeSession(payload);
      form.reset();
      showNotice(`Welcome to the admin workspace, ${payload.user.name}.`);
      showView("admin");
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

  $("#careers-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const submitButton = form.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    try {
      const payload = await api("/api/contact/careers", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(new FormData(form).entries())),
      });
      form.reset();
      showNotice(payload.message);
    } catch (error) {
      showNotice(error.message, "danger");
    } finally {
      submitButton.disabled = false;
    }
  });

  $("#profile-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      const payload = await api("/api/users/me", {
        method: "PATCH",
        body: JSON.stringify(data),
      });
      state.user = payload.user;
      sessionStorage.setItem("gather_user", JSON.stringify(state.user));
      updateNavigation();
      $("#profile-avatar").textContent = state.user.name.trim().charAt(0).toUpperCase() || "E";
      showNotice("Your profile has been updated.");
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  $("#admin-refresh").addEventListener("click", loadAdminDashboard);
  $("#admin-event-search")?.addEventListener("input", () => {
    renderAdminEvents(state.adminEvents);
  });
  $("#admin-booking-search")?.addEventListener("input", renderAdminBookings);
  $("#workspace-theme-toggle")?.addEventListener("click", () => {
    $("#theme-toggle")?.click();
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
    const submitButton = form.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    try {
      const payload = await api(`/api/events/${eventId}/book`, {
        method: "POST",
        body: JSON.stringify({ tickets: Number(form.elements.tickets.value) }),
      });
      bootstrap.Modal.getOrCreateInstance($("#booking-modal")).hide();
      const chosenEvent = state.events.find((item) => item.id === Number(eventId));
      state.bookings = [payload.booking, ...state.bookings.filter((item) => item.id !== payload.booking.id)];
      if (window.EventsUI?.openModal) {
        await window.EventsUI.openModal({
          title: "Booking confirmed",
          body: `${chosenEvent?.name || "Your event"} — ${payload.booking.tickets} ${payload.booking.tickets === 1 ? "ticket" : "tickets"} for ${formatMoney(payload.booking.total_price)}.`,
          confirmText: "View booking",
          cancelText: "Keep exploring",
        }).then((confirmed) => {
          if (confirmed) openBookingDetail(payload.booking.id);
        });
      } else {
        showNotice("You're booked! Your tickets are in My bookings.");
      }
      await loadEvents();
    } catch (error) {
      showNotice(error.message, "danger");
    } finally {
      submitButton.disabled = false;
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
      await loadAdminDashboard();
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
      await loadAdminDashboard();
    } catch (error) {
      showNotice(error.message, "danger");
    }
  });

  window.addEventListener("popstate", (event) => {
    const view = panels.includes(event.state?.appView)
      ? event.state.appView
      : viewFromLocation();
    showView(view, { updateHistory: false });
  });

  window.addEventListener("hashchange", () => {
    const view = viewFromLocation();
    showView(view, { updateHistory: false });
  });

  $("#booking-detail-print")?.addEventListener("click", () => window.print());

  updateNavigation();
  const initialView = viewFromLocation();
  window.history.replaceState({ appView: initialView }, "", window.location.href);
  showView(initialView, { updateHistory: false });
})();
