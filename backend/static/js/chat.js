(function () {
  const form = document.querySelector("[data-chat-form]");
  if (!form) return;
  const input = form.querySelector("textarea");
  const button = form.querySelector("[data-send]");
  const log = document.querySelector("[data-chat-log]");
  const wait = document.querySelector("[data-waiting]");
  const interval = Number(form.dataset.pollInterval || 8) * 1000;
  const maxWait = Number(form.dataset.pollMax || 600) * 1000;
  const csrf = document.querySelector("meta[name='csrf-token']").content;

  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  document.querySelectorAll("[data-suggestion]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      input.value = chip.dataset.suggestion;
      input.focus();
    });
  });

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || button.disabled) return;
    button.disabled = true;
    appendUser(message);
    input.value = "";
    wait.hidden = false;
    try {
      const body = new FormData(form);
      body.set("message", message);
      const response = await fetch(form.dataset.sendUrl, {
        method: "POST",
        headers: { "X-CSRFToken": csrf, "Accept": "application/json" },
        body: body,
      });
      const data = await response.json();
      wait.hidden = true;
      if (!response.ok) {
        appendStatus(data.detail || "La requête n'a pas abouti.", "error");
        return;
      }
      renderAssistant(data);
      if (data.status === "pending_review" && data.poll_url) startPoll(data.poll_url, data.id);
    } catch (error) {
      wait.hidden = true;
      appendStatus("La réponse du serveur est illisible. Aucune nouvelle demande n'a été relancée automatiquement.", "error");
    } finally {
      button.disabled = false;
    }
  });

  document.querySelectorAll("[data-auto-poll]").forEach(function (node) {
    startPoll(node.dataset.autoPoll, node.dataset.requestId, node);
  });

  function startPoll(url, requestId, existing) {
    const started = Date.now();
    let timer = null;
    const tick = async function () {
      if (document.hidden) return;
      if (Date.now() - started > maxWait) {
        stop();
        appendStatus("Le suivi automatique est terminé. Vous pouvez actualiser manuellement.", "pending_review", existing);
        return;
      }
      const response = await fetch(url, { headers: { "Accept": "application/json" } });
      if (!response.ok) {
        if (response.status === 401 || response.status === 403 || response.status === 404) {
          stop();
          appendStatus("Le suivi de cette demande est indisponible.", "error", existing);
        }
        return;
      }
      const data = await response.json();
      if (data.status === "approved" || data.status === "rejected" || data.status === "answered") {
        stop();
        renderAssistant(data, existing);
      }
    };
    const stop = function () {
      if (timer) clearInterval(timer);
      timer = null;
    };
    timer = setInterval(tick, interval);
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) {
        stop();
      } else if (!timer && Date.now() - started <= maxWait) {
        timer = setInterval(tick, interval);
      }
    });
    window.addEventListener("pagehide", stop);
  }

  function appendUser(text) {
    const article = document.createElement("article");
    article.className = "bubble user";
    article.textContent = text;
    log.appendChild(article);
    article.scrollIntoView({ behavior: "smooth", block: "end" });
  }

  function renderAssistant(data, existing) {
    const article = existing || document.createElement("article");
    article.className = "bubble assistant";
    article.replaceChildren();
    const meta = document.createElement("div");
    meta.className = "muted";
    meta.textContent = label(data.status) + (data.mock ? " · simulation" : "");
    article.appendChild(meta);
    const secret = looksSecret(data);
    if (data.answer_html && !secret) {
      const body = document.createElement("div");
      body.className = "markdown";
      body.innerHTML = data.answer_html;
      article.appendChild(body);
      enhance(body);
    } else if (data.status === "pending_review") {
      article.appendChild(note("Cette réponse est en attente de validation. Son contenu reste masqué."));
    } else if (data.status === "rejected") {
      article.appendChild(note(data.learning_url
        ? "Cette activité n'a pas été validée. Vous pouvez en générer une nouvelle depuis sa page."
        : "La réponse n'a pas été validée."));
    } else if (data.safe_message && !looksSecret({ answer_markdown: data.safe_message, answer_html: "" })) {
      article.appendChild(note(data.safe_message));
    } else if (!data.learning_url) {
      article.appendChild(note("Réponse indisponible."));
    }
    if (data.learning_url) {
      const link = document.createElement("a");
      link.className = "btn";
      link.href = data.learning_url;
      link.textContent = data.learning_label || "Ouvrir l'activité";
      article.appendChild(link);
    }
    if (typeof data.quality_score === "number") {
      const score = document.createElement("p");
      score.className = "muted";
      score.textContent = "Score de qualité IA : " + data.quality_score;
      article.appendChild(score);
    }
    const sources = data.sources || [];
    sources.forEach(function (source) {
      const line = document.createElement("p");
      line.className = "muted";
      line.textContent = "Source : " + source.source + (source.simulated ? " (simulée)" : "");
      article.appendChild(line);
    });
    if (data.answer_html && !secret && sources.length === 0) {
      article.appendChild(note("Aucune source documentaire n'accompagne cette réponse."));
    }
    if (data.answer_markdown && !secret) {
      const copy = document.createElement("button");
      copy.type = "button";
      copy.className = "btn-ghost";
      copy.textContent = "Copier la réponse";
      copy.addEventListener("click", function () { navigator.clipboard.writeText(data.answer_markdown); });
      article.appendChild(copy);
    }
    if (!existing) log.appendChild(article);
  }

  function appendStatus(text, status, existing) {
    renderAssistant({ status: status, safe_message: text, sources: [] }, existing);
  }

  function note(text) {
    const p = document.createElement("p");
    p.textContent = text;
    return p;
  }

  function looksSecret(data) {
    const raw = String((data && data.answer_markdown) || "") + String((data && data.answer_html) || "");
    return raw.indexOf("correct_index") !== -1 || raw.indexOf("\"explanation\"") !== -1;
  }

  function label(status) {
    const names = {
      answered: "Disponible",
      pending_review: "En attente de validation",
      approved: "Approuvé",
      rejected: "Refusé",
      service_unavailable: "Service indisponible",
      error: "Erreur",
    };
    return names[status] || status;
  }

  function enhance(root) {
    root.querySelectorAll("pre").forEach(function (pre) {
      if (pre.querySelector("[data-copy-code]")) return;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn-ghost";
      button.dataset.copyCode = "1";
      button.textContent = "Copier";
      button.addEventListener("click", function () {
        navigator.clipboard.writeText(pre.innerText);
      });
      pre.appendChild(button);
    });
    if (window.renderMathInElement) {
      window.renderMathInElement(root, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false },
          { left: "\\[", right: "\\]", display: true },
        ],
        throwOnError: false,
      });
    }
  }

  document.querySelectorAll(".markdown").forEach(enhance);
  document.querySelectorAll("[data-copy-answer]").forEach(function (button) {
    button.addEventListener("click", function () {
      navigator.clipboard.writeText(button.dataset.copyAnswer);
    });
  });
  document.querySelectorAll("[data-manual-poll]").forEach(function (button) {
    button.addEventListener("click", async function () {
      const response = await fetch(button.dataset.manualPoll, { headers: { Accept: "application/json" } });
      if (!response.ok) return;
      const data = await response.json();
      const card = document.querySelector("[data-request-id='" + data.id + "']");
      renderAssistant(data, card || undefined);
    });
  });
})();
