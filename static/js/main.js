/* ==========================================================================
   MindCare — Global Navigation & Interactive Modules
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  initMobileNav();
  initDailyReminder();
  initHelplineDirectory();
  initAwarenessFilter();
  initMoodSpace();
  initBreathingExercise();
  initPrivateJournal();
  initGroundingChecklist();
  initStigmaCards();
  initPomodoroTimer();
  initAdminTabs();
});

/* -------------------- Daily Positive Reminder -------------------- */
function initDailyReminder() {
  const quoteEl = document.getElementById("dailyReminderText");
  const nextBtn = document.getElementById("newReminderBtn");
  if (!quoteEl || !nextBtn) return;

  const reminders = [
    "You do not have to carry everything at once. One small, gentle step today is enough.",
    "Resting is not falling behind—your mind needs quiet spaces to recover and grow.",
    "Asking for support is a sign of self-respect, not weakness.",
    "Progress in well-being is rarely a straight line; be patient with your own pace.",
    "Even on heavy days, you deserve kindness, patience, and someone willing to listen.",
  ];

  let index = 0;
  nextBtn.addEventListener("click", () => {
    index = (index + 1) % reminders.length;
    quoteEl.textContent = `"${reminders[index]}"`;
  });
}

/* -------------------- Awareness Library Topic Filter -------------------- */
function initAwarenessFilter() {
  const pills = document.querySelectorAll(".awareness-filter-pill");
  const cards = document.querySelectorAll(".awareness-card");
  if (pills.length === 0 || cards.length === 0) return;

  pills.forEach((pill) => {
    pill.addEventListener("click", () => {
      const target = pill.dataset.topic || "All";
      pills.forEach((p) => p.classList.toggle("active", p === pill));
      cards.forEach((card) => {
        const cat = card.dataset.topic || "";
        card.style.display = target === "All" || cat === target ? "flex" : "none";
      });
    });
  });
}

function initMobileNav() {
  const toggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (!toggle || !navLinks) return;

  toggle.addEventListener("click", () => {
    const isOpen = navLinks.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(isOpen));
  });
}

function initHelplineDirectory() {
  const searchInput = document.getElementById("helplineSearch");
  const cards = document.querySelectorAll(".helpline-card");
  const countBadge = document.getElementById("helplineCount");

  if (searchInput && cards.length > 0) {
    searchInput.addEventListener("input", () => {
      const term = searchInput.value.trim().toLowerCase();
      let visible = 0;

      cards.forEach((card) => {
        const text = card.dataset.search || card.textContent.toLowerCase();
        const matches = text.includes(term);
        card.style.display = matches ? "flex" : "none";
        if (matches) visible += 1;
      });

      if (countBadge) {
        countBadge.textContent = `${visible} helpline${visible === 1 ? "" : "s"} shown`;
      }
    });
  }

  document.querySelectorAll(".copy-phone-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const phone = btn.dataset.phone || "";
      if (!phone) return;
      try {
        await navigator.clipboard.writeText(phone);
        const original = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => {
          btn.textContent = original;
        }, 1500);
      } catch {
        window.prompt("Copy helpline number:", phone);
      }
    });
  });
}

/* -------------------- Mood Space Check-In -------------------- */
function initMoodSpace() {
  const chips = document.querySelectorAll(".mood-chip");
  const noteInput = document.getElementById("moodNote");
  const saveBtn = document.getElementById("saveMoodBtn");
  const clearBtn = document.getElementById("clearMoodHistoryBtn");
  const feedbackMsg = document.getElementById("moodFeedbackMsg");
  const sugTitle = document.getElementById("moodSuggestionTitle");
  const sugText = document.getElementById("moodSuggestionText");
  const historyList = document.getElementById("moodHistoryList");
  if (chips.length === 0 || !saveBtn || !historyList) return;

  const STORAGE_KEY = "mindcare_mood_checkins_v1";
  let selectedMood = null;

  function renderHistory() {
    const entries = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    historyList.innerHTML = "";
    if (entries.length === 0) {
      const li = document.createElement("li");
      li.className = "mood-history-empty";
      li.textContent = "No check-ins saved yet on this browser.";
      historyList.appendChild(li);
      return;
    }

    entries.slice(0, 7).forEach((entry) => {
      const li = document.createElement("li");
      li.className = "mood-history-item";

      const left = document.createElement("div");
      const strong = document.createElement("strong");
      strong.textContent = entry.mood;
      left.appendChild(strong);

      if (entry.note) {
        const noteP = document.createElement("div");
        noteP.style.color = "var(--text-muted)";
        noteP.textContent = entry.note;
        left.appendChild(noteP);
      }

      const timeEl = document.createElement("small");
      timeEl.style.color = "var(--text-light)";
      timeEl.style.whiteSpace = "nowrap";
      timeEl.textContent = entry.date;

      li.appendChild(left);
      li.appendChild(timeEl);
      historyList.appendChild(li);
    });
  }

  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      chips.forEach((c) => c.classList.remove("selected"));
      chip.classList.add("selected");
      selectedMood = chip.dataset.mood;

      if (sugTitle && sugText) {
        sugTitle.textContent = `Feeling ${selectedMood} today`;
        sugText.textContent = chip.dataset.tip || "";
      }
      if (feedbackMsg) feedbackMsg.textContent = "";
    });
  });

  saveBtn.addEventListener("click", () => {
    if (!selectedMood) {
      if (feedbackMsg) {
        feedbackMsg.style.color = "var(--pink-accent)";
        feedbackMsg.textContent = "Please choose a mood tile above first.";
      }
      return;
    }

    const entries = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    const now = new Date();
    const formattedDate = now.toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
    }) + " • " + now.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });

    entries.unshift({
      mood: selectedMood,
      note: noteInput ? noteInput.value.trim() : "",
      date: formattedDate,
    });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries.slice(0, 14)));

    if (noteInput) noteInput.value = "";
    if (feedbackMsg) {
      feedbackMsg.style.color = "var(--sage-accent)";
      feedbackMsg.textContent = "Check-in saved privately on your device.";
    }
    renderHistory();
  });

  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      localStorage.removeItem(STORAGE_KEY);
      renderHistory();
      if (feedbackMsg) {
        feedbackMsg.style.color = "var(--text-muted)";
        feedbackMsg.textContent = "Private mood history cleared.";
      }
    });
  }

  renderHistory();
}

function initBreathingExercise() {
  const circle = document.getElementById("breathCircle");
  const statusEl = document.getElementById("breathStatus");
  const startBtn = document.getElementById("breathStart");
  const resetBtn = document.getElementById("breathReset");
  const patternBadge = document.getElementById("breathPatternBadge");
  const patternBtns = document.querySelectorAll(".breath-pattern-btn");
  const cycleCountEl = document.getElementById("breathCycleCount");
  if (!circle || !statusEl || !startBtn || !resetBtn) return;

  let timerId = null;
  let running = false;
  let phaseIndex = 0;
  let completedCycles = 0;
  let pattern = { name: "4-4-6 Calming Breath", inhale: 4, hold: 4, exhale: 6 };

  function getPhases() {
    return [
      { label: "Inhale Gently", className: "inhale", seconds: pattern.inhale },
      { label: "Hold Softly", className: "hold", seconds: pattern.hold },
      { label: "Exhale Slowly", className: "exhale", seconds: pattern.exhale },
    ];
  }

  function resetState() {
    running = false;
    clearInterval(timerId);
    phaseIndex = 0;
    circle.style.transition = "";
    circle.className = "breath-circle";
    circle.textContent = "Ready";
    startBtn.textContent = "Start Breathing";
    statusEl.textContent = `Press Start to inhale for ${pattern.inhale}s, hold for ${pattern.hold}s, and exhale for ${pattern.exhale}s.`;
  }

  function runPhase() {
    if (!running) return;
    const phases = getPhases();
    const phase = phases[phaseIndex];
    circle.style.transition = `transform ${phase.seconds}s ease-in-out, box-shadow ${phase.seconds}s ease-in-out`;
    circle.className = `breath-circle ${phase.className}`;
    let remaining = phase.seconds;
    circle.textContent = `${phase.label} (${remaining}s)`;
    statusEl.textContent = `${phase.label} for ${phase.seconds} seconds...`;

    timerId = setInterval(() => {
      remaining -= 1;
      if (remaining > 0) {
        circle.textContent = `${phase.label} (${remaining}s)`;
      } else {
        clearInterval(timerId);
        if (phaseIndex === phases.length - 1) {
          completedCycles += 1;
          if (cycleCountEl) cycleCountEl.textContent = String(completedCycles);
        }
        phaseIndex = (phaseIndex + 1) % phases.length;
        runPhase();
      }
    }, 1000);
  }

  patternBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      patternBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      pattern = {
        name: btn.dataset.name || "Guided Breath",
        inhale: Number(btn.dataset.inhale) || 4,
        hold: Number(btn.dataset.hold) || 4,
        exhale: Number(btn.dataset.exhale) || 6,
      };
      if (patternBadge) patternBadge.textContent = pattern.name;
      resetState();
    });
  });

  startBtn.addEventListener("click", () => {
    if (running) {
      running = false;
      clearInterval(timerId);
      startBtn.textContent = "Resume Breathing";
      statusEl.textContent = "Paused. Take your time.";
    } else {
      running = true;
      startBtn.textContent = "Pause";
      runPhase();
    }
  });

  resetBtn.addEventListener("click", resetState);
}

function initPrivateJournal() {
  const promptEl = document.getElementById("journalPrompt");
  const newPromptBtn = document.getElementById("newPromptBtn");
  const journalArea = document.getElementById("privateJournalText");
  const saveStatus = document.getElementById("journalSaveStatus");
  const downloadBtn = document.getElementById("downloadJournalBtn");
  const clearBtn = document.getElementById("clearJournalBtn");
  if (!promptEl || !journalArea) return;

  const prompts = [
    "What is one thing weighing on my mind today, and what is one small kindness I can offer myself?",
    "Name three things that went better than expected this week, even small ones.",
    "If a close friend felt the way I feel right now, what kind words would I tell them?",
    "What helped me feel calm or grounded recently, and how can I make 10 minutes for it today?",
    "Which stressor today is within my control, and which part can I gently set down for tonight?",
  ];

  const STORAGE_KEY = "mindcare_private_journal_v1";
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) journalArea.value = saved;

  if (newPromptBtn) {
    newPromptBtn.addEventListener("click", () => {
      const next = prompts[Math.floor(Math.random() * prompts.length)];
      promptEl.textContent = next;
    });
  }

  journalArea.addEventListener("input", () => {
    localStorage.setItem(STORAGE_KEY, journalArea.value);
    if (saveStatus) saveStatus.textContent = "Saved locally on this device only.";
  });

  if (downloadBtn) {
    downloadBtn.addEventListener("click", () => {
      const content = `MindCare Quiet Corner Reflection\nPrompt: ${promptEl.textContent.trim()}\n\n${journalArea.value}`;
      const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "mindcare-reflection.txt";
      link.click();
      URL.revokeObjectURL(url);
    });
  }

  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      journalArea.value = "";
      localStorage.removeItem(STORAGE_KEY);
      if (saveStatus) saveStatus.textContent = "Cleared from this browser.";
    });
  }
}

function initGroundingChecklist() {
  const boxes = document.querySelectorAll(".grounding-check");
  const progressEl = document.getElementById("groundingProgress");
  const resetBtn = document.getElementById("resetGroundingBtn");
  if (boxes.length === 0 || !progressEl) return;

  const updateProgress = () => {
    const checked = Array.from(boxes).filter((b) => b.checked).length;
    progressEl.textContent =
      checked === boxes.length
        ? "Completed! Notice how your breathing and surroundings feel right now."
        : `${checked} of ${boxes.length} grounding steps checked`;
  };

  boxes.forEach((box) => box.addEventListener("change", updateProgress));

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      boxes.forEach((box) => {
        box.checked = false;
      });
      updateProgress();
    });
  }
}

function initStigmaCards() {
  const cards = document.querySelectorAll(".myth-card");
  if (cards.length === 0) return;

  cards.forEach((card) => {
    const btn = card.querySelector(".toggle-fact-btn");
    if (!btn) return;
    btn.addEventListener("click", () => {
      const revealed = card.classList.toggle("revealed");
      btn.textContent = revealed ? "Hide Fact" : "Reveal Fact";
    });
  });

  const revealAllBtn = document.getElementById("revealAllFacts");
  if (revealAllBtn) {
    let allShown = false;
    revealAllBtn.addEventListener("click", () => {
      allShown = !allShown;
      cards.forEach((card) => {
        card.classList.toggle("revealed", allShown);
        const btn = card.querySelector(".toggle-fact-btn");
        if (btn) btn.textContent = allShown ? "Hide Fact" : "Reveal Fact";
      });
      revealAllBtn.textContent = allShown ? "Hide All Facts" : "Reveal All Facts";
    });
  }
}

function initPomodoroTimer() {
  const display = document.getElementById("pomodoroDisplay");
  const modeLabel = document.getElementById("pomodoroMode");
  const startBtn = document.getElementById("pomodoroStart");
  const breakBtn = document.getElementById("pomodoroBreak");
  const resetBtn = document.getElementById("pomodoroReset");
  if (!display || !startBtn || !breakBtn || !resetBtn) return;

  let secondsLeft = 25 * 60;
  let intervalId = null;

  function render() {
    const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
    const secs = String(secondsLeft % 60).padStart(2, "0");
    display.textContent = `${mins}:${secs}`;
  }

  function stopTimer() {
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
  }

  startBtn.addEventListener("click", () => {
    if (intervalId) {
      stopTimer();
      startBtn.textContent = "Resume Focus";
      return;
    }
    startBtn.textContent = "Pause";
    intervalId = setInterval(() => {
      if (secondsLeft > 0) {
        secondsLeft -= 1;
        render();
      } else {
        stopTimer();
        startBtn.textContent = "Start Focus (25m)";
        if (modeLabel) modeLabel.textContent = "Session complete! Step away, stretch, and hydrate for 5 minutes.";
      }
    }, 1000);
  });

  breakBtn.addEventListener("click", () => {
    stopTimer();
    secondsLeft = 5 * 60;
    if (modeLabel) modeLabel.textContent = "5-Minute Mindful Break";
    startBtn.textContent = "Start Break Timer";
    render();
  });

  resetBtn.addEventListener("click", () => {
    stopTimer();
    secondsLeft = 25 * 60;
    if (modeLabel) modeLabel.textContent = "25-Minute Calm Study Block";
    startBtn.textContent = "Start Focus (25m)";
    render();
  });

  render();
}

function initAdminTabs() {
  const tabButtons = document.querySelectorAll("[data-admin-tab]");
  const tabPanels = document.querySelectorAll("[data-admin-panel]");
  if (tabButtons.length === 0 || tabPanels.length === 0) return;

  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.adminTab;
      tabButtons.forEach((b) => b.classList.toggle("active", b === btn));
      tabPanels.forEach((panel) => {
        panel.style.display = panel.dataset.adminPanel === target ? "block" : "none";
      });
    });
  });
}
