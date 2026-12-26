"use strict";

const elements = {
  customerView: document.querySelector("#customer-view"),
  staffView: document.querySelector("#staff-view"),
  navButtons: document.querySelectorAll("[data-view]"),
  chatForm: document.querySelector("#chat-form"),
  chatMessage: document.querySelector("#chat-message"),
  chatMessages: document.querySelector("#chat-messages"),
  chatStatus: document.querySelector("#chat-status"),
  sendMessageButton: document.querySelector("#send-message-button"),
  newChatButton: document.querySelector("#new-chat-button"),
  staffLoginView: document.querySelector("#staff-login-view"),
  staffLoginForm: document.querySelector("#staff-login-form"),
  staffPassword: document.querySelector("#staff-password"),
  staffLoginButton: document.querySelector("#staff-login-button"),
  staffLoginStatus: document.querySelector("#staff-login-status"),
  staffDashboard: document.querySelector("#staff-dashboard"),
  staffStatus: document.querySelector("#staff-status"),
  staffLogoutButton: document.querySelector("#staff-logout-button"),
  refreshStaffButton: document.querySelector("#refresh-staff-button"),
  approvalList: document.querySelector("#approval-list"),
  logSummary: document.querySelector("#log-summary"),
  ticketList: document.querySelector("#ticket-list"),
  refundList: document.querySelector("#refund-list"),
};

let threadId = newThreadId();
let customerRequestPending = false;
let staffRequestPending = false;
let staffDataLoading = false;

function newThreadId() {
  if (typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }

  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0"));
  return [
    hex.slice(0, 4).join(""),
    hex.slice(4, 6).join(""),
    hex.slice(6, 8).join(""),
    hex.slice(8, 10).join(""),
    hex.slice(10, 16).join(""),
  ].join("-");
}

function setStatus(element, message, kind = "") {
  element.textContent = message;
  element.classList.toggle("status-error", kind === "error");
  element.classList.toggle("status-success", kind === "success");
}

function appendMessage(role, text) {
  const message = document.createElement("p");
  message.className = `message message-${role}`;
  message.textContent = text;
  elements.chatMessages.append(message);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

async function requestJson(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    credentials: "same-origin",
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  let payload = {};
  try {
    payload = await response.json();
  } catch {
    payload = {};
  }
  if (!response.ok) {
    const message = payload.error?.message || "The request could not be completed.";
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return payload;
}

function showView(viewName) {
  const showStaff = viewName === "staff";
  elements.customerView.hidden = showStaff;
  elements.staffView.hidden = !showStaff;
  for (const button of elements.navButtons) {
    const active = button.dataset.view === viewName;
    button.classList.toggle("active", active);
    button.setAttribute("aria-current", active ? "page" : "false");
  }
  if (showStaff && !elements.staffDashboard.hidden) {
    void loadStaffData();
  }
}

function resetChat() {
  threadId = newThreadId();
  elements.chatMessages.replaceChildren();
  const welcome = document.createElement("p");
  welcome.className = "welcome-message";
  welcome.textContent = "Welcome to QuickBasket Support. Send a message to get started.";
  elements.chatMessages.append(welcome);
  elements.chatMessage.value = "";
  setStatus(elements.chatStatus, "");
}

async function sendCustomerMessage(event) {
  event.preventDefault();
  const message = elements.chatMessage.value.trim();
  if (!message || customerRequestPending) {
    return;
  }

  appendMessage("customer", message);
  elements.chatMessage.value = "";
  customerRequestPending = true;
  elements.sendMessageButton.disabled = true;
  elements.newChatButton.disabled = true;
  setStatus(elements.chatStatus, "Sending your message...");

  try {
    const result = await requestJson("/chat", {
      method: "POST",
      body: JSON.stringify({ thread_id: threadId, message }),
    });
    if (result.reply !== null) {
      if (typeof result.reply !== "string") {
        throw new Error("The service returned an invalid reply.");
      }
      appendMessage("assistant", result.reply);
      setStatus(elements.chatStatus, "Reply received.", "success");
    } else if (
      Array.isArray(result.pending_approvals)
      && result.pending_approvals.length > 0
    ) {
      appendMessage(
        "assistant",
        "Your request is waiting for review by our support team.",
      );
      setStatus(elements.chatStatus, "Waiting for staff review.");
    } else {
      throw new Error("The service returned an incomplete response.");
    }
  } catch (error) {
    const messageText = error instanceof Error
      ? error.message
      : "Please try sending your message again.";
    setStatus(elements.chatStatus, messageText, "error");
  } finally {
    customerRequestPending = false;
    elements.sendMessageButton.disabled = false;
    elements.newChatButton.disabled = false;
    elements.chatMessage.focus();
  }
}

function showStaffLogin(message = "") {
  elements.staffLoginView.hidden = false;
  elements.staffDashboard.hidden = true;
  setStatus(elements.staffLoginStatus, message, message ? "error" : "");
  elements.staffPassword.focus();
}

function createDetail(label, value) {
  const wrapper = document.createElement("div");
  const term = document.createElement("dt");
  const description = document.createElement("dd");
  term.textContent = label;
  description.textContent = String(value ?? "—");
  wrapper.append(term, description);
  return wrapper;
}

function showEmpty(container, message) {
  const empty = document.createElement("p");
  empty.className = "empty-state";
  empty.textContent = message;
  container.replaceChildren(empty);
}

function renderApprovals(approvals) {
  elements.approvalList.replaceChildren();
  if (approvals.length === 0) {
    showEmpty(elements.approvalList, "There are no pending approvals.");
    return;
  }

  for (const approval of approvals) {
    const card = document.createElement("article");
    card.className = "approval-card";
    const heading = document.createElement("h3");
    heading.textContent = `Conversation ${approval.thread_id}`;
    card.append(heading);

    const form = document.createElement("form");
    form.className = "approval-form";
    const actionInputs = [];

    for (const [index, item] of approval.pending_approvals.entries()) {
      const action = document.createElement("section");
      action.className = "approval-action";
      const actionHeading = document.createElement("h3");
      actionHeading.textContent = item.tool === "issue_refund"
        ? "Refund request"
        : "Staff review";

      const details = document.createElement("dl");
      details.className = "approval-details";
      details.append(
        createDetail("Order", item.order_id),
        createDetail("Item", item.sku),
        createDetail("Reason", item.reason),
        createDetail(
          "Eligibility",
          item.eligible ? `Eligible · PKR ${item.amount}` : item.message,
        ),
      );

      const decisionId = `decision-${approval.thread_id}-${index}`;
      const reasonId = `decision-reason-${approval.thread_id}-${index}`;
      const grid = document.createElement("div");
      grid.className = "decision-grid";

      const decisionField = document.createElement("div");
      decisionField.className = "decision-field";
      const decisionLabel = document.createElement("label");
      decisionLabel.htmlFor = decisionId;
      decisionLabel.textContent = "Decision";
      const decision = document.createElement("select");
      decision.id = decisionId;
      decision.required = true;
      for (const [value, label] of [
        ["", "Choose a decision"],
        ["approve", "Approve"],
        ["reject", "Reject"],
      ]) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = label;
        decision.append(option);
      }
      decisionField.append(decisionLabel, decision);

      const reasonField = document.createElement("div");
      reasonField.className = "decision-field";
      const reasonLabel = document.createElement("label");
      reasonLabel.htmlFor = reasonId;
      reasonLabel.textContent = "Decision reason";
      const reason = document.createElement("textarea");
      reason.id = reasonId;
      reason.required = true;
      reason.rows = 2;
      reasonField.append(reasonLabel, reason);
      grid.append(decisionField, reasonField);
      action.append(actionHeading, details, grid);
      form.append(action);
      actionInputs.push({ decision, reason });
    }

    const status = document.createElement("p");
    status.className = "status-line";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    const submit = document.createElement("button");
    submit.className = "button button-primary";
    submit.type = "submit";
    submit.textContent = "Submit staff decisions";
    form.append(status, submit);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!form.reportValidity() || staffRequestPending) {
        return;
      }
      submit.disabled = true;
      setStatus(status, "Submitting decisions...");
      try {
        await requestJson("/approve", {
          method: "POST",
          body: JSON.stringify({
            thread_id: approval.thread_id,
            decisions: actionInputs.map(({ decision, reason }) => ({
              decision: decision.value,
              reason: reason.value.trim(),
            })),
          }),
        });
        setStatus(status, "Decision recorded.", "success");
        await loadStaffData();
      } catch (error) {
        if (error.status === 401) {
          showStaffLogin("Your staff session expired. Please sign in again.");
          return;
        }
        setStatus(
          status,
          error instanceof Error ? error.message : "The decision was not recorded.",
          "error",
        );
      } finally {
        submit.disabled = false;
      }
    });
    card.append(form);
    elements.approvalList.append(card);
  }
}

function renderRecords(container, records, emptyMessage, titleFor, fields) {
  container.replaceChildren();
  if (records.length === 0) {
    showEmpty(container, emptyMessage);
    return;
  }
  for (const record of records) {
    const card = document.createElement("article");
    card.className = "record-card";
    const title = document.createElement("h3");
    title.textContent = titleFor(record);
    const details = document.createElement("dl");
    details.className = "record-details";
    for (const [label, key] of fields) {
      details.append(createDetail(label, record[key]));
    }
    card.append(title, details);
    container.append(card);
  }
}

function renderSummary(summary) {
  elements.logSummary.replaceChildren();
  for (const [key, value] of Object.entries(summary)) {
    const item = document.createElement("div");
    item.className = "summary-item";
    const term = document.createElement("dt");
    const description = document.createElement("dd");
    term.textContent = key.replaceAll("_", " ");
    description.textContent = String(value);
    item.append(term, description);
    elements.logSummary.append(item);
  }
}

async function loadStaffData() {
  if (staffDataLoading || elements.staffDashboard.hidden) {
    return;
  }
  staffDataLoading = true;
  setStatus(elements.staffStatus, "Loading staff records...");
  try {
    const [approvals, tickets, refunds, summary] = await Promise.all([
      requestJson("/approvals"),
      requestJson("/tickets"),
      requestJson("/refunds"),
      requestJson("/logs/summary"),
    ]);
    renderApprovals(approvals);
    renderRecords(
      elements.ticketList,
      tickets,
      "There are no support tickets.",
      (ticket) => ticket.ticket_id,
      [
        ["Summary", "summary"],
        ["Category", "category"],
        ["Priority", "priority"],
        ["Order", "order_id"],
      ],
    );
    renderRecords(
      elements.refundList,
      refunds,
      "There are no recorded refunds.",
      (refund) => refund.refund_id,
      [
        ["Order", "order_id"],
        ["Item", "sku"],
        ["Reason", "reason"],
        ["Amount", "amount"],
      ],
    );
    renderSummary(summary);
    setStatus(elements.staffStatus, "Staff records are up to date.", "success");
  } catch (error) {
    if (error.status === 401) {
      showStaffLogin("Your staff session expired. Please sign in again.");
    } else {
      setStatus(
        elements.staffStatus,
        error instanceof Error ? error.message : "Staff records could not be loaded.",
        "error",
      );
    }
  } finally {
    staffDataLoading = false;
  }
}

elements.navButtons.forEach((button) => {
  button.addEventListener("click", () => showView(button.dataset.view));
});

elements.chatForm.addEventListener("submit", sendCustomerMessage);
elements.newChatButton.addEventListener("click", resetChat);

elements.staffLoginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (staffRequestPending) {
    return;
  }
  staffRequestPending = true;
  elements.staffLoginButton.disabled = true;
  const password = elements.staffPassword.value;
  elements.staffPassword.value = "";
  setStatus(elements.staffLoginStatus, "Signing in...");
  try {
    await requestJson("/staff/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    });
    elements.staffLoginView.hidden = true;
    elements.staffDashboard.hidden = false;
    setStatus(elements.staffLoginStatus, "");
    await loadStaffData();
  } catch (error) {
    setStatus(
      elements.staffLoginStatus,
      error instanceof Error ? error.message : "Sign-in failed.",
      "error",
    );
  } finally {
    staffRequestPending = false;
    elements.staffLoginButton.disabled = false;
  }
});

elements.refreshStaffButton.addEventListener("click", () => {
  void loadStaffData();
});

elements.staffLogoutButton.addEventListener("click", async () => {
  if (staffRequestPending) {
    return;
  }
  staffRequestPending = true;
  elements.staffLogoutButton.disabled = true;
  try {
    await requestJson("/staff/logout", { method: "POST" });
    showStaffLogin("You have signed out.");
  } catch (error) {
    setStatus(
      elements.staffStatus,
      error instanceof Error ? error.message : "Sign-out failed.",
      "error",
    );
  } finally {
    staffRequestPending = false;
    elements.staffLogoutButton.disabled = false;
  }
});
