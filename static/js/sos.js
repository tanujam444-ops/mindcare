/* ==========================================================================
   MindCare — Emergency SOS Click-to-Call & Custom Emergency Contacts
   ========================================================================== */

(function () {
  "use strict";

  /**
   * Normalize and verify a dialable phone number before opening tel: URI.
   * Accepts short official emergency codes (3-5 digits) and standard numbers (up to 15 digits).
   */
  function sanitizeDialNumber(rawPhone) {
    const cleaned = String(rawPhone || "").trim();
    if (!cleaned || !/^\+?[\d\s\-()]+$/.test(cleaned)) {
      return "";
    }
    const dial = cleaned.replace(/[\s\-()]/g, "");
    const digits = dial.replace(/^\+/, "");
    if (!digits || /^0+$/.test(digits)) {
      return "";
    }
    if (digits.length < 3 || digits.length > 15) {
      return "";
    }
    return dial;
  }

  /**
   * Validate a personal custom contact phone number (7 to 15 digits).
   */
  function validateCustomPhone(rawPhone) {
    const cleaned = String(rawPhone || "").trim();
    if (!cleaned) {
      return { valid: false, dial: "", error: "Phone number is required." };
    }
    if (!/^\+?[\d\s\-()]+$/.test(cleaned)) {
      return {
        valid: false,
        dial: "",
        error: "Use only digits, spaces, hyphens, parentheses, and an optional leading +.",
      };
    }
    const dial = cleaned.replace(/[\s\-()]/g, "");
    const digits = dial.replace(/^\+/, "");
    if (!digits || /^0+$/.test(digits)) {
      return { valid: false, dial: "", error: "Please enter a valid non-zero phone number." };
    }
    if (digits.length < 7 || digits.length > 15) {
      return {
        valid: false,
        dial: "",
        error: "Personal contact numbers must be between 7 and 15 digits.",
      };
    }
    return { valid: true, dial, error: "" };
  }

  /**
   * Immediately open the device phone dialler for a single clicked emergency number.
   * Never dials multiple numbers automatically and never collects location.
   */
  function triggerEmergencyCall(rawPhone) {
    const sanitized = sanitizeDialNumber(rawPhone);
    if (!sanitized) return false;
    window.location.href = `tel:${sanitized}`;
    return true;
  }

  function initSosClickToCall() {
    document.addEventListener("click", (event) => {
      const trigger = event.target.closest(".js-sos-call");
      if (!trigger) return;

      const targetNumber =
        trigger.dataset.sosNumber ||
        (trigger.getAttribute("href") || "").replace(/^tel:/i, "");

      if (targetNumber) {
        event.preventDefault();
        triggerEmergencyCall(targetNumber);
      }
    });
  }

  function initCustomContactsManager() {
    const form = document.getElementById("customContactForm");
    const listEl = document.getElementById("customContactsList");
    if (!form || !listEl) return;

    const formTitle = document.getElementById("customContactFormTitle");
    const editIdInput = document.getElementById("contactEditId");
    const nameInput = document.getElementById("contactName");
    const relInput = document.getElementById("contactRelationship");
    const phoneInput = document.getElementById("contactPhone");
    const priorityInput = document.getElementById("contactPriority");
    const notesInput = document.getElementById("contactNotes");
    const feedbackEl = document.getElementById("customContactFeedback");
    const saveBtn = document.getElementById("saveContactBtn");
    const cancelEditBtn = document.getElementById("cancelEditContactBtn");
    const countEl = document.getElementById("customContactsCount");

    function showFeedback(message, isError) {
      if (!feedbackEl) return;
      feedbackEl.textContent = message;
      feedbackEl.className = "sos-form-feedback";
      if (message) {
        feedbackEl.classList.add(
          isError ? "sos-form-feedback--error" : "sos-form-feedback--success"
        );
      }
    }

    function resetFormMode() {
      editIdInput.value = "";
      form.reset();
      if (priorityInput) priorityInput.value = "1";
      if (formTitle) formTitle.textContent = "Add Emergency Contact";
      if (saveBtn) saveBtn.textContent = "Save Emergency Contact";
      if (cancelEditBtn) cancelEditBtn.style.display = "none";
    }

    function populateEditMode(data) {
      editIdInput.value = data.id || "";
      nameInput.value = data.name || "";
      relInput.value = data.relationship || "";
      phoneInput.value = data.phone || "";
      priorityInput.value = String(data.priority || 1);
      notesInput.value = data.notes || "";

      if (formTitle) formTitle.textContent = "Edit Emergency Contact";
      if (saveBtn) saveBtn.textContent = "Update Emergency Contact";
      if (cancelEditBtn) cancelEditBtn.style.display = "inline-flex";
      showFeedback("", false);
      form.scrollIntoView({ behavior: "smooth", block: "nearest" });
      nameInput.focus();
    }

    function buildContactCard(contact) {
      const card = document.createElement("article");
      card.className = "card sos-custom-card";
      card.dataset.contactId = String(contact.id);

      const head = document.createElement("div");
      head.className = "sos-custom-card__head";

      const priorityBadge = document.createElement("span");
      priorityBadge.className = `sos-priority-badge sos-priority-badge--custom-${contact.priority}`;
      priorityBadge.textContent = contact.priority_label || `Priority ${contact.priority}`;

      const relBadge = document.createElement("span");
      relBadge.className = "badge";
      relBadge.textContent = contact.relationship;

      head.appendChild(priorityBadge);
      head.appendChild(relBadge);

      const body = document.createElement("div");
      body.className = "sos-custom-card__body";

      const info = document.createElement("div");
      const title = document.createElement("h4");
      title.textContent = contact.name;
      const phone = document.createElement("div");
      phone.className = "sos-custom-phone";
      phone.textContent = contact.phone;
      info.appendChild(title);
      info.appendChild(phone);

      if (contact.notes) {
        const note = document.createElement("p");
        note.className = "sos-custom-note";
        note.textContent = contact.notes;
        info.appendChild(note);
      }

      const actions = document.createElement("div");
      actions.className = "sos-card-actions";

      const callLink = document.createElement("a");
      callLink.href = `tel:${contact.dial_number}`;
      callLink.className = "btn btn--sos-call btn--sm js-sos-call";
      callLink.dataset.sosNumber = contact.dial_number;
      callLink.setAttribute("aria-label", `Call ${contact.name} at ${contact.phone}`);
      callLink.textContent = "Call Now";

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "btn btn--secondary btn--sm js-edit-contact";
      editBtn.dataset.id = String(contact.id);
      editBtn.dataset.name = contact.name;
      editBtn.dataset.relationship = contact.relationship;
      editBtn.dataset.phone = contact.phone;
      editBtn.dataset.priority = String(contact.priority);
      editBtn.dataset.notes = contact.notes || "";
      editBtn.textContent = "Edit";

      const delForm = document.createElement("form");
      delForm.method = "post";
      delForm.action = `/emergency-sos/contacts/${contact.id}/delete`;
      delForm.className = "js-delete-contact-form";
      delForm.dataset.id = String(contact.id);
      delForm.dataset.name = contact.name;
      delForm.style.display = "inline";

      const delBtn = document.createElement("button");
      delBtn.type = "submit";
      delBtn.className = "btn btn--danger btn--sm";
      delBtn.textContent = "Delete";
      delForm.appendChild(delBtn);

      actions.appendChild(callLink);
      actions.appendChild(editBtn);
      actions.appendChild(delForm);

      body.appendChild(info);
      body.appendChild(actions);

      card.appendChild(head);
      card.appendChild(body);
      return card;
    }

    function renderContactsList(contacts) {
      listEl.innerHTML = "";
      if (countEl) countEl.textContent = String(contacts.length);

      if (!contacts || contacts.length === 0) {
        const empty = document.createElement("article");
        empty.className = "card sos-empty-state";
        empty.id = "customContactsEmpty";
        const h3 = document.createElement("h3");
        h3.textContent = "No personal contacts added yet";
        const p = document.createElement("p");
        p.textContent =
          "Add a trusted family member, close friend, mentor, or doctor using the form so their number is one tap away when you need support.";
        empty.appendChild(h3);
        empty.appendChild(p);
        listEl.appendChild(empty);
        return;
      }

      contacts.forEach((contact) => {
        listEl.appendChild(buildContactCard(contact));
      });
    }

    if (cancelEditBtn) {
      cancelEditBtn.addEventListener("click", () => {
        resetFormMode();
        showFeedback("", false);
      });
    }

    listEl.addEventListener("click", (event) => {
      const editBtn = event.target.closest(".js-edit-contact");
      if (!editBtn) return;

      populateEditMode({
        id: editBtn.dataset.id,
        name: editBtn.dataset.name,
        relationship: editBtn.dataset.relationship,
        phone: editBtn.dataset.phone,
        priority: editBtn.dataset.priority,
        notes: editBtn.dataset.notes,
      });
    });

    listEl.addEventListener("submit", async (event) => {
      const delForm = event.target.closest(".js-delete-contact-form");
      if (!delForm) return;
      event.preventDefault();

      const contactId = delForm.dataset.id;
      const contactName = delForm.dataset.name || "this contact";
      if (!window.confirm(`Remove ${contactName} from your emergency contacts?`)) {
        return;
      }

      try {
        const response = await fetch(`/api/sos/contacts/${contactId}`, {
          method: "DELETE",
          headers: { Accept: "application/json" },
        });
        const data = await response.json();
        if (!response.ok) {
          showFeedback(data.error || "Could not delete contact.", true);
          return;
        }
        if (editIdInput.value === String(contactId)) {
          resetFormMode();
        }
        renderContactsList(data.custom_contacts || []);
        showFeedback("Emergency contact deleted.", false);
      } catch {
        delForm.submit();
      }
    });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();

      const name = nameInput.value.trim();
      const relationship = relInput.value.trim();
      const phoneRaw = phoneInput.value.trim();
      const priority = Number(priorityInput.value || 1);
      const notes = notesInput.value.trim();

      if (name.length < 2) {
        showFeedback("Please enter a contact name (at least 2 characters).", true);
        nameInput.focus();
        return;
      }
      if (relationship.length < 2) {
        showFeedback("Please enter a relationship or role (e.g., Parent, Friend).", true);
        relInput.focus();
        return;
      }
      const phoneCheck = validateCustomPhone(phoneRaw);
      if (!phoneCheck.valid) {
        showFeedback(phoneCheck.error, true);
        phoneInput.focus();
        return;
      }

      const editId = editIdInput.value.trim();
      const isEditing = Boolean(editId);
      const endpoint = isEditing ? `/api/sos/contacts/${editId}` : "/api/sos/contacts";
      const method = isEditing ? "PUT" : "POST";

      try {
        const response = await fetch(endpoint, {
          method,
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            name,
            relationship,
            phone: phoneRaw,
            priority,
            notes,
          }),
        });
        const data = await response.json();
        if (!response.ok) {
          showFeedback(data.error || "Could not save contact.", true);
          return;
        }
        renderContactsList(data.custom_contacts || []);
        resetFormMode();
        showFeedback(
          isEditing ? "Emergency contact updated." : "Emergency contact saved.",
          false
        );
      } catch {
        showFeedback("Network error while saving contact. Please try again.", true);
      }
    });
  }

  function initPwaSupport() {
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {
          // Service worker registration failed silently on unsupported contexts
        });
      });
    }

    const installBtn = document.getElementById("installAppBtn");
    if (!installBtn) return;

    let deferredPrompt = null;

    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      deferredPrompt = event;
      installBtn.hidden = false;
    });

    installBtn.addEventListener("click", async () => {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      await deferredPrompt.userChoice;
      deferredPrompt = null;
      installBtn.hidden = true;
    });

    window.addEventListener("appinstalled", () => {
      deferredPrompt = null;
      installBtn.hidden = true;
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initSosClickToCall();
    initCustomContactsManager();
    initPwaSupport();
  });

  window.MindCareSOS = {
    sanitizeDialNumber,
    validateCustomPhone,
    triggerEmergencyCall,
  };
})();
