/**
 * Cor ad Cor — Phase 2 Frontend Controller
 * Connects daily liturgical sources, FAISS Catechism citations, and the Companion reflections.
 */

const state = {
  date: new Date().toISOString().slice(0, 10),
  offline: false,
  hasLiveKeys: false,
  liturgy: null,
  cccCitations: [],
  reflections: {
    daily: "",
    checkin: "",
    examen: "",
    lectio: "",
  },
  speakingTarget: null,
  checkinHistory: [],
  timerSeconds: 180,
  timerRemaining: 180,
  timerInterval: null,
  rosaryDecade: 1,
  rosaryBead: 0, // 0=Our Father, 1..10=Hail Marys, 11=Glory Be
  calendarYear: null,
  calendarMonth: null,
  novenaTemplates: [],
  rosaryMysteries: [],
  memoryEntries: [],
  prayers: [],
  lastScripture: null,
  cccPlan: null,
  ntPlan: null,
  examination: null,
  walkthroughStep: 0,
  rosarySet: "",
  novenas: [],
  intentions: [],
  rhythm: null,
  streak: null,
  prayerEntries: [],
  calendarObligations: {},
  verse: null,
};

const ROSARY_PRAYERS = {
  ourFather:
    "Our Father, who art in heaven, hallowed be thy name; thy kingdom come; thy will be done on earth as it is in heaven. Give us this day our daily bread; and forgive us our trespasses as we forgive those who trespass against us; and lead us not into temptation, but deliver us from evil. Amen.",
  hailMary:
    "Hail Mary, full of grace, the Lord is with thee. Blessed art thou among women, and blessed is the fruit of thy womb, Jesus. Holy Mary, Mother of God, pray for us sinners, now and at the hour of our death. Amen.",
  gloryBe:
    "Glory be to the Father, and to the Son, and to the Holy Spirit. As it was in the beginning, is now, and ever shall be, world without end. Amen.",
  fatima:
    "O my Jesus, forgive us our sins, save us from the fires of hell; lead all souls to heaven, especially those in most need of thy mercy.",
  hailHolyQueen:
    "Hail, holy Queen, Mother of mercy, our life, our sweetness, and our hope. To thee do we cry, poor banished children of Eve. To thee do we send up our sighs, mourning and weeping in this valley of tears. Turn then, most gracious advocate, thine eyes of mercy toward us, and after this our exile, show unto us the blessed fruit of thy womb, Jesus. O clement, O loving, O sweet Virgin Mary. Amen.",
};

const els = {
  dateInput: document.getElementById("liturgy-date"),
  offlineToggle: document.getElementById("offline-toggle"),
  engineStatus: document.getElementById("engine-status"),
  themeToggle: document.getElementById("theme-toggle"),
  colorDot: document.getElementById("liturgy-color-dot"),
  season: document.getElementById("liturgy-season"),
  celebration: document.getElementById("liturgy-celebration"),
  sourceTag: document.getElementById("liturgy-source-tag"),
  readingsList: document.getElementById("readings-list"),
  saintBody: document.getElementById("saint-body"),
  cccList: document.getElementById("ccc-list"),
  rosaryWeekdayEyebrow: document.getElementById("rosary-weekday-eyebrow"),
  rosarySetTitle: document.getElementById("rosary-set-title"),
  rosaryList: document.getElementById("rosary-list"),
  prayersList: document.getElementById("prayers-list"),
  scriptureForm: document.getElementById("scripture-form"),
  scriptureInput: document.getElementById("scripture-input"),
  scriptureResult: document.getElementById("scripture-result"),
  stationsList: document.getElementById("stations-list"),
  divineMercyList: document.getElementById("divine-mercy-list"),
  holyHourList: document.getElementById("holy-hour-list"),
  bookmarksImportInput: document.getElementById("bookmarks-import-input"),
  examinationNote: document.getElementById("examination-note"),
  examinationHowTo: document.getElementById("examination-how-to"),
  examinationList: document.getElementById("examination-list"),
  actOfContrition: document.getElementById("act-of-contrition"),
  confessionalGuide: document.getElementById("confessional-guide"),
  intentionForm: document.getElementById("intention-form"),
  intentionInput: document.getElementById("intention-input"),
  intentionsList: document.getElementById("intentions-list"),
  intentionsCount: document.getElementById("intentions-count"),
  btnSettings: document.getElementById("btn-settings"),
  settingsPanel: document.getElementById("settings-panel"),
  reducedMotionToggle: document.getElementById("reduced-motion-toggle"),
  btnInstallApp: document.getElementById("btn-install-app"),
  btnResetPrefs: document.getElementById("btn-reset-prefs"),
  ttsVoiceSelect: document.getElementById("tts-voice-select"),
  offlineCacheStatus: document.getElementById("offline-cache-status"),
  btnClearOfflineCache: document.getElementById("btn-clear-offline-cache"),
  btnPrepareOffline: document.getElementById("btn-prepare-offline"),
  dataSummaryStatus: document.getElementById("data-summary-status"),
  btnWipeAllData: document.getElementById("btn-wipe-all-data"),
  verseOfDayText: document.getElementById("verse-of-day-text"),
  verseOfDayRef: document.getElementById("verse-of-day-ref"),
  verseOfDayActions: document.getElementById("verse-of-day-actions"),
  btnCopyVerse: document.getElementById("btn-copy-verse"),
  btnVerseCard: document.getElementById("btn-verse-card"),
  dayTimeline: document.getElementById("day-timeline"),
  btnBuildConfession: document.getElementById("btn-build-confession"),
  btnClearConfessionDraft: document.getElementById("btn-clear-confession-draft"),
  confessionDraftWrap: document.getElementById("confession-draft-wrap"),
  confessionDraft: document.getElementById("confession-draft"),
  btnCopyConfessionDraft: document.getElementById("btn-copy-confession-draft"),
  bibleBookSelect: document.getElementById("bible-book-select"),
  bibleChapterInput: document.getElementById("bible-chapter-input"),
  biblePrevChapter: document.getElementById("bible-prev-chapter"),
  bibleNextChapter: document.getElementById("bible-next-chapter"),
  btnOpenChapter: document.getElementById("btn-open-chapter"),
  rosaryPrayer: document.getElementById("rosary-prayer"),
  memorySearchInput: document.getElementById("memory-search-input"),
  bookmarksSearchInput: document.getElementById("bookmarks-search-input"),
  reminderStatus: document.getElementById("reminder-status"),
  cccPlanProgressLabel: document.getElementById("ccc-plan-progress-label"),
  cccPlanProgressBar: document.getElementById("ccc-plan-progress-bar"),
  cccPlanSummary: document.getElementById("ccc-plan-summary"),
  cccPlanList: document.getElementById("ccc-plan-list"),
  btnToggleCccPlan: document.getElementById("btn-toggle-ccc-plan"),
  btnCccPlanToday: document.getElementById("btn-ccc-plan-today"),
  saintsSearchForm: document.getElementById("saints-search-form"),
  saintsSearchInput: document.getElementById("saints-search-input"),
  saintsSearchResults: document.getElementById("saints-search-results"),
  litaniesList: document.getElementById("litanies-list"),
  todayGlanceDate: document.getElementById("today-glance-date"),
  todayGlanceGrid: document.getElementById("today-glance-grid"),
  sevenSorrowsList: document.getElementById("seven-sorrows-list"),
  cccSearchForm: document.getElementById("ccc-search-form"),
  cccSearchInput: document.getElementById("ccc-search-input"),
  tabDaily: document.getElementById("tab-daily"),
  tabCheckin: document.getElementById("tab-checkin"),
  tabExamen: document.getElementById("tab-examen"),
  tabConfession: document.getElementById("tab-confession"),
  tabLectio: document.getElementById("tab-lectio"),
  panelDaily: document.getElementById("panel-daily"),
  panelCheckin: document.getElementById("panel-checkin"),
  panelExamen: document.getElementById("panel-examen"),
  panelConfession: document.getElementById("panel-confession"),
  panelLectio: document.getElementById("panel-lectio"),
  btnGenerateDaily: document.getElementById("btn-generate-daily"),
  btnPreviewDaily: document.getElementById("btn-preview-daily"),
  dailyTelemetry: document.getElementById("daily-telemetry"),
  dailyProviderPill: document.getElementById("daily-provider-pill"),
  dailyReflectionBody: document.getElementById("daily-reflection-body"),
  checkinForm: document.getElementById("checkin-form"),
  checkinInput: document.getElementById("checkin-input"),
  checkinRemember: document.getElementById("checkin-remember"),
  btnSubmitCheckin: document.getElementById("btn-submit-checkin"),
  btnPreviewCheckin: document.getElementById("btn-preview-checkin"),
  btnResetCheckin: document.getElementById("btn-reset-checkin"),
  checkinTelemetry: document.getElementById("checkin-telemetry"),
  checkinProviderPill: document.getElementById("checkin-provider-pill"),
  checkinReflectionBody: document.getElementById("checkin-reflection-body"),
  examenForm: document.getElementById("examen-form"),
  examenGratitude: document.getElementById("examen-gratitude"),
  examenConsolation: document.getElementById("examen-consolation"),
  examenDesolation: document.getElementById("examen-desolation"),
  examenRemember: document.getElementById("examen-remember"),
  btnSubmitExamen: document.getElementById("btn-submit-examen"),
  btnPreviewExamen: document.getElementById("btn-preview-examen"),
  examenTelemetry: document.getElementById("examen-telemetry"),
  examenProviderPill: document.getElementById("examen-provider-pill"),
  examenReflectionBody: document.getElementById("examen-reflection-body"),
  memorySummaryTitle: document.getElementById("memory-summary-title"),
  memoryThemesBar: document.getElementById("memory-themes-bar"),
  memoryEntriesList: document.getElementById("memory-entries-list"),
  btnClearMemory: document.getElementById("btn-clear-memory"),
  confessionForm: document.getElementById("confession-form"),
  confessionFocus: document.getElementById("confession-focus"),
  btnSubmitConfession: document.getElementById("btn-submit-confession"),
  btnPreviewConfession: document.getElementById("btn-preview-confession"),
  confessionTelemetry: document.getElementById("confession-telemetry"),
  confessionProviderPill: document.getElementById("confession-provider-pill"),
  confessionReflectionBody: document.getElementById("confession-reflection-body"),
  btnCopyConfession: document.getElementById("btn-copy-confession"),
  btnPrintConfession: document.getElementById("btn-print-confession"),
  lectioForm: document.getElementById("lectio-form"),
  lectioPhrase: document.getElementById("lectio-phrase"),
  btnSubmitLectio: document.getElementById("btn-submit-lectio"),
  btnPreviewLectio: document.getElementById("btn-preview-lectio"),
  lectioTelemetry: document.getElementById("lectio-telemetry"),
  lectioProviderPill: document.getElementById("lectio-provider-pill"),
  lectioReflectionBody: document.getElementById("lectio-reflection-body"),
  timerDisplay: document.getElementById("timer-display"),
  btnTimerToggle: document.getElementById("btn-timer-toggle"),
  btnTimerReset: document.getElementById("btn-timer-reset"),
  timerStatus: document.getElementById("timer-status"),
  marianAntiphonTitle: document.getElementById("marian-antiphon-title"),
  marianAntiphonText: document.getElementById("marian-antiphon-text"),
  bookmarksTitle: document.getElementById("bookmarks-title"),
  bookmarksList: document.getElementById("bookmarks-list"),
  btnListenReadings: document.getElementById("btn-listen-readings"),
  cccCountHint: document.getElementById("ccc-count-hint"),
  journalImportInput: document.getElementById("journal-import-input"),
  calendarMonthTitle: document.getElementById("calendar-month-title"),
  calendarList: document.getElementById("calendar-list"),
  calendarPrev: document.getElementById("calendar-prev"),
  calendarNext: document.getElementById("calendar-next"),
  calendarThisMonth: document.getElementById("calendar-this-month"),
  calendarRegionNote: document.getElementById("calendar-region-note"),
  offlineBadge: document.getElementById("offline-badge"),
  novenaForm: document.getElementById("novena-form"),
  novenaTemplate: document.getElementById("novena-template"),
  novenaIntention: document.getElementById("novena-intention"),
  novenaTemplateDescription: document.getElementById("novena-template-description"),
  novenasList: document.getElementById("novenas-list"),
  novenasCount: document.getElementById("novenas-count"),
  beadDecadeLabel: document.getElementById("bead-decade-label"),
  beadStepLabel: document.getElementById("bead-step-label"),
  beadRow: document.getElementById("bead-row"),
  btnNextBead: document.getElementById("btn-next-bead"),
  btnResetBeads: document.getElementById("btn-reset-beads"),
  btnListenRosary: document.getElementById("btn-listen-rosary"),
  btnMp3Rosary: document.getElementById("btn-mp3-rosary"),
  btnMp3Readings: document.getElementById("btn-mp3-readings"),
  btnCopyReadings: document.getElementById("btn-copy-readings"),
  novenaCustomTitle: document.getElementById("novena-custom-title"),
  novenaCustomPrayer: document.getElementById("novena-custom-prayer"),
  rhythmStrip: document.getElementById("rhythm-strip"),
  rhythmTitle: document.getElementById("rhythm-title"),
  streakBanner: document.getElementById("streak-banner"),
  milestonesList: document.getElementById("milestones-list"),
  prayerJournalForm: document.getElementById("prayer-journal-form"),
  prayerJournalTitle: document.getElementById("prayer-journal-title"),
  prayerJournalText: document.getElementById("prayer-journal-text"),
  prayerJournalAnswered: document.getElementById("prayer-journal-answered"),
  prayerJournalCount: document.getElementById("prayer-journal-count"),
  prayerJournalList: document.getElementById("prayer-journal-list"),
  fullBackupInput: document.getElementById("full-backup-input"),
  ntPlanProgressLabel: document.getElementById("nt-plan-progress-label"),
  ntPlanProgressBar: document.getElementById("nt-plan-progress-bar"),
  ntPlanSummary: document.getElementById("nt-plan-summary"),
  ntPlanChapters: document.getElementById("nt-plan-chapters"),
  btnToggleNtPlan: document.getElementById("btn-toggle-nt-plan"),
  prayerFilter: document.getElementById("prayer-filter"),
  shortcutsDialog: document.getElementById("shortcuts-dialog"),
  btnShortcuts: document.getElementById("btn-shortcuts"),
  btnCloseShortcuts: document.getElementById("btn-close-shortcuts"),
  btnSearch: document.getElementById("btn-search"),
  searchDialog: document.getElementById("search-dialog"),
  btnCloseSearch: document.getElementById("btn-close-search"),
  globalSearchInput: document.getElementById("global-search-input"),
  globalSearchResults: document.getElementById("global-search-results"),
  prayerRuleList: document.getElementById("prayer-rule-list"),
  prayerRuleProgress: document.getElementById("prayer-rule-progress"),
  prayerRuleInput: document.getElementById("prayer-rule-input"),
  btnSavePrayerRule: document.getElementById("btn-save-prayer-rule"),
  btnResetPrayerRule: document.getElementById("btn-reset-prayer-rule"),
  reviewTitle: document.getElementById("review-title"),
  reviewStats: document.getElementById("review-stats"),
  reviewThemes: document.getElementById("review-themes"),
  reviewClosing: document.getElementById("review-closing"),
  walkthroughProgress: document.getElementById("walkthrough-progress"),
  walkthroughTitle: document.getElementById("walkthrough-title"),
  walkthroughBody: document.getElementById("walkthrough-body"),
  walkthroughBack: document.getElementById("walkthrough-back"),
  walkthroughNext: document.getElementById("walkthrough-next"),
  customPrayerForm: document.getElementById("custom-prayer-form"),
  customPrayerTitle: document.getElementById("custom-prayer-title"),
  customPrayerText: document.getElementById("custom-prayer-text"),
  customPrayersList: document.getElementById("custom-prayers-list"),
  btnHourPrayer: document.getElementById("btn-hour-prayer"),
  hourPrayerDrawer: document.getElementById("hour-prayer-drawer"),
  hourCanticleEyebrow: document.getElementById("hour-canticle-eyebrow"),
  hourCanticleTitle: document.getElementById("hour-canticle-title"),
  hourCanticleText: document.getElementById("hour-canticle-text"),
  hourDevotionTitle: document.getElementById("hour-devotion-title"),
  hourDevotionText: document.getElementById("hour-devotion-text"),
};

const PREF_PREFIX = "cac:";

const prefs = {
  get(key, fallback = null) {
    try {
      const raw = localStorage.getItem(PREF_PREFIX + key);
      return raw === null ? fallback : JSON.parse(raw);
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(PREF_PREFIX + key, JSON.stringify(value));
    } catch {
      // Private mode or full storage: preferences are best-effort.
    }
  },
  remove(key) {
    try {
      localStorage.removeItem(PREF_PREFIX + key);
    } catch {
      // Ignore storage errors.
    }
  },
};

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("toast-leave");
    setTimeout(() => toast.remove(), 300);
  }, 3200);
}

function applyPreferences() {
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  const theme = prefs.get("theme", prefersDark ? "dark" : "light");
  document.documentElement.dataset.theme = theme;
  if (els.themeToggle) {
    els.themeToggle.textContent = theme === "dark" ? "Morning Light" : "Evening Vigil";
  }

  const scale = prefs.get("fontScale", "normal");
  document.documentElement.dataset.fontScale = scale;
  document.querySelectorAll(".font-scale-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.fontScale === scale);
  });

  const prefersReduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const reduced = Boolean(prefs.get("reducedMotion", prefersReduced));
  document.documentElement.dataset.reducedMotion = reduced ? "true" : "false";
  if (els.reducedMotionToggle) els.reducedMotionToggle.checked = reduced;

  if (els.ttsVoiceSelect) {
    els.ttsVoiceSelect.value = prefs.get("ttsVoice", "");
  }
}

function enableTabKeyboard(selector) {
  const tabs = Array.from(document.querySelectorAll(selector));
  tabs.forEach((tab, index) => {
    tab.addEventListener("keydown", (event) => {
      if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
      event.preventDefault();
      let nextIndex = index;
      if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
      else if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
      else if (event.key === "Home") nextIndex = 0;
      else if (event.key === "End") nextIndex = tabs.length - 1;
      tabs[nextIndex].focus();
      tabs[nextIndex].click();
    });
  });
}

async function shareText(title, text) {
  if (navigator.share) {
    try {
      await navigator.share({ title, text });
      return;
    } catch (err) {
      if (err && err.name === "AbortError") return;
    }
  }
  try {
    await navigator.clipboard.writeText(text);
    showToast("Copied to clipboard.", "success");
  } catch {
    showToast("Could not share or copy automatically.", "error");
  }
}

async function downloadVoiceNote(text, filename) {
  const payload = { text };
  const voice = prefs.get("ttsVoice", "");
  if (voice) payload.voice = voice;
  const res = await fetch("/api/v1/audio/voice-note", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Could not synthesize the MP3 voice-note.");
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function wrapCanvasText(ctx, text, x, y, maxWidth, lineHeight, maxLines) {
  const words = text.split(/\s+/);
  let line = "";
  let lines = 0;
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (ctx.measureText(candidate).width > maxWidth && line) {
      ctx.fillText(line, x, y);
      y += lineHeight;
      lines += 1;
      line = word;
      if (lines >= maxLines) return y;
    } else {
      line = candidate;
    }
  }
  if (line) {
    ctx.fillText(line, x, y);
    y += lineHeight;
  }
  return y;
}

async function downloadQuoteCard(markdownText, dateLabel) {
  const canvas = document.createElement("canvas");
  canvas.width = 1080;
  canvas.height = 1080;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const gradient = ctx.createLinearGradient(0, 0, 0, 1080);
  gradient.addColorStop(0, "#faf7f2");
  gradient.addColorStop(1, "#f1e4d3");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 1080, 1080);

  ctx.strokeStyle = "#b08946";
  ctx.lineWidth = 4;
  ctx.strokeRect(52, 52, 976, 976);

  ctx.textAlign = "center";
  ctx.fillStyle = "#7c3f1d";
  ctx.font = "700 34px Georgia, serif";
  ctx.fillText("COR AD COR", 540, 150);
  ctx.fillStyle = "#a08456";
  ctx.font = "italic 24px Georgia, serif";
  ctx.fillText("Heart speaks to heart", 540, 192);

  const excerpt = markdownText
    .replace(/\[(CCC[^\]]*|[^\]]+)\]/g, "")
    .replace(/[#*_>`]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 320);
  ctx.fillStyle = "#1f1c18";
  ctx.font = "34px Georgia, serif";
  wrapCanvasText(ctx, excerpt, 540, 320, 800, 54, 10);

  ctx.fillStyle = "#a08456";
  ctx.font = "22px Georgia, serif";
  ctx.fillText(dateLabel, 540, 970);

  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  if (!blob) return;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `cor_ad_cor_quote_${dateLabel}.png`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function speakText(text, button = null) {
  if (!("speechSynthesis" in window)) {
    showToast("Speech is not supported in this browser. Try Download MP3 instead.", "error");
    return;
  }
  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    if (button && button.dataset.speaking === "true") {
      button.dataset.speaking = "false";
      button.textContent = "Listen";
      return;
    }
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 0.92;
  if (button) {
    button.dataset.speaking = "true";
    button.textContent = "Stop";
    utterance.onend = () => {
      button.dataset.speaking = "false";
      button.textContent = "Listen";
    };
  }
  window.speechSynthesis.speak(utterance);
}

/**
 * Tiny IndexedDB cache for GET API responses. When the network is unavailable,
 * the last successful response for the same resource is served instead.
 */
const offlineCache = {
  dbPromise: null,
  open() {
    if (!("indexedDB" in window)) return Promise.resolve(null);
    if (!this.dbPromise) {
      this.dbPromise = new Promise((resolve) => {
        const request = indexedDB.open("cor-ad-cor-cache", 1);
        request.onupgradeneeded = () => {
          const db = request.result;
          if (!db.objectStoreNames.contains("responses")) {
            db.createObjectStore("responses");
          }
        };
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => resolve(null);
      });
    }
    return this.dbPromise;
  },
  async get(key) {
    const db = await this.open();
    if (!db) return null;
    return new Promise((resolve) => {
      const request = db.transaction("responses", "readonly").objectStore("responses").get(key);
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => resolve(null);
    });
  },
  async set(key, value) {
    const db = await this.open();
    if (!db) return;
    return new Promise((resolve) => {
      const tx = db.transaction("responses", "readwrite");
      tx.objectStore("responses").put(value, key);
      tx.oncomplete = () => resolve();
      tx.onerror = () => resolve();
    });
  },
  async count() {
    const db = await this.open();
    if (!db) return 0;
    return new Promise((resolve) => {
      const request = db.transaction("responses", "readonly").objectStore("responses").count();
      request.onsuccess = () => resolve(request.result || 0);
      request.onerror = () => resolve(0);
    });
  },
  async clear() {
    const db = await this.open();
    if (!db) return;
    return new Promise((resolve) => {
      const tx = db.transaction("responses", "readwrite");
      tx.objectStore("responses").clear();
      tx.oncomplete = () => resolve();
      tx.onerror = () => resolve();
    });
  },
};

async function refreshOfflineCacheStatus() {
  if (!els.offlineCacheStatus) return;
  const count = await offlineCache.count();
  els.offlineCacheStatus.textContent = `${count} saved response${count === 1 ? "" : "s"}`;
}

function cacheKeyFor(url) {
  const parsed = new URL(url, window.location.origin);
  parsed.searchParams.delete("offline");
  return parsed.pathname + parsed.search;
}

function showOfflineBadge() {
  if (els.offlineBadge) els.offlineBadge.hidden = false;
}

async function cachedJson(url) {
  const key = cacheKeyFor(url);
  try {
    const res = await fetch(url);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Request failed (${res.status})`);
    }
    await offlineCache.set(key, { savedAt: Date.now(), data });
    if (els.offlineBadge) els.offlineBadge.hidden = true;
    return data;
  } catch (err) {
    const cached = await offlineCache.get(key);
    if (cached) {
      showOfflineBadge();
      return cached.data;
    }
    throw err;
  }
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

/**
 * Render markdown-lite prose and convert bracketed citations like [CCC §2729], [Gospel], [First Reading], [Saint]
 * into interactive buttons that highlight the corresponding source card in the left column.
 */
function renderReflectionHtml(markdownText) {
  const escaped = escapeHtml(markdownText);
  const withCitations = escaped.replace(
    /\[(CCC\s*§?\s*\d+|First Reading|Reading 1|Second Reading|Reading 2|Responsorial Psalm|Psalm|Gospel|Saint)\]/gi,
    (match, inner) => {
      const normalized = inner.trim();
      const isCcc = /^ccc/i.test(normalized);
      const pillClass = isCcc ? "pill-ccc" : "pill-scripture";
      return `<button type="button" class="citation-pill ${pillClass}" data-cite="${escapeHtml(normalized)}">${escapeHtml(match)}</button>`;
    }
  );

  const lines = withCitations.split(/\r?\n/);
  const htmlParts = [];
  let inList = false;

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      if (inList) {
        htmlParts.push("</ul>");
        inList = false;
      }
      continue;
    }

    if (line.startsWith("### ")) {
      if (inList) {
        htmlParts.push("</ul>");
        inList = false;
      }
      htmlParts.push(`<h3>${ formatInlineMarkdown(line.slice(4)) }</h3>`);
    } else if (line.startsWith("> ")) {
      if (inList) {
        htmlParts.push("</ul>");
        inList = false;
      }
      htmlParts.push(`<blockquote>${ formatInlineMarkdown(line.slice(2)) }</blockquote>`);
    } else if (line.startsWith("- ") || /^\d+\.\s+/.test(line)) {
      if (!inList) {
        htmlParts.push("<ul>");
        inList = true;
      }
      const itemText = line.replace(/^(-|\d+\.)\s+/, "");
      htmlParts.push(`<li>${ formatInlineMarkdown(itemText) }</li>`);
    } else {
      if (inList) {
        htmlParts.push("</ul>");
        inList = false;
      }
      htmlParts.push(`<p>${ formatInlineMarkdown(line) }</p>`);
    }
  }
  if (inList) {
    htmlParts.push("</ul>");
  }
  return htmlParts.join("\n");
}

function formatInlineMarkdown(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>");
}

function highlightElement(targetEl) {
  if (!targetEl) return;
  if (targetEl.tagName === "DETAILS") {
    targetEl.open = true;
  }
  targetEl.scrollIntoView({ behavior: "smooth", block: "center" });
  targetEl.classList.add("source-highlight");
  setTimeout(() => targetEl.classList.remove("source-highlight"), 2200);
}

function switchSourceTab(target) {
  document.querySelectorAll(".source-tab").forEach((btn) => {
    const active = btn.dataset.sourceTab === target;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
    btn.tabIndex = active ? 0 : -1;
  });
  document.querySelectorAll(".source-pane").forEach((pane) => {
    pane.hidden = pane.dataset.sourcePane !== target;
  });
  prefs.set("sourceTab", target);
}

async function handleCitationClick(event) {
  const pill = event.target.closest(".citation-pill");
  if (!pill) return;
  const cite = (pill.dataset.cite || "").toLowerCase();

  if (cite.startsWith("ccc")) {
    switchSourceTab("catechism");
    const numMatch = cite.match(/\d+/);
    if (numMatch) {
      const paraNum = numMatch[0];
      let card = document.getElementById(`ccc-card-${paraNum}`);
      if (!card) {
        try {
          const res = await fetch(`/api/v1/ccc/${paraNum}`);
          if (res.ok) {
            const item = await res.json();
            const merged = [
              item,
              ...state.cccCitations.filter((c) => Number(c.paragraph) !== Number(item.paragraph)),
            ];
            renderCccList(merged);
            card = document.getElementById(`ccc-card-${paraNum}`);
          }
        } catch {
          // Fall back to scrolling to Catechism card
        }
      }
      highlightElement(card || document.getElementById("source-ccc"));
      return;
    }
    highlightElement(document.getElementById("source-ccc"));
    return;
  }

  switchSourceTab("readings");
  if (cite === "saint") {
    highlightElement(document.getElementById("source-saint"));
    return;
  }

  const readingItems = document.querySelectorAll(".reading-item");
  for (const item of readingItems) {
    const label = (item.dataset.label || "").toLowerCase();
    if (
      (cite.includes("first") && (label.includes("first") || label.includes("reading 1"))) ||
      (cite.includes("second") && (label.includes("second") || label.includes("reading 2"))) ||
      (cite.includes("psalm") && label.includes("psalm")) ||
      (cite.includes("gospel") && label.includes("gospel")) ||
      label.includes(cite)
    ) {
      highlightElement(item);
      return;
    }
  }
}

function renderLiturgy(liturgy) {
  state.liturgy = liturgy;
  els.season.textContent = liturgy.season || "Ordinary Time";
  els.celebration.textContent = liturgy.celebration_title || "Daily Mass";
  els.colorDot.dataset.colour = (liturgy.colour || "white").toLowerCase();
  els.sourceTag.textContent =
    liturgy.source === "live"
      ? "Source: Vatican News & CalAPI (Live)"
      : "Source: Offline Liturgical Fixture";

  // Readings
  if (!liturgy.readings || liturgy.readings.length === 0) {
    els.readingsList.innerHTML = `<p class="muted-placeholder">No readings available for this date.</p>`;
  } else {
    els.readingsList.innerHTML = liturgy.readings
      .map(
        (r, idx) => `
        <details class="reading-item" data-label="${escapeHtml(r.label)}" ${idx === liturgy.readings.length - 1 ? "open" : ""}>
          <summary>
            <span>${escapeHtml(r.label)}</span>
            <span class="reading-citation">${escapeHtml(r.citation)}</span>
          </summary>
          <div class="reading-text">${escapeHtml(r.text)}</div>
        </details>
      `
      )
      .join("");
  }

  // Saint + optional Papal Reflection from Vatican News
  const papalHtml = liturgy.papal_reflection
    ? `<div style="margin-top:0.85rem; padding-top:0.75rem; border-top:1px solid var(--border-color);">
         <div class="panel-eyebrow" style="margin-bottom:0.25rem;">Words of the Popes (Vatican News)</div>
         <p style="margin:0; font-family:var(--font-serif); font-size:0.9rem; font-style:italic;">${escapeHtml(liturgy.papal_reflection.slice(0, 420))}${liturgy.papal_reflection.length > 420 ? "…" : ""}</p>
       </div>`
    : "";

  if (liturgy.saint && liturgy.saint.title) {
    const meta = [liturgy.saint.rank, liturgy.saint.colour ? `Color: ${liturgy.saint.colour}` : ""]
      .filter(Boolean)
      .join(" • ");
    els.saintBody.innerHTML = `
      <h3 class="saint-title">${escapeHtml(liturgy.saint.title)}</h3>
      ${meta ? `<div class="saint-meta">${escapeHtml(meta)}</div>` : ""}
      <p style="margin:0; font-size:0.93rem;">${escapeHtml(liturgy.saint.summary)}</p>
      ${papalHtml}
    `;
  } else {
    els.saintBody.innerHTML = `<p class="muted-placeholder">Ferial weekday in ${escapeHtml(liturgy.season)}.</p>${papalHtml}`;
  }
}

function renderCccList(citations) {
  state.cccCitations = citations || [];
  if (state.cccCitations.length === 0) {
    els.cccList.innerHTML = `<p class="muted-placeholder">No Catechism paragraphs matched.</p>`;
    return;
  }
  els.cccList.innerHTML = state.cccCitations
    .map(
      (item) => `
      <div class="ccc-item" id="ccc-card-${item.paragraph}">
        <div class="ccc-item-header">
          <span class="ccc-badge">${escapeHtml(item.citation)}</span>
          <span class="ccc-section-title">${escapeHtml(item.section)}</span>
        </div>
        <p class="ccc-text">${escapeHtml(item.text)}</p>
      </div>
    `
    )
    .join("");
}

function formatProviderBadge(llm, verification = null) {
  let base = "Pastoral Safety Guardrail";
  if (llm) {
    base =
      llm.provider === "preview"
        ? "Preview Mode (Citation-Grounded Template)"
        : `Served by ${llm.provider.toUpperCase()} (${llm.key_slot || llm.model})`;
  }
  if (verification && verification.cited_paragraphs && verification.cited_paragraphs.length > 0) {
    const ok = verification.verified_paragraphs.length;
    const total = verification.cited_paragraphs.length;
    const mark = verification.all_valid ? "✓" : "⚠";
    return `${base} • ${mark} ${ok}/${total} CCC citations verified`;
  }
  return base;
}

async function checkEngineHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    const groqCount = data.groq_keys_configured || 0;
    const hasGemini = Boolean(data.gemini_fallback_configured);
    state.hasLiveKeys = groqCount > 0 || hasGemini;

    if (els.cccCountHint && data.ccc_paragraphs_indexed) {
      els.cccCountHint.textContent = `${data.ccc_paragraphs_indexed.toLocaleString()} paragraphs indexed`;
    }

    if (els.reminderStatus) {
      els.reminderStatus.textContent = data.reminders_configured
        ? "Daily Telegram reminders are on"
        : "Set REMINDER_MORNING_TIME / REMINDER_EVENING_TIME in .env";
    }

    if (state.hasLiveKeys) {
      els.engineStatus.textContent = `Groq (${groqCount} key${groqCount === 1 ? "" : "s"})${hasGemini ? " + Gemini Fallback" : ""}`;
      els.engineStatus.classList.add("ready");
    } else {
      els.engineStatus.textContent = "Preview Mode (Add .env keys for live AI)";
      els.engineStatus.classList.remove("ready");
    }
  } catch {
    els.engineStatus.textContent = "Server unreachable";
  }
}

function openGlobalSearch() {
  if (!els.searchDialog) return;
  if (typeof els.searchDialog.showModal === "function") els.searchDialog.showModal();
  else els.searchDialog.hidden = false;
  els.globalSearchInput?.focus();
}

function renderTodayGlance() {
  if (!els.todayGlanceGrid) return;
  const chips = [];
  const liturgy = state.liturgy;
  if (liturgy) {
    chips.push({
      label: `${liturgy.season} • ${liturgy.celebration_title}`,
      source: "readings",
      tone: "liturgy",
      title: "Today's readings and saint",
    });
  }

  const obligation = state.calendarObligations[state.date];
  if (obligation) {
    const bits = [];
    if (obligation.is_holy_day) bits.push(`Holy Day: ${obligation.holy_day_title}`);
    if (obligation.is_fasting) bits.push("Fast & Abstain");
    else if (obligation.is_abstinence) bits.push("Abstain");
    if (bits.length) {
      chips.push({
        label: bits.join(" • "),
        source: "calendar",
        tone: "obligation",
        title: obligation.note || "Canonical obligation",
      });
    }
  }

  if (state.rosarySet) {
    chips.push({
      label: `Rosary: ${state.rosarySet}`,
      source: "devotions",
      tone: "devotion",
      title: "Today's Rosary mysteries",
    });
  }
  if (state.cccPlan) {
    chips.push({
      label: `CCC Day ${state.cccPlan.day_number}`,
      source: "catechism",
      tone: "plan",
      title: `CCC §${state.cccPlan.start_paragraph}–${state.cccPlan.end_paragraph}`,
    });
  }
  if (state.ntPlan && (state.ntPlan.chapters || []).length) {
    chips.push({
      label: `NT: ${state.ntPlan.chapters.join(", ")}`,
      source: "readings",
      tone: "plan",
      title: "New Testament reading",
    });
  }

  const activeNovena = (state.novenas || []).find((n) => n.status === "active");
  if (activeNovena) {
    chips.push({
      label: `Novena: ${activeNovena.title} (Day ${activeNovena.days_completed}/9)`,
      source: "devotions",
      tone: "devotion",
      title: "Active novena",
    });
  }

  const openIntentions = (state.intentions || []).filter((i) => i.status === "open").length;
  if (openIntentions) {
    chips.push({
      label: `${openIntentions} intention${openIntentions === 1 ? "" : "s"}`,
      source: "devotions",
      tone: "intention",
      title: "Open prayer intentions",
    });
  }

  if (state.rhythm) {
    chips.push({
      label: `${state.rhythm.active_days}/${state.rhythm.window_days} days prayed`,
      mode: "confession",
      tone: "rhythm",
      title: "Gentle prayer rhythm",
    });
  }

  if (els.todayGlanceDate) els.todayGlanceDate.textContent = state.date;
  els.todayGlanceGrid.innerHTML = chips.length
    ? chips
        .map(
          (chip) => `
        <button
          type="button"
          class="glance-chip glance-${chip.tone}"
          ${chip.source ? `data-glance-source="${chip.source}"` : ""}
          ${chip.mode ? `data-glance-mode="${chip.mode}"` : ""}
          title="${escapeHtml(chip.title)}"
        >${escapeHtml(chip.label)}</button>`
        )
        .join("")
    : `<span class="muted-placeholder">Loading today's essentials...</span>`;
}

async function loadVerseAndTimeline() {
  try {
    const params = new URLSearchParams({
      date: state.date,
      offline: String(state.offline),
    });
    const [verse, timeline] = await Promise.all([
      cachedJson(`/api/v1/day/verse?${params}`),
      cachedJson(`/api/v1/day/timeline?${params}`),
    ]);
    state.verse = verse;
    if (els.verseOfDayText) els.verseOfDayText.textContent = `“${verse.text}”`;
    if (els.verseOfDayRef) els.verseOfDayRef.textContent = verse.reference;
    if (els.verseOfDayActions) els.verseOfDayActions.hidden = false;

    if (els.dayTimeline) {
      els.dayTimeline.innerHTML = (timeline.moments || [])
        .map(
          (m) => `
          <div class="timeline-item ${m.is_now ? "now" : ""} ${m.is_next ? "next" : ""}">
            <span class="timeline-time">${escapeHtml(m.time_label)}</span>
            <div>
              <strong>${escapeHtml(m.label)}${m.is_now ? " — now" : m.is_next ? " — next" : ""}</strong>
              <p style="margin:0.15rem 0 0;">${escapeHtml(m.suggestion)}</p>
            </div>
          </div>`
        )
        .join("");
    }
  } catch {
    // Non-blocking
  }
}

async function refreshDataSummary() {
  if (!els.dataSummaryStatus) return;
  try {
    const data = await fetch("/api/v1/data/summary").then((r) => r.json());
    els.dataSummaryStatus.textContent = `${data.total} items on this device`;
  } catch {
    // Non-blocking
  }
}

async function loadLiturgyContext() {
  const params = new URLSearchParams({
    date: state.date,
    offline: String(state.offline),
  });
  // Start date-dependent secondary loads immediately; they do not depend on the
  // (often slow, externally fetched) readings request finishing first.
  const secondaryLoads = Promise.all([loadCalendarMonth(), loadCccPlan(), loadNtPlan()]);
  try {
    const [liturgyData, rosaryData] = await Promise.all([
      cachedJson(`/api/v1/liturgy?${params}`),
      cachedJson(`/api/v1/rosary?${new URLSearchParams({ date: state.date })}`),
    ]);
    renderLiturgy(liturgyData.liturgy);
    renderSeasonGuide(liturgyData.season_guide);
    renderCccList(liturgyData.ccc_citations);
    renderRosary(rosaryData);
    await loadHourPrayer(liturgyData.liturgy?.season || "Ordinary Time");
  } catch {
    if (els.readingsList) {
      els.readingsList.innerHTML = `<p class="muted-placeholder">Readings are unavailable offline until this day has been opened once online.</p>`;
    }
    if (els.saintBody) {
      els.saintBody.innerHTML = `<p class="muted-placeholder">Saint information is unavailable offline.</p>`;
    }
  }
  await Promise.all([secondaryLoads, loadVerseAndTimeline()]);
  renderTodayGlance();
}

function shiftCalendarMonth(delta) {
  if (!state.calendarYear) {
    const [y, m] = state.date.split("-").map(Number);
    state.calendarYear = y;
    state.calendarMonth = m;
  }
  let year = state.calendarYear;
  let month = state.calendarMonth + delta;
  if (month < 1) {
    month = 12;
    year -= 1;
  } else if (month > 12) {
    month = 1;
    year += 1;
  }
  state.calendarYear = year;
  state.calendarMonth = month;
  loadCalendarMonth();
}

async function loadCalendarMonth() {
  if (!els.calendarList) return;
  const [fallbackYear, fallbackMonth] = state.date.split("-").map(Number);
  if (!state.calendarYear) state.calendarYear = fallbackYear;
  if (!state.calendarMonth) state.calendarMonth = fallbackMonth;
  const y = state.calendarYear;
  const m = state.calendarMonth;
  try {
    const params = new URLSearchParams({
      year: String(y),
      month: String(m),
      offline: String(state.offline),
    });
    const data = await cachedJson(`/api/v1/calendar?${params}`);
    state.calendarObligations = {};
    (data.days || []).forEach((day) => {
      if (day.obligations) state.calendarObligations[day.date] = day.obligations;
    });
    renderTodayGlance();
    if (els.calendarMonthTitle) {
      els.calendarMonthTitle.textContent = `${data.month_name} ${data.year} — Saints & Feasts`;
    }
    if (els.calendarRegionNote) {
      els.calendarRegionNote.textContent = data.region_note || "";
    }
    // Sundays, solemnities/feasts, memorials, obligation days, and the selected date.
    const highlights = (data.days || []).filter(
      (d) =>
        d.is_major ||
        d.date === state.date ||
        (d.rank || "").includes("memorial") ||
        d.obligations
    );
    els.calendarList.innerHTML = highlights
      .map((d) => {
        const ob = d.obligations || null;
        const badges = [];
        if (ob && ob.is_holy_day) {
          badges.push(
            `<span class="calendar-badge badge-holy" title="${escapeHtml(ob.holy_day_title)}">Holy Day</span>`
          );
        }
        if (ob && ob.is_fasting) {
          badges.push(`<span class="calendar-badge badge-fast" title="${escapeHtml(ob.note)}">Fast &amp; Abstain</span>`);
        } else if (ob && ob.is_abstinence) {
          badges.push(`<span class="calendar-badge badge-abstain" title="${escapeHtml(ob.note)}">Abstain</span>`);
        }
        return `
        <button type="button" class="calendar-row ${d.date === state.date ? "active-day" : ""}" data-cal-date="${escapeHtml(d.date)}">
          <span class="liturgy-dot" data-colour="${escapeHtml(d.colour || "green")}"></span>
          <span class="calendar-date-label">${escapeHtml(d.weekday)} ${d.day}</span>
          <span style="flex:1;">${escapeHtml(d.title)}</span>
          ${badges.join("")}
        </button>
      `;
      })
      .join("");
  } catch {
    els.calendarList.innerHTML = `<p class="muted-placeholder">This month is unavailable offline until it has been opened once online.</p>`;
  }
}

function renderRosary(rosary) {
  if (!els.rosaryList || !rosary) return;
  els.rosaryWeekdayEyebrow.textContent = `${rosary.weekday} Rosary`;
  els.rosarySetTitle.textContent = rosary.mystery_set;
  state.rosaryMysteries = rosary.mysteries || [];
  state.rosarySet = rosary.mystery_set || "";
  renderTodayGlance();
  // Refresh the guided prayer now that the decade mysteries are available.
  renderRosaryBeads();
  els.rosaryList.innerHTML = (rosary.mysteries || [])
    .map(
      (m) => `
      <details class="reading-item">
        <summary>
          <span>${m.number}. ${escapeHtml(m.title)}</span>
          <span class="reading-citation">${escapeHtml(m.fruit)}</span>
        </summary>
        <div class="reading-text" style="font-family:var(--font-sans); font-size:0.88rem;">
          <div style="color:var(--text-muted); margin-bottom:0.35rem;">
            ${escapeHtml(m.scripture)} &bull;
            <button type="button" class="citation-pill pill-ccc" data-cite="CCC §${m.ccc_paragraph}">[CCC §${m.ccc_paragraph}]</button>
          </div>
          <div>${escapeHtml(m.intention)}</div>
          <button type="button" class="btn-ghost btn-pray-decade" data-decade="${m.number}" style="margin-top:0.5rem;">
            Pray This Decade
          </button>
        </div>
      </details>
    `
    )
    .join("");
}

async function generateDailyBriefing({ demo = false } = {}) {
  const useDemo = demo || !state.hasLiveKeys;
  els.btnGenerateDaily.disabled = true;
  els.btnPreviewDaily.disabled = true;
  els.dailyReflectionBody.innerHTML = `<p class="muted-placeholder">Preparing today's liturgical reflection...</p>`;

  const params = new URLSearchParams({
    date: state.date,
    offline: String(state.offline),
    demo: String(useDemo),
  });

  // Use Server-Sent Events (/api/v1/daily/stream) for progressive token/chunk rendering
  if (typeof EventSource !== "undefined") {
    await new Promise((resolve) => {
      let streamedText = "";
      const es = new EventSource(`/api/v1/daily/stream?${params}`);

      es.addEventListener("context", (evt) => {
        const data = JSON.parse(evt.data);
        renderLiturgy(data.liturgy);
        renderCccList(data.ccc_citations);
      });

      es.addEventListener("chunk", (evt) => {
        const data = JSON.parse(evt.data);
        streamedText += data.delta || "";
        els.dailyReflectionBody.innerHTML = renderReflectionHtml(streamedText);
      });

      es.addEventListener("done", (evt) => {
        const data = JSON.parse(evt.data);
        renderLiturgy(data.liturgy);
        renderCccList(data.ccc_citations);
        state.reflections.daily = data.reflection;
        els.dailyTelemetry.hidden = false;
        els.dailyProviderPill.textContent = formatProviderBadge(
          data.llm,
          data.citation_verification
        );
        els.dailyReflectionBody.innerHTML = renderReflectionHtml(data.reflection);
        es.close();
        resolve();
      });

      es.addEventListener("error", async (evt) => {
        es.close();
        if (!streamedText) {
          // If the network dropped, prefer the last cached briefing for this date.
          const cached = await cachedJson(`/api/v1/daily?${params}`).catch(() => null);
          if (cached) {
            renderLiturgy(cached.liturgy);
            renderCccList(cached.ccc_citations);
            state.reflections.daily = cached.reflection;
            els.dailyTelemetry.hidden = false;
            els.dailyProviderPill.textContent = formatProviderBadge(
              cached.llm,
              cached.citation_verification
            );
            els.dailyReflectionBody.innerHTML = renderReflectionHtml(cached.reflection);
            resolve();
            return;
          }
          let msg = "Failed to stream daily reflection.";
          try {
            if (evt.data) msg = JSON.parse(evt.data).detail || msg;
          } catch {
            // ignore
          }
          els.dailyReflectionBody.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(msg)}</p></div>`;
        }
        resolve();
      });
    });

    els.btnGenerateDaily.disabled = false;
    els.btnPreviewDaily.disabled = false;
    return;
  }

  try {
    const data = await cachedJson(`/api/v1/daily?${params}`);
    renderLiturgy(data.liturgy);
    renderCccList(data.ccc_citations);
    state.reflections.daily = data.reflection;
    els.dailyTelemetry.hidden = false;
    els.dailyProviderPill.textContent = formatProviderBadge(data.llm, data.citation_verification);
    els.dailyReflectionBody.innerHTML = renderReflectionHtml(data.reflection);
  } catch (err) {
    els.dailyReflectionBody.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(err.message)}</p></div>`;
  } finally {
    els.btnGenerateDaily.disabled = false;
    els.btnPreviewDaily.disabled = false;
  }
}

async function loadHourPrayer(season) {
  if (!els.btnHourPrayer) return;
  try {
    const hour = new Date().getHours();
    const params = new URLSearchParams({ hour: String(hour), season: season || "Ordinary Time" });
    const hp = await cachedJson(`/api/v1/hours?${params}`);
    els.btnHourPrayer.textContent = hp.label || "Hour Prayer";
    els.hourCanticleEyebrow.textContent = `${hp.label} • ${hp.canticle_citation}`;
    els.hourCanticleTitle.textContent = hp.canticle_title;
    els.hourCanticleText.textContent = hp.canticle_text;
    els.hourDevotionTitle.textContent = hp.marian_devotion_title;
    els.hourDevotionText.textContent = hp.marian_devotion_text;
  } catch {
    // Non-blocking
  }
}

async function consumePostSseStream({
  url,
  payload,
  bodyEl,
  telemetryEl,
  pillEl,
  targetKey,
  onDoneExtra,
}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok || !res.body) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || "Could not complete reflection stream.");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let streamedText = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() || "";

    for (const block of blocks) {
      const eventMatch = block.match(/^event:\s*(\S+)/m);
      const dataMatch = block.match(/^data:\s*(.+)$/m);
      if (!eventMatch || !dataMatch) continue;
      const evtName = eventMatch[1];
      const evtData = JSON.parse(dataMatch[1]);

      if (evtName === "context") {
        renderCccList(evtData.ccc_citations);
      } else if (evtName === "chunk") {
        streamedText += evtData.delta || "";
        bodyEl.innerHTML = renderReflectionHtml(streamedText);
      } else if (evtName === "done") {
        renderCccList(evtData.ccc_citations);
        if (targetKey) {
          state.reflections[targetKey] = evtData.reflection;
        }
        telemetryEl.hidden = false;
        pillEl.textContent = formatProviderBadge(evtData.llm, evtData.citation_verification);
        const rendered = renderReflectionHtml(evtData.reflection);
        bodyEl.innerHTML = evtData.crisis_escalated
          ? `<div class="crisis-alert-card">${rendered}</div>`
          : rendered;
        if (onDoneExtra) {
          await onDoneExtra(evtData);
        }
      } else if (evtName === "error") {
        throw new Error(evtData.detail || "Streaming error.");
      }
    }
  }
}

async function submitCheckin({ demo = false } = {}) {
  const message = els.checkinInput.value.trim();
  if (message.length < 2) {
    els.checkinInput.focus();
    return;
  }
  const useDemo = demo || !state.hasLiveKeys;
  els.btnSubmitCheckin.disabled = true;
  els.btnPreviewCheckin.disabled = true;
  els.checkinReflectionBody.innerHTML = `<p class="muted-placeholder">Sitting prayerfully with what you shared and today's readings...</p>`;

  try {
    await consumePostSseStream({
      url: "/api/v1/checkin/stream",
      payload: {
        message,
        date: state.date,
        offline: state.offline,
        demo: useDemo,
        remember: Boolean(els.checkinRemember && els.checkinRemember.checked),
        history: state.checkinHistory.slice(-6),
      },
      bodyEl: els.checkinReflectionBody,
      telemetryEl: els.checkinTelemetry,
      pillEl: els.checkinProviderPill,
      targetKey: "checkin",
      onDoneExtra: async (evtData) => {
        if (!evtData.crisis_escalated) {
          state.checkinHistory.push({ role: "user", content: message });
          state.checkinHistory.push({ role: "assistant", content: evtData.reflection });
          if (els.btnResetCheckin) els.btnResetCheckin.hidden = false;
          els.checkinInput.value = "";
          els.checkinInput.placeholder =
            "Reply to the companion's question or share what stirred in you...";
        }
        await loadSeasonMemory();
      },
    });
  } catch (err) {
    els.checkinReflectionBody.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(err.message)}</p></div>`;
  } finally {
    els.btnSubmitCheckin.disabled = false;
    els.btnPreviewCheckin.disabled = false;
  }
}

async function submitExamen({ demo = false } = {}) {
  const gratitude = (els.examenGratitude.value || "").trim() || (demo ? "Quiet moments of grace today" : "");
  const consolation = (els.examenConsolation.value || "").trim() || (demo ? "Listening patiently to a colleague" : "");
  const desolation = (els.examenDesolation.value || "").trim() || (demo ? "Feeling tired and impatient by evening" : "");

  if (!gratitude && !consolation && !desolation) {
    els.examenGratitude.focus();
    return;
  }

  const useDemo = demo || !state.hasLiveKeys;
  els.btnSubmitExamen.disabled = true;
  els.btnPreviewExamen.disabled = true;
  els.examenReflectionBody.innerHTML = `<p class="muted-placeholder">Gathering the day in stillness with today's Word...</p>`;

  try {
    await consumePostSseStream({
      url: "/api/v1/examen/stream",
      payload: {
        gratitude,
        consolation,
        desolation,
        date: state.date,
        offline: state.offline,
        demo: useDemo,
        remember: Boolean(els.examenRemember && els.examenRemember.checked),
      },
      bodyEl: els.examenReflectionBody,
      telemetryEl: els.examenTelemetry,
      pillEl: els.examenProviderPill,
      targetKey: "examen",
      onDoneExtra: async () => {
        await loadSeasonMemory();
      },
    });
  } catch (err) {
    els.examenReflectionBody.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(err.message)}</p></div>`;
  } finally {
    els.btnSubmitExamen.disabled = false;
    els.btnPreviewExamen.disabled = false;
  }
}

async function loadSeasonMemory(search) {
  const query = search === undefined ? (els.memorySearchInput?.value || "").trim() : search;
  try {
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    const data = await cachedJson(`/api/v1/memory${params.toString() ? `?${params}` : ""}`);
    const total = data.total_entries || 0;
    const days = data.distinct_days || 0;
    const rhythm = days > 0 ? ` • ${days} day${days === 1 ? "" : "s"} prayed` : "";
    els.memorySummaryTitle.textContent = `Season Memory — ${data.season || "Ordinary Time"} (${total} reflection${total === 1 ? "" : "s"}${rhythm})`;

    if (!data.top_themes || data.top_themes.length === 0) {
      els.memoryThemesBar.innerHTML = `<span class="muted-placeholder">No recurring themes recorded yet. Save a Check-In or Evening Examen to track season patterns.</span>`;
    } else {
      els.memoryThemesBar.innerHTML = data.top_themes
        .map((t) => `<span class="theme-badge">${escapeHtml(t.theme)} &times;${t.count}</span>`)
        .join("");
    }

    state.memoryEntries = data.recent_entries || [];
    if (state.memoryEntries.length === 0) {
      els.memoryEntriesList.innerHTML = "";
    } else {
      els.memoryEntriesList.innerHTML = state.memoryEntries
        .map((e) => {
          const summary =
            e.entry_type === "examen"
              ? `Examen: ${e.desolation || e.consolation || e.user_note}`
              : `Check-In: ${e.user_note}`;
          return `
            <div class="memory-entry-item">
              <span class="memory-entry-summary">${escapeHtml(summary.slice(0, 120))}</span>
              <span class="memory-entry-meta">${escapeHtml(e.liturgical_date)} &bull; ${escapeHtml(e.entry_type)}</span>
              <button type="button" class="btn-ghost btn-edit-memory" data-entry-id="${e.id}" title="Edit this saved reflection">
                Edit
              </button>
              <button type="button" class="btn-ghost btn-forget-memory" data-entry-id="${e.id}" title="Delete this saved reflection">
                Forget
              </button>
            </div>
          `;
        })
        .join("");
    }
  } catch {
    // Non-blocking
  }
}

async function loadRhythm() {
  if (!els.rhythmStrip) return;
  try {
    const data = await cachedJson("/api/v1/rhythm");
    state.rhythm = data;
    renderTodayGlance();
    if (els.rhythmTitle) {
      els.rhythmTitle.textContent = `Last ${data.window_days} days — ${data.active_days} with prayer`;
    }
    els.rhythmStrip.innerHTML = (data.days || [])
      .map(
        (day) => `
        <span
          class="rhythm-day ${day.active ? "active" : ""}"
          title="${escapeHtml(day.date)}${day.sources.length ? ` • ${escapeHtml(day.sources.join(", "))}` : ""}"
        >
          <span class="rhythm-dot"></span>
          <span class="rhythm-label">${escapeHtml(day.weekday.slice(0, 1))}</span>
        </span>`
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

async function loadStreaks() {
  if (!els.streakBanner) return;
  try {
    const data = await cachedJson("/api/v1/streaks");
    state.streak = data;
    const current = data.current_streak;
    const longest = data.longest_streak;
    const next = data.next_milestone;
    els.streakBanner.textContent =
      current > 0
        ? `Current: ${current} day${current === 1 ? "" : "s"} • Longest: ${longest} day${longest === 1 ? "" : "s"}` +
          (next ? ` • Next milestone: ${next} days` : " • Every milestone reached")
        : `Longest: ${longest} day${longest === 1 ? "" : "s"} • Today is a fresh beginning` +
          (next ? ` • Next milestone: ${next} days` : "");

    if (els.milestonesList) {
      els.milestonesList.innerHTML = (data.milestones || [])
        .map(
          (m) => `
          <span class="theme-badge milestone-badge ${m.reached ? "reached" : ""}" title="${escapeHtml(m.title)}">
            ${m.reached ? "★" : "☆"} ${m.days} days
          </span>`
        )
        .join("");
    }
  } catch {
    // Non-blocking
  }
}

async function loadPrayerRule() {
  if (!els.prayerRuleList) return;
  try {
    const data = await cachedJson(`/api/v1/prayer-rule?date=${encodeURIComponent(state.date)}`);
    if (els.prayerRuleProgress) {
      els.prayerRuleProgress.textContent = `${data.done} / ${data.total} today`;
    }
    els.prayerRuleList.innerHTML = (data.practices || [])
      .map((practice) => {
        const checked = (data.completed || []).includes(practice);
        return `
          <label class="rule-item ${checked ? "done" : ""}">
            <input type="checkbox" data-practice="${escapeHtml(practice)}" ${checked ? "checked" : ""} />
            <span>${escapeHtml(practice)}</span>
          </label>`;
      })
      .join("");
    if (els.prayerRuleInput) els.prayerRuleInput.value = (data.practices || []).join("\n");
  } catch {
    // Non-blocking
  }
}

async function savePrayerRule(practices) {
  const res = await fetch("/api/v1/prayer-rule", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ practices }),
  });
  if (res.ok) {
    await loadPrayerRule();
    showToast("Prayer rule saved.", "success");
  } else {
    showToast("Could not save the prayer rule.", "error");
  }
}

async function loadAnnualReview() {
  if (!els.reviewStats) return;
  try {
    const year = Number((state.date || "").slice(0, 4)) || new Date().getFullYear();
    const data = await cachedJson(`/api/v1/review?year=${year}`);
    if (els.reviewTitle) els.reviewTitle.textContent = `${year} in Review`;
    const stats = [
      ["Reflections", data.reflections],
      ["Days in prayer", data.active_days],
      ["Longest streak", data.longest_streak],
      ["Graces recorded", data.graces],
      ["Intentions answered", data.answered_intentions],
      ["Bookmarks", data.bookmarks],
      ["Novenas completed", data.novenas_completed],
      ["Milestones", (data.milestones_reached || []).length],
    ];
    els.reviewStats.innerHTML = stats
      .map(
        ([label, value]) => `
        <div class="review-stat">
          <strong>${Number(value)}</strong>
          <span>${escapeHtml(label)}</span>
        </div>`
      )
      .join("");
    els.reviewThemes.innerHTML = (data.top_themes || []).length
      ? (data.top_themes || [])
          .map((t) => `<span class="theme-badge">${escapeHtml(t.theme)} &times;${t.count}</span>`)
          .join("")
      : `<span class="muted-placeholder">No recurring themes recorded this year yet.</span>`;
    if (els.reviewClosing) els.reviewClosing.textContent = data.closing || "";
  } catch {
    // Non-blocking
  }
}

async function runGlobalSearch() {
  if (!els.globalSearchResults) return;
  const q = (els.globalSearchInput?.value || "").trim();
  if (q.length < 2) {
    els.globalSearchResults.innerHTML = `<p class="muted-placeholder">Type at least two characters to search your saved data.</p>`;
    return;
  }
  try {
    const data = await cachedJson(`/api/v1/search?q=${encodeURIComponent(q)}`);
    const results = data.results || [];
    els.globalSearchResults.innerHTML = results.length
      ? results
          .map(
            (item) => `
          <div class="search-result-item">
            <div class="search-result-title">
              <span class="theme-badge">${escapeHtml(item.kind)}</span>
              <strong>${escapeHtml(item.title)}</strong>
              <span class="memory-entry-meta">${escapeHtml(item.date)}</span>
            </div>
            <p>${escapeHtml(item.excerpt)}</p>
          </div>`
          )
          .join("")
      : `<p class="muted-placeholder">Nothing matched "${escapeHtml(q)}".</p>`;
  } catch {
    els.globalSearchResults.innerHTML = `<p class="muted-placeholder">Search is unavailable offline right now.</p>`;
  }
}

async function loadPrayerJournal() {
  if (!els.prayerJournalList) return;
  try {
    const data = await cachedJson("/api/v1/prayer-journal");
    state.prayerEntries = data.entries || [];
    if (els.prayerJournalCount) {
      els.prayerJournalCount.textContent = `${state.prayerEntries.length} saved`;
    }
    els.prayerJournalList.innerHTML = state.prayerEntries.length
      ? state.prayerEntries
          .map(
            (entry) => `
          <details class="reading-item">
            <summary>
              <span>${entry.is_answered ? "★ " : ""}${escapeHtml(entry.title)}</span>
              <span class="reading-citation">${escapeHtml(entry.date)} &bull; ${escapeHtml(entry.category)}</span>
            </summary>
            <div class="reading-text">
              <p style="margin:0 0 0.5rem; white-space:pre-line;">${escapeHtml(entry.text)}</p>
              <button type="button" class="btn-ghost btn-delete-prayer-entry" data-id="${entry.id}">
                Remove
              </button>
            </div>
          </details>`
          )
          .join("")
      : `<p class="muted-placeholder">No graces recorded yet. Write down one small thing you noticed God do.</p>`;
  } catch {
    // Non-blocking
  }
}

async function clearSeasonMemory() {
  await fetch("/api/v1/memory", { method: "DELETE" });
  await loadSeasonMemory();
}

async function submitConfessionPrep({ demo = false } = {}) {
  const focus_area = (els.confessionFocus.value || "").trim();
  const useDemo = demo || !state.hasLiveKeys;
  els.btnSubmitConfession.disabled = true;
  els.btnPreviewConfession.disabled = true;
  els.confessionReflectionBody.innerHTML = `<p class="muted-placeholder">Preparing a gentle Examination of Conscience from your season patterns and the Catechism...</p>`;

  try {
    await consumePostSseStream({
      url: "/api/v1/confession-prep/stream",
      payload: {
        focus_area,
        date: state.date,
        offline: state.offline,
        demo: useDemo,
      },
      bodyEl: els.confessionReflectionBody,
      telemetryEl: els.confessionTelemetry,
      pillEl: els.confessionProviderPill,
      targetKey: null,
    });
  } catch (err) {
    els.confessionReflectionBody.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(err.message)}</p></div>`;
  } finally {
    els.btnSubmitConfession.disabled = false;
    els.btnPreviewConfession.disabled = false;
  }
}

function switchTab(target) {
  const tabs = [
    ["daily", els.tabDaily, els.panelDaily],
    ["checkin", els.tabCheckin, els.panelCheckin],
    ["examen", els.tabExamen, els.panelExamen],
    ["confession", els.tabConfession, els.panelConfession],
    ["lectio", els.tabLectio, els.panelLectio],
  ];
  for (const [name, tabEl, panelEl] of tabs) {
    if (!tabEl || !panelEl) continue;
    const active = name === target;
    tabEl.classList.toggle("active", active);
    tabEl.setAttribute("aria-selected", String(active));
    tabEl.tabIndex = active ? 0 : -1;
    panelEl.hidden = !active;
  }
  prefs.set("modeTab", target);
  if (target === "confession") {
    loadSeasonMemory();
    loadRhythm();
    loadPrayerRule();
    loadStreaks();
    loadAnnualReview();
  }
}

async function submitLectioDivina({ demo = false } = {}) {
  const selected_phrase = (els.lectioPhrase.value || "").trim();
  const useDemo = demo || !state.hasLiveKeys;
  els.btnSubmitLectio.disabled = true;
  els.btnPreviewLectio.disabled = true;
  els.lectioReflectionBody.innerHTML = `<p class="muted-placeholder">Preparing today's four-step Lectio Divina...</p>`;

  try {
    await consumePostSseStream({
      url: "/api/v1/lectio/stream",
      payload: {
        selected_phrase,
        date: state.date,
        offline: state.offline,
        demo: useDemo,
      },
      bodyEl: els.lectioReflectionBody,
      telemetryEl: els.lectioTelemetry,
      pillEl: els.lectioProviderPill,
      targetKey: "lectio",
    });
  } catch (err) {
    els.lectioReflectionBody.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(err.message)}</p></div>`;
  } finally {
    els.btnSubmitLectio.disabled = false;
    els.btnPreviewLectio.disabled = false;
  }
}

function playGentleChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(528, ctx.currentTime);
    gain.gain.setValueAtTime(0.001, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.18, ctx.currentTime + 0.08);
    gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 2.4);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 2.5);
  } catch {
    // Non-blocking
  }
}

function renderTimer() {
  const mins = String(Math.floor(state.timerRemaining / 60)).padStart(2, "0");
  const secs = String(state.timerRemaining % 60).padStart(2, "0");
  if (els.timerDisplay) {
    els.timerDisplay.textContent = `${mins}:${secs}`;
  }
  prefs.set("timer", { seconds: state.timerSeconds, remaining: state.timerRemaining });
}

function stopTimer() {
  if (state.timerInterval) {
    clearInterval(state.timerInterval);
    state.timerInterval = null;
  }
  if (els.btnTimerToggle) {
    els.btnTimerToggle.textContent = "Begin Stillness";
  }
}

function toggleTimer() {
  if (state.timerInterval) {
    stopTimer();
    els.timerStatus.textContent = "Paused in stillness.";
    return;
  }
  if (state.timerRemaining <= 0) {
    state.timerRemaining = state.timerSeconds;
  }
  playGentleChime();
  els.btnTimerToggle.textContent = "Pause Stillness";
  els.timerStatus.textContent = "Be still and know that I am God (Psalm 46:10).";
  state.timerInterval = setInterval(() => {
    state.timerRemaining -= 1;
    renderTimer();
    if (state.timerRemaining <= 0) {
      stopTimer();
      playGentleChime();
      els.timerStatus.textContent = "Stillness complete. Carry this peace gently into your day.";
    }
  }, 1000);
}

function bindEvents() {
  els.dateInput.value = state.date;
  els.dateInput.addEventListener("change", () => {
    if (els.dateInput.value) {
      state.date = els.dateInput.value;
      const [year, month] = state.date.split("-").map(Number);
      state.calendarYear = year;
      state.calendarMonth = month;
      loadLiturgyContext();
    }
  });

  els.offlineToggle.addEventListener("change", () => {
    state.offline = els.offlineToggle.checked;
    loadLiturgyContext();
  });

  els.themeToggle.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    prefs.set("theme", next);
    applyPreferences();
  });

  if (els.btnSettings && els.settingsPanel) {
    els.btnSettings.addEventListener("click", () => {
      const expanded = els.btnSettings.getAttribute("aria-expanded") === "true";
      els.btnSettings.setAttribute("aria-expanded", String(!expanded));
      els.settingsPanel.hidden = expanded;
      if (!expanded) {
        refreshOfflineCacheStatus();
        refreshDataSummary();
      }
    });
    document.addEventListener("click", (event) => {
      if (els.settingsPanel.hidden || event.target.closest(".settings-wrap")) return;
      els.settingsPanel.hidden = true;
      els.btnSettings.setAttribute("aria-expanded", "false");
    });
  }

  document.querySelectorAll(".font-scale-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      prefs.set("fontScale", btn.dataset.fontScale);
      applyPreferences();
    });
  });

  if (els.reducedMotionToggle) {
    els.reducedMotionToggle.addEventListener("change", () => {
      prefs.set("reducedMotion", els.reducedMotionToggle.checked);
      applyPreferences();
    });
  }

  if (els.ttsVoiceSelect) {
    els.ttsVoiceSelect.addEventListener("change", () => {
      prefs.set("ttsVoice", els.ttsVoiceSelect.value);
      showToast("Voice preference saved.", "success");
    });
  }

  if (els.btnClearOfflineCache) {
    els.btnClearOfflineCache.addEventListener("click", async () => {
      await offlineCache.clear();
      await refreshOfflineCacheStatus();
      showToast("Offline cache cleared.", "success");
    });
  }

  if (els.btnPrepareOffline) {
    els.btnPrepareOffline.addEventListener("click", async () => {
      els.btnPrepareOffline.disabled = true;
      try {
        const params = new URLSearchParams({
          date: state.date,
          offline: String(state.offline),
        });
        const packRes = await fetch(`/api/v1/day/pack?${params}`);
        if (!packRes.ok) throw new Error("Could not prepare today's offline pack.");
        const pack = await packRes.json();
        await offlineCache.set(cacheKeyFor(`/api/v1/day/pack?${params}`), {
          savedAt: Date.now(),
          data: pack,
        });
        await Promise.all([
          cachedJson(`/api/v1/liturgy?${params}`),
          cachedJson(`/api/v1/rosary?date=${state.date}`),
          cachedJson(`/api/v1/day/verse?${params}`),
          cachedJson(`/api/v1/day/timeline?${params}`),
          cachedJson(`/api/v1/devotions/stations`),
          cachedJson(`/api/v1/devotions/divine-mercy`),
          cachedJson(`/api/v1/devotions/holy-hour`),
          cachedJson(`/api/v1/prayers`),
          cachedJson("/api/v1/bible/books"),
          cachedJson(`/api/v1/confession/examination`),
          cachedJson(`/api/v1/ccc/plan?date=${state.date}`),
          cachedJson(`/api/v1/bible/plan?date=${state.date}`),
          cachedJson(`/api/v1/calendar?year=${state.date.slice(0, 4)}&month=${Number(state.date.slice(5, 7))}`),
        ]);
        await refreshOfflineCacheStatus();
        showToast("Today is saved for offline prayer.", "success");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        els.btnPrepareOffline.disabled = false;
      }
    });
  }

  if (els.btnWipeAllData) {
    els.btnWipeAllData.addEventListener("click", async () => {
      if (!window.confirm("Permanently delete ALL your reflections, bookmarks, intentions, novenas, graces, custom prayers, and reading progress from this device?")) {
        return;
      }
      const res = await fetch("/api/v1/data", { method: "DELETE" });
      if (!res.ok) {
        showToast("Could not delete your data.", "error");
        return;
      }
      await Promise.all([
        loadSeasonMemory(),
        loadBookmarks(),
        loadIntentions(),
        loadNovenas(),
        loadPrayerJournal(),
        loadPrayerRule(),
        loadRhythm(),
        loadStreaks(),
        loadAnnualReview(),
      ]);
      await refreshDataSummary();
      showToast("All personal data has been deleted from this device.", "success");
    });
  }

  if (els.btnCopyVerse) {
    els.btnCopyVerse.addEventListener("click", async () => {
      if (!state.verse) return;
      try {
        await navigator.clipboard.writeText(`${state.verse.text} — ${state.verse.reference}`);
        showToast("Verse copied.", "success");
      } catch {
        showToast("Could not copy the verse.", "error");
      }
    });
  }
  if (els.btnVerseCard) {
    els.btnVerseCard.addEventListener("click", async () => {
      if (!state.verse) return;
      await downloadQuoteCard(`${state.verse.text}\n\n${state.verse.reference}`, state.date);
      showToast("Verse card downloaded.", "success");
    });
  }

  if (els.btnResetPrefs) {
    els.btnResetPrefs.addEventListener("click", () => {
      ["theme", "fontScale", "reducedMotion", "sourceTab", "modeTab", "rosary", "ttsVoice"].forEach(
        (key) => prefs.remove(key)
      );
      applyPreferences();
      showToast("Preferences reset.", "success");
    });
  }

  if (typeof window !== "undefined") {
    let deferredInstallPrompt = null;
    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      deferredInstallPrompt = event;
      if (els.btnInstallApp) els.btnInstallApp.hidden = false;
    });
    if (els.btnInstallApp) {
      els.btnInstallApp.addEventListener("click", async () => {
        if (!deferredInstallPrompt) return;
        deferredInstallPrompt.prompt();
        await deferredInstallPrompt.userChoice;
        deferredInstallPrompt = null;
        els.btnInstallApp.hidden = true;
      });
    }
  }

  if (els.btnHourPrayer && els.hourPrayerDrawer) {
    els.btnHourPrayer.addEventListener("click", () => {
      els.hourPrayerDrawer.hidden = !els.hourPrayerDrawer.hidden;
    });
  }

  els.tabDaily.addEventListener("click", () => switchTab("daily"));
  els.tabCheckin.addEventListener("click", () => switchTab("checkin"));
  els.tabExamen.addEventListener("click", () => switchTab("examen"));
  els.tabConfession.addEventListener("click", () => switchTab("confession"));
  if (els.tabLectio) {
    els.tabLectio.addEventListener("click", () => switchTab("lectio"));
  }

  els.btnGenerateDaily.addEventListener("click", () => generateDailyBriefing({ demo: false }));
  els.btnPreviewDaily.addEventListener("click", () => generateDailyBriefing({ demo: true }));

  els.checkinForm.addEventListener("submit", (e) => {
    e.preventDefault();
    submitCheckin({ demo: false });
  });
  els.btnPreviewCheckin.addEventListener("click", () => submitCheckin({ demo: true }));
  if (els.btnResetCheckin) {
    els.btnResetCheckin.addEventListener("click", () => {
      state.checkinHistory = [];
      els.btnResetCheckin.hidden = true;
      els.checkinInput.value = "";
      els.checkinInput.placeholder =
        "Write honestly in your own words (e.g., 'I'm exhausted today and struggling to trust God with...')";
      els.checkinReflectionBody.innerHTML = "";
      els.checkinTelemetry.hidden = true;
    });
  }

  els.examenForm.addEventListener("submit", (e) => {
    e.preventDefault();
    submitExamen({ demo: false });
  });
  els.btnPreviewExamen.addEventListener("click", () => submitExamen({ demo: true }));

  els.confessionForm.addEventListener("submit", (e) => {
    e.preventDefault();
    submitConfessionPrep({ demo: false });
  });
  els.btnPreviewConfession.addEventListener("click", () => submitConfessionPrep({ demo: true }));

  els.btnClearMemory.addEventListener("click", clearSeasonMemory);

  if (els.btnCopyConfession) {
    els.btnCopyConfession.addEventListener("click", async () => {
      const text = els.confessionReflectionBody.innerText.trim();
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        els.btnCopyConfession.textContent = "Copied!";
        setTimeout(() => {
          els.btnCopyConfession.textContent = "Copy for Confession";
        }, 1800);
      } catch {
        showToast("Could not copy automatically. Please select and copy the text.", "error");
      }
    });
  }

  if (els.btnPrintConfession) {
    els.btnPrintConfession.addEventListener("click", () => window.print());
  }

  if (els.lectioForm) {
    els.lectioForm.addEventListener("submit", (e) => {
      e.preventDefault();
      submitLectioDivina({ demo: false });
    });
  }
  if (els.btnPreviewLectio) {
    els.btnPreviewLectio.addEventListener("click", () => submitLectioDivina({ demo: true }));
  }

  document.querySelectorAll(".timer-preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      stopTimer();
      const mins = Number(btn.dataset.minutes || "3");
      state.timerSeconds = mins * 60;
      state.timerRemaining = state.timerSeconds;
      renderTimer();
      els.timerStatus.textContent = `Ready for ${mins} minute${mins === 1 ? "" : "s"} of quiet contemplation.`;
    });
  });
  if (els.btnTimerToggle) {
    els.btnTimerToggle.addEventListener("click", toggleTimer);
  }
  if (els.btnTimerReset) {
    els.btnTimerReset.addEventListener("click", () => {
      stopTimer();
      state.timerRemaining = state.timerSeconds;
      renderTimer();
      els.timerStatus.textContent = "Set down your words and rest quietly in God's presence.";
    });
  }

  document.querySelectorAll(".chip-btn").forEach((chip) => {
    chip.addEventListener("click", () => {
      // Only check-in prompt chips should touch the check-in textarea.
      if (!chip.dataset.prompt) return;
      els.checkinInput.value = chip.dataset.prompt;
      els.checkinInput.focus();
    });
  });

  if (els.scriptureForm) {
    els.scriptureForm.addEventListener("submit", (e) => {
      e.preventDefault();
      lookupScripture(els.scriptureInput.value);
    });
  }
  document.querySelectorAll(".scripture-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const reference = chip.dataset.reference || "";
      if (els.scriptureInput) els.scriptureInput.value = reference;
      lookupScripture(reference);
    });
  });

  if (els.btnOpenChapter) {
    els.btnOpenChapter.addEventListener("click", () => {
      const book = els.bibleBookSelect?.value || "";
      if (!book) return;
      const chapter = Math.max(1, Number(els.bibleChapterInput?.value || "1"));
      const reference = `${book} ${chapter}`;
      if (els.scriptureInput) els.scriptureInput.value = reference;
      lookupScripture(reference);
    });
  }

  const stepChapter = (delta) => {
    const current = Math.max(1, Number(els.bibleChapterInput?.value || "1"));
    const next = Math.max(1, current + delta);
    if (els.bibleChapterInput) els.bibleChapterInput.value = String(next);
    els.btnOpenChapter?.click();
  };
  if (els.biblePrevChapter) {
    els.biblePrevChapter.addEventListener("click", () => stepChapter(-1));
  }
  if (els.bibleNextChapter) {
    els.bibleNextChapter.addEventListener("click", () => stepChapter(1));
  }

  if (els.scriptureResult) {
    els.scriptureResult.addEventListener("click", async (event) => {
      const verseBtn = event.target.closest("[data-verse-action]");
      if (verseBtn) {
        const row = verseBtn.closest(".scripture-verse");
        const key = row?.dataset.verseKey;
        if (!key) return;

        if (verseBtn.dataset.verseAction === "save") {
          const verse = (state.lastScripture?.verses || []).find(
            (item) => `${item.book}|${item.chapter}:${item.verse}` === key
          );
          if (!verse) return;
          const res = await fetch("/api/v1/bookmarks", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              liturgical_date: state.date,
              category: "scripture",
              title: `${verse.book} ${verse.chapter}:${verse.verse}`,
              content: verse.text,
              ccc_citations: [],
            }),
          });
          if (res.ok) {
            showToast("Verse saved to your treasury.", "success");
            await loadBookmarks();
          } else {
            showToast("Could not save the verse.", "error");
          }
          return;
        }

        const highlights = prefs.get("verseHighlights", {});
        if (highlights[key]) delete highlights[key];
        else highlights[key] = true;
        prefs.set("verseHighlights", highlights);
        row.classList.toggle("highlighted", Boolean(highlights[key]));
        verseBtn.textContent = highlights[key] ? "★" : "☆";
        return;
      }

      const actionBtn = event.target.closest("[data-scripture-action]");
      if (!actionBtn || !state.lastScripture) return;
      const passage = state.lastScripture;
      const plainText = `${passage.reference} (${passage.translation})\n\n${passage.text}`;
      const action = actionBtn.dataset.scriptureAction;
      if (action === "copy") {
        try {
          await navigator.clipboard.writeText(plainText);
          showToast("Passage copied to clipboard.", "success");
        } catch {
          showToast("Could not copy the passage.", "error");
        }
      } else if (action === "share") {
        await shareText(`Cor ad Cor — ${passage.reference}`, plainText);
      } else if (action === "listen") {
        speakText(`${passage.reference}. ${passage.text}`, actionBtn);
      } else if (action === "save") {
        const res = await fetch("/api/v1/bookmarks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            liturgical_date: state.date,
            category: "scripture",
            title: passage.reference,
            content: passage.text,
            ccc_citations: [],
          }),
        });
        if (res.ok) {
          showToast("Passage saved to your treasury.", "success");
          await loadBookmarks();
        } else {
          showToast("Could not save the passage.", "error");
        }
      }
    });
  }

  if (els.memorySearchInput) {
    let memorySearchTimer = null;
    els.memorySearchInput.addEventListener("input", () => {
      clearTimeout(memorySearchTimer);
      memorySearchTimer = setTimeout(
        () => loadSeasonMemory(els.memorySearchInput.value.trim()),
        250
      );
    });
  }

  if (els.bookmarksSearchInput) {
    let bookmarkSearchTimer = null;
    els.bookmarksSearchInput.addEventListener("input", () => {
      clearTimeout(bookmarkSearchTimer);
      bookmarkSearchTimer = setTimeout(
        () => loadBookmarks(els.bookmarksSearchInput.value.trim()),
        250
      );
    });
  }

  if (els.prayerJournalForm) {
    els.prayerJournalForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const title = (els.prayerJournalTitle?.value || "").trim();
      const text = (els.prayerJournalText?.value || "").trim();
      if (title.length < 2 || text.length < 2) {
        showToast("Give the entry a title and a few words.", "error");
        return;
      }
      const res = await fetch("/api/v1/prayer-journal", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          text,
          is_answered: Boolean(els.prayerJournalAnswered?.checked),
        }),
      });
      if (res.ok) {
        els.prayerJournalTitle.value = "";
        els.prayerJournalText.value = "";
        if (els.prayerJournalAnswered) els.prayerJournalAnswered.checked = false;
        await loadPrayerJournal();
        showToast("Grace saved to your journal.", "success");
      } else {
        showToast("Could not save the entry.", "error");
      }
    });
  }

  if (els.prayerJournalList) {
    els.prayerJournalList.addEventListener("click", async (event) => {
      const btn = event.target.closest(".btn-delete-prayer-entry");
      if (!btn) return;
      await fetch(`/api/v1/prayer-journal/${btn.dataset.id}`, { method: "DELETE" });
      await loadPrayerJournal();
    });
  }

  if (els.customPrayerForm) {
    els.customPrayerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const title = (els.customPrayerTitle.value || "").trim();
      const text = (els.customPrayerText.value || "").trim();
      if (title.length < 2 || text.length < 2) {
        showToast("Give the prayer a title and some words.", "error");
        return;
      }
      const res = await fetch("/api/v1/prayers/custom", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, text }),
      });
      if (res.ok) {
        els.customPrayerTitle.value = "";
        els.customPrayerText.value = "";
        await loadCustomPrayers();
        showToast("Prayer saved.", "success");
      } else {
        showToast("Could not save the prayer.", "error");
      }
    });
  }

  if (els.customPrayersList) {
    els.customPrayersList.addEventListener("click", async (event) => {
      const deleteBtn = event.target.closest(".btn-delete-custom-prayer");
      if (!deleteBtn) return;
      await fetch(`/api/v1/prayers/custom/${deleteBtn.dataset.id}`, { method: "DELETE" });
      await loadCustomPrayers();
    });
  }

  if (els.prayersList) {
    els.prayersList.addEventListener("click", async (event) => {
      const actionBtn = event.target.closest("[data-prayer-action]");
      if (actionBtn) {
        const prayer = state.prayers.find((p) => p.slug === actionBtn.dataset.slug);
        if (!prayer) return;
        if (actionBtn.dataset.prayerAction === "listen") {
          speakText(`${prayer.title}. ${prayer.text}`, actionBtn);
        } else if (actionBtn.dataset.prayerAction === "mp3") {
          actionBtn.disabled = true;
          try {
            await downloadVoiceNote(
              `${prayer.title}. ${prayer.text}`,
              `cor_ad_cor_${prayer.slug}.mp3`
            );
            showToast("MP3 voice-note ready.", "success");
          } catch (err) {
            showToast(err.message, "error");
          } finally {
            actionBtn.disabled = false;
          }
        }
        return;
      }
      const toggle = event.target.closest(".prayer-latin-toggle");
      if (!toggle) return;
      const prayer = state.prayers.find((p) => p.slug === toggle.dataset.slug);
      if (!prayer || !prayer.latin_text) return;
      const textEl = document.getElementById(`prayer-text-${prayer.slug}`);
      if (!textEl) return;
      const showLatin = toggle.dataset.showing !== "latin";
      textEl.textContent = showLatin ? prayer.latin_text : prayer.text;
      toggle.dataset.showing = showLatin ? "latin" : "english";
      toggle.textContent = showLatin ? "Show English" : "Show Latin";
    });
  }

  enableTabKeyboard(".mode-tab");
  enableTabKeyboard(".source-tab");

  if (els.examinationList) {
    els.examinationList.addEventListener("change", (event) => {
      const box = event.target.closest("input[data-exam-q]");
      if (!box) return;
      const key = `exam:${state.date}`;
      const saved = prefs.get(key, {});
      saved[box.dataset.examQ] = box.checked;
      prefs.set(key, saved);
    });
  }

  if (els.btnBuildConfession) {
    els.btnBuildConfession.addEventListener("click", () => {
      const items = [...document.querySelectorAll("#examination-list input[data-exam-q]:checked")]
        .map((box) =>
          box.closest(".examination-question")?.querySelector("span")?.textContent?.trim()
        )
        .filter(Boolean);
      if (items.length === 0) {
        showToast("Check a few examination questions first.", "error");
        return;
      }
      const draft = [
        "Bless me, Father, for I have sinned. It has been [weeks/months] since my last confession.",
        "",
        "What I noticed while examining my conscience:",
        ...items.map((item) => `- ${item}`),
        "",
        "In my own words:",
        "- ",
        "",
        "I am sorry for these and all my sins, and I ask for your help and counsel.",
      ].join("\n");
      if (els.confessionDraft) els.confessionDraft.value = draft;
      if (els.confessionDraftWrap) els.confessionDraftWrap.hidden = false;
      if (els.btnClearConfessionDraft) els.btnClearConfessionDraft.hidden = false;
      els.confessionDraft?.focus();
    });
  }

  if (els.btnClearConfessionDraft) {
    els.btnClearConfessionDraft.addEventListener("click", () => {
      if (els.confessionDraft) els.confessionDraft.value = "";
      if (els.confessionDraftWrap) els.confessionDraftWrap.hidden = true;
      els.btnClearConfessionDraft.hidden = true;
    });
  }

  if (els.btnCopyConfessionDraft) {
    els.btnCopyConfessionDraft.addEventListener("click", async () => {
      const text = (els.confessionDraft?.value || "").trim();
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        showToast("Confession draft copied.", "success");
      } catch {
        showToast("Could not copy the draft.", "error");
      }
    });
  }

  if (els.memoryEntriesList) {
    els.memoryEntriesList.addEventListener("click", async (e) => {
      const editBtn = e.target.closest(".btn-edit-memory");
      if (editBtn) {
        const entry = state.memoryEntries.find(
          (item) => String(item.id) === String(editBtn.dataset.entryId)
        );
        const item = editBtn.closest(".memory-entry-item");
        if (!entry || !item || item.querySelector(".memory-edit-input")) return;
        item.innerHTML = `
          <input
            type="text"
            class="memory-edit-input"
            maxlength="1500"
            value="${escapeHtml(entry.user_note)}"
            aria-label="Edit saved reflection"
          />
          <button type="button" class="btn-ghost btn-save-memory" data-entry-id="${entry.id}">Save</button>
          <button type="button" class="btn-ghost btn-cancel-memory">Cancel</button>
        `;
        item.querySelector(".memory-edit-input")?.focus();
        return;
      }

      const saveBtn = e.target.closest(".btn-save-memory");
      if (saveBtn) {
        const input = saveBtn.closest(".memory-entry-item")?.querySelector(".memory-edit-input");
        if (!input) return;
        await fetch(`/api/v1/memory/${saveBtn.dataset.entryId}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ user_note: input.value }),
        });
        await loadSeasonMemory();
        return;
      }

      if (e.target.closest(".btn-cancel-memory")) {
        await loadSeasonMemory();
        return;
      }

      const forgetBtn = e.target.closest(".btn-forget-memory");
      if (!forgetBtn) return;
      await fetch(`/api/v1/memory/${forgetBtn.dataset.entryId}`, { method: "DELETE" });
      await loadSeasonMemory();
    });
  }

  if (els.intentionForm) {
    els.intentionForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = (els.intentionInput.value || "").trim();
      if (text.length < 2) {
        els.intentionInput.focus();
        return;
      }
      await fetch("/api/v1/intentions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      els.intentionInput.value = "";
      await loadIntentions();
    });
  }

  if (els.novenaTemplate) {
    els.novenaTemplate.addEventListener("change", updateNovenaTemplateDescription);
  }
  if (els.novenaForm) {
    els.novenaForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const chosen = state.novenaTemplates.find((t) => t.id === els.novenaTemplate.value);
      const customTitle = (els.novenaCustomTitle?.value || "").trim();
      const customPrayer = (els.novenaCustomPrayer?.value || "").trim();
      const title = customTitle || chosen?.title;
      if (!title) return;
      await fetch("/api/v1/novenas", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          intention: (els.novenaIntention.value || "").trim(),
          prayer: customPrayer || chosen?.prayer || "",
          daily_intentions: customTitle ? [] : chosen?.daily_intentions || [],
        }),
      });
      els.novenaIntention.value = "";
      if (els.novenaCustomTitle) els.novenaCustomTitle.value = "";
      if (els.novenaCustomPrayer) els.novenaCustomPrayer.value = "";
      await loadNovenas();
    });
  }
  if (els.novenasList) {
    els.novenasList.addEventListener("click", async (e) => {
      const prayBtn = e.target.closest(".btn-pray-novena");
      if (prayBtn) {
        await fetch(`/api/v1/novenas/${prayBtn.dataset.novenaId}/pray`, { method: "POST" });
        await loadNovenas();
        return;
      }
      const deleteBtn = e.target.closest(".btn-delete-novena");
      if (deleteBtn) {
        await fetch(`/api/v1/novenas/${deleteBtn.dataset.novenaId}`, { method: "DELETE" });
        await loadNovenas();
      }
    });
  }

  if (els.intentionsList) {
    els.intentionsList.addEventListener("click", async (e) => {
      const toggle = e.target.closest(".btn-toggle-intention");
      if (toggle) {
        const nextStatus = toggle.dataset.intentionStatus === "answered" ? "open" : "answered";
        await fetch(`/api/v1/intentions/${toggle.dataset.intentionId}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: nextStatus }),
        });
        await loadIntentions();
        return;
      }
      const deleteBtn = e.target.closest(".btn-delete-intention");
      if (deleteBtn) {
        await fetch(`/api/v1/intentions/${deleteBtn.dataset.intentionId}`, { method: "DELETE" });
        await loadIntentions();
      }
    });
  }

  els.cccSearchForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const q = els.cccSearchInput.value.trim();
    if (q.length < 2) return;
    const res = await fetch(`/api/v1/ccc/search?${new URLSearchParams({ q, k: "4" })}`);
    if (res.ok) {
      const data = await res.json();
      renderCccList(data.results);
    }
  });

  document.body.addEventListener("click", handleCitationClick);
  document.body.addEventListener("click", handleAudioClick);
  document.body.addEventListener("click", handleBookmarkClick);
  document.querySelectorAll(".source-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchSourceTab(btn.dataset.sourceTab));
  });

  if (els.todayGlanceGrid) {
    els.todayGlanceGrid.addEventListener("click", (event) => {
      const chip = event.target.closest(".glance-chip");
      if (!chip) return;
      if (chip.dataset.glanceSource) switchSourceTab(chip.dataset.glanceSource);
      if (chip.dataset.glanceMode) switchTab(chip.dataset.glanceMode);
    });
  }

  document.querySelectorAll(".ccc-topic-chip").forEach((chip) => {
    chip.addEventListener("click", async () => {
      const q = chip.dataset.cccQuery || "";
      if (!q) return;
      els.cccSearchInput.value = chip.textContent.trim();
      const res = await fetch(`/api/v1/ccc/search?${new URLSearchParams({ q, k: "4" })}`);
      if (res.ok) {
        const data = await res.json();
        renderCccList(data.results);
      }
    });
  });

  if (els.btnNextBead) {
    els.btnNextBead.addEventListener("click", advanceRosaryBead);
  }
  if (els.rosaryList) {
    els.rosaryList.addEventListener("click", (event) => {
      const prayBtn = event.target.closest(".btn-pray-decade");
      if (!prayBtn) return;
      state.rosaryDecade = Math.min(5, Math.max(1, Number(prayBtn.dataset.decade)));
      state.rosaryBead = 0;
      persistRosaryState();
      renderRosaryBeads();
      els.beadRow?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }
  if (els.btnListenRosary) {
    els.btnListenRosary.addEventListener("click", () => {
      speakText(els.rosaryPrayer?.textContent || "", els.btnListenRosary);
    });
  }
  if (els.btnMp3Rosary) {
    els.btnMp3Rosary.addEventListener("click", async () => {
      els.btnMp3Rosary.disabled = true;
      try {
        await downloadVoiceNote(
          els.rosaryPrayer?.textContent || "The Holy Rosary",
          "cor_ad_cor_rosary.mp3"
        );
        showToast("MP3 voice-note ready.", "success");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        els.btnMp3Rosary.disabled = false;
      }
    });
  }
  if (els.btnResetBeads) {
    els.btnResetBeads.addEventListener("click", () => {
      state.rosaryDecade = 1;
      state.rosaryBead = 0;
      persistRosaryState();
      renderRosaryBeads();
    });
  }

  document.body.addEventListener("click", async (e) => {
    const shareBtn = e.target.closest(".btn-share");
    if (!shareBtn) return;
    const target = shareBtn.dataset.shareTarget;
    const text = (state.reflections[target] || "").trim();
    if (!text) return;
    const title = `Cor ad Cor — ${state.liturgy?.celebration_title || state.date} (${state.date})`;
    const sharePayload = `${title}\n\n${text.replace(/#{1,6}\s*/g, "").replace(/\*\*/g, "")}`;
    await shareText(title, sharePayload);
    shareBtn.textContent = "Shared ✓";
    setTimeout(() => {
      shareBtn.textContent = "Share";
    }, 2000);
  });

  document.body.addEventListener("click", async (e) => {
    const quoteBtn = e.target.closest(".btn-quote-card");
    if (!quoteBtn) return;
    const text = (state.reflections[quoteBtn.dataset.quoteTarget] || "").trim();
    if (!text) return;
    await downloadQuoteCard(text, state.date);
    showToast("Quote card downloaded.", "success");
  });

  document.body.addEventListener("click", (e) => {
    const row = e.target.closest(".calendar-row");
    if (!row || !row.dataset.calDate) return;
    state.date = row.dataset.calDate;
    els.dateInput.value = state.date;
    switchSourceTab("readings");
    loadLiturgyContext();
  });

  if (els.calendarPrev) {
    els.calendarPrev.addEventListener("click", () => shiftCalendarMonth(-1));
  }
  if (els.calendarNext) {
    els.calendarNext.addEventListener("click", () => shiftCalendarMonth(1));
  }
  if (els.calendarThisMonth) {
    els.calendarThisMonth.addEventListener("click", () => {
      const [year, month] = state.date.split("-").map(Number);
      state.calendarYear = year;
      state.calendarMonth = month;
      loadCalendarMonth();
    });
  }

  if (els.saintsSearchForm) {
    els.saintsSearchForm.addEventListener("submit", (event) => {
      event.preventDefault();
      searchSaints(els.saintsSearchInput?.value || "");
    });
  }

  if (els.btnToggleCccPlan) {
    els.btnToggleCccPlan.addEventListener("click", toggleCccPlan);
  }
  if (els.btnToggleNtPlan) {
    els.btnToggleNtPlan.addEventListener("click", toggleNtPlan);
  }
  if (els.ntPlanChapters) {
    els.ntPlanChapters.addEventListener("click", (event) => {
      const chip = event.target.closest(".nt-chapter-chip");
      if (!chip) return;
      const reference = chip.dataset.reference || "";
      if (els.scriptureInput) els.scriptureInput.value = reference;
      switchSourceTab("readings");
      lookupScripture(reference);
    });
  }
  if (els.prayerFilter) {
    els.prayerFilter.addEventListener("input", () => {
      const needle = els.prayerFilter.value.trim().toLowerCase();
      els.prayersList?.querySelectorAll("details").forEach((item) => {
        item.hidden = Boolean(needle) && !item.textContent.toLowerCase().includes(needle);
      });
    });
  }

  const openShortcuts = () => {
    if (!els.shortcutsDialog) return;
    if (typeof els.shortcutsDialog.showModal === "function") {
      els.shortcutsDialog.showModal();
    } else {
      els.shortcutsDialog.hidden = false;
    }
  };
  if (els.btnShortcuts) {
    els.btnShortcuts.addEventListener("click", openShortcuts);
  }
  if (els.btnSearch) {
    els.btnSearch.addEventListener("click", openGlobalSearch);
  }
  if (els.btnCloseSearch) {
    els.btnCloseSearch.addEventListener("click", () => els.searchDialog?.close());
  }
  if (els.globalSearchInput) {
    let searchTimer = null;
    els.globalSearchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(runGlobalSearch, 250);
    });
  }

  if (els.prayerRuleList) {
    els.prayerRuleList.addEventListener("change", async (event) => {
      const box = event.target.closest("input[data-practice]");
      if (!box) return;
      await fetch("/api/v1/prayer-rule", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          date: state.date,
          practice: box.dataset.practice,
          completed: box.checked,
        }),
      });
      await loadPrayerRule();
    });
  }
  if (els.btnSavePrayerRule) {
    els.btnSavePrayerRule.addEventListener("click", () => {
      const lines = (els.prayerRuleInput?.value || "")
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter(Boolean)
        .slice(0, 8);
      if (lines.length === 0) {
        showToast("Keep at least one practice in your rule.", "error");
        return;
      }
      savePrayerRule(lines);
    });
  }
  if (els.btnResetPrayerRule) {
    els.btnResetPrayerRule.addEventListener("click", () => savePrayerRule([]));
  }
  if (els.btnCloseShortcuts) {
    els.btnCloseShortcuts.addEventListener("click", () => els.shortcutsDialog?.close());
  }
  if (els.btnCccPlanToday) {
    els.btnCccPlanToday.addEventListener("click", () => {
      const today = new Date().toISOString().slice(0, 10);
      state.date = today;
      if (els.dateInput) els.dateInput.value = today;
      const [year, month] = today.split("-").map(Number);
      state.calendarYear = year;
      state.calendarMonth = month;
      loadLiturgyContext();
    });
  }

  const readingsPlainText = () =>
    (state.liturgy?.readings || [])
      .map((reading) => `${reading.label}. ${reading.citation}. ${reading.text}`)
      .join("\n\n");

  if (els.btnCopyReadings) {
    els.btnCopyReadings.addEventListener("click", async () => {
      const text = readingsPlainText();
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        showToast("Readings copied.", "success");
      } catch {
        showToast("Could not copy the readings.", "error");
      }
    });
  }

  if (els.btnMp3Readings) {
    els.btnMp3Readings.addEventListener("click", async () => {
      const text = readingsPlainText();
      if (!text) return;
      els.btnMp3Readings.disabled = true;
      try {
        await downloadVoiceNote(text, `cor_ad_cor_readings_${state.date}.mp3`);
        showToast("MP3 voice-note ready.", "success");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        els.btnMp3Readings.disabled = false;
      }
    });
  }

  if (els.btnListenReadings) {
    els.btnListenReadings.addEventListener("click", () => {
      if (!("speechSynthesis" in window)) return;
      if (state.speakingTarget === "readings" && window.speechSynthesis.speaking) {
        window.speechSynthesis.cancel();
        state.speakingTarget = null;
        els.btnListenReadings.textContent = "Listen to Readings";
        return;
      }
      const readings = state.liturgy?.readings || [];
      if (!readings.length) return;
      const script = readings
        .map((r) => `${r.label}. ${r.citation}. ${r.text}`)
        .join("\n\n");
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(script);
      utterance.rate = 0.92;
      utterance.onend = () => {
        state.speakingTarget = null;
        els.btnListenReadings.textContent = "Listen to Readings";
      };
      state.speakingTarget = "readings";
      els.btnListenReadings.textContent = "Stop Readings";
      window.speechSynthesis.speak(utterance);
    });
  }

  if (els.journalImportInput) {
    els.journalImportInput.addEventListener("change", async () => {
      const file = els.journalImportInput.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        const res = await fetch("/api/v1/memory/import", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(parsed),
        });
        if (res.ok) {
          await loadSeasonMemory();
        }
      } catch {
        showToast("Invalid journal backup JSON file.", "error");
      } finally {
        els.journalImportInput.value = "";
      }
    });
  }

  if (els.bookmarksImportInput) {
    els.bookmarksImportInput.addEventListener("change", async () => {
      const file = els.bookmarksImportInput.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        const res = await fetch("/api/v1/bookmarks/import", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(parsed),
        });
        if (res.ok) {
          await loadBookmarks();
        }
      } catch {
        showToast("Invalid bookmarks backup JSON file.", "error");
      } finally {
        els.bookmarksImportInput.value = "";
      }
    });
  }

  if (els.fullBackupInput) {
    els.fullBackupInput.addEventListener("change", async () => {
      const file = els.fullBackupInput.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        const res = await fetch("/api/v1/data/import", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(parsed),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Could not restore the backup.");
        const counts = data.imported || {};
        showToast(
          `Restored ${counts.journal_entries || 0} reflections, ${counts.bookmarks || 0} bookmarks, ` +
            `${counts.intentions || 0} intentions, ${counts.novenas || 0} novenas.`,
          "success"
        );
        await Promise.all([loadSeasonMemory(), loadBookmarks(), loadIntentions(), loadNovenas()]);
      } catch (err) {
        showToast(err.message || "Invalid backup JSON file.", "error");
      } finally {
        els.fullBackupInput.value = "";
      }
    });
  }

  if (els.walkthroughNext) {
    els.walkthroughNext.addEventListener("click", () => {
      const steps = walkthroughSteps();
      state.walkthroughStep =
        state.walkthroughStep >= steps.length - 1 ? 0 : state.walkthroughStep + 1;
      renderWalkthrough();
    });
  }
  if (els.walkthroughBack) {
    els.walkthroughBack.addEventListener("click", () => {
      state.walkthroughStep = Math.max(0, state.walkthroughStep - 1);
      renderWalkthrough();
    });
  }

  // Keyboard shortcuts: 1-5 to switch tabs when not typing, Alt+T for Evening Vigil mode
  document.addEventListener("keydown", (e) => {
    const tag = (e.target?.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select") return;
    if (e.altKey && e.key.toLowerCase() === "t") {
      e.preventDefault();
      els.themeToggle.click();
      return;
    }
    if (e.key === "?") {
      e.preventDefault();
      openShortcuts();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      openGlobalSearch();
      return;
    }
    if (e.key === "[" || e.key === "]") {
      e.preventDefault();
      const sourceOrder = ["readings", "catechism", "devotions", "calendar"];
      const current = document.querySelector(".source-tab.active")?.dataset.sourceTab || "readings";
      const index = sourceOrder.indexOf(current);
      const next =
        (index + (e.key === "]" ? 1 : -1) + sourceOrder.length) % sourceOrder.length;
      switchSourceTab(sourceOrder[next]);
      return;
    }
    const tabMap = { "1": "daily", "2": "checkin", "3": "examen", "4": "confession", "5": "lectio" };
    if (!e.ctrlKey && !e.metaKey && !e.altKey && tabMap[e.key]) {
      switchTab(tabMap[e.key]);
    }
  });
}

async function handleAudioClick(event) {
  const btn = event.target.closest(".btn-audio");
  if (!btn) return;
  const target = btn.dataset.audioTarget;
  const action = btn.dataset.audioAction;
  const markdownText = state.reflections[target] || "";
  if (!markdownText) return;

  if (action === "speak") {
    if (!("speechSynthesis" in window)) {
      showToast("Browser speech synthesis is not supported here. Try Download MP3 instead.", "error");
      return;
    }
    if (state.speakingTarget === target && window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      state.speakingTarget = null;
      btn.textContent = "Listen (Calm Voice)";
      return;
    }

    window.speechSynthesis.cancel();
    btn.disabled = true;
    try {
      const res = await fetch("/api/v1/audio/script", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: markdownText }),
      });
      const data = await res.json();
      const utterance = new SpeechSynthesisUtterance(data.spoken_script || markdownText);
      utterance.rate = 0.92;
      utterance.onend = () => {
        state.speakingTarget = null;
        btn.textContent = "Listen (Calm Voice)";
      };
      state.speakingTarget = target;
      btn.textContent = "Stop Listening";
      window.speechSynthesis.speak(utterance);
    } finally {
      btn.disabled = false;
    }
    return;
  }

  if (action === "mp3") {
    btn.disabled = true;
    const prevLabel = btn.textContent;
    btn.textContent = "Generating MP3...";
    try {
      const res = await fetch("/api/v1/audio/voice-note", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: markdownText }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Could not synthesize MP3 voice-note.");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const player = document.getElementById(`${target}-audio-player`);
      if (player) {
        player.src = url;
        player.hidden = false;
        player.play().catch(() => {});
      }
      const link = document.createElement("a");
      link.href = url;
      link.download = `cor_ad_cor_${target}_${state.date}.mp3`;
      link.click();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = prevLabel;
    }
  }
}

function renderSeasonGuide(guide) {
  if (!guide) return;
  if (els.colorDot && guide.colour_meaning) {
    els.colorDot.title = guide.colour_meaning;
  }
  if (els.season && guide.spiritual_focus) {
    els.season.title = guide.spiritual_focus;
  }
  if (els.marianAntiphonTitle && guide.marian_antiphon_title) {
    els.marianAntiphonTitle.textContent = guide.marian_antiphon_title;
  }
  if (els.marianAntiphonText && guide.marian_antiphon_text) {
    els.marianAntiphonText.textContent = guide.marian_antiphon_text;
  }
}

async function loadBookmarks(search) {
  if (!els.bookmarksList) return;
  const query = search === undefined ? (els.bookmarksSearchInput?.value || "").trim() : search;
  try {
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    const data = await cachedJson(`/api/v1/bookmarks${params.toString() ? `?${params}` : ""}`);
    const list = data.bookmarks || [];
    if (els.bookmarksTitle) {
      els.bookmarksTitle.textContent = `Saved Reflections (${list.length})`;
    }
    if (list.length === 0) {
      els.bookmarksList.innerHTML = `<p class="muted-placeholder">Click "Save Reflection" on any briefing, check-in, Examen, or Lectio Divina to keep it here.</p>`;
      return;
    }
    els.bookmarksList.innerHTML = list
      .map(
        (b) => `
        <details class="reading-item">
          <summary>
            <span>${escapeHtml(b.title)}</span>
            <span class="reading-citation">${escapeHtml(b.liturgical_date)} &bull; ${escapeHtml(b.category)}</span>
          </summary>
          <div class="reading-text">
            <div style="margin-bottom:0.6rem;">${renderReflectionHtml(b.content)}</div>
            <button type="button" class="btn-ghost btn-delete-bookmark" data-bookmark-id="${b.id}">
              Remove Bookmark
            </button>
          </div>
        </details>
      `
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

async function handleBookmarkClick(event) {
  const saveBtn = event.target.closest(".btn-bookmark");
  if (saveBtn) {
    const target = saveBtn.dataset.bookmarkTarget;
    const content = (state.reflections[target] || "").trim();
    if (!content) return;
    const labelMap = {
      daily: "5 Minutes Before Mass",
      checkin: "Personal Check-In",
      examen: "Evening Ignatian Examen",
      lectio: "Lectio Divina",
    };
    const title = `${labelMap[target] || "Reflection"} — ${state.liturgy?.celebration_title || state.date}`;
    saveBtn.disabled = true;
    try {
      const res = await fetch("/api/v1/bookmarks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          liturgical_date: state.date,
          category: target,
          title,
          content,
          ccc_citations: state.cccCitations.map((c) => c.citation),
        }),
      });
      if (res.ok) {
        saveBtn.textContent = "Saved ✓";
        await loadBookmarks();
        setTimeout(() => {
          saveBtn.textContent = "Save Reflection";
        }, 2000);
      }
    } finally {
      saveBtn.disabled = false;
    }
    return;
  }

  const delBtn = event.target.closest(".btn-delete-bookmark");
  if (delBtn) {
    const id = delBtn.dataset.bookmarkId;
    await fetch(`/api/v1/bookmarks/${id}`, { method: "DELETE" });
    await loadBookmarks();
  }
}

async function loadPrayers() {
  if (!els.prayersList) return;
  try {
    const data = await cachedJson("/api/v1/prayers");
    state.prayers = data.prayers || [];
    els.prayersList.innerHTML = state.prayers
      .map(
        (p) => `
        <details class="reading-item">
          <summary>
            <span>${escapeHtml(p.title)}</span>
            <span class="reading-citation">${escapeHtml(p.moment)}</span>
          </summary>
          <div class="reading-text">
            <div style="font-family:var(--font-sans); font-size:0.78rem; color:var(--text-muted); margin-bottom:0.4rem;">
              ${escapeHtml(p.attribution)}
            </div>
            <div id="prayer-text-${escapeHtml(p.slug)}">${escapeHtml(p.text)}</div>
            <div class="action-row" style="margin-top:0.5rem;">
              <button type="button" class="btn-ghost" data-prayer-action="listen" data-slug="${escapeHtml(p.slug)}">Listen</button>
              <button type="button" class="btn-ghost" data-prayer-action="mp3" data-slug="${escapeHtml(p.slug)}">MP3</button>
              ${
                p.latin_text
                  ? `<button type="button" class="btn-ghost prayer-latin-toggle" data-slug="${escapeHtml(p.slug)}">Show Latin</button>`
                  : ""
              }
            </div>
          </div>
        </details>
      `
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

async function loadBibleBooks() {
  if (!els.bibleBookSelect) return;
  try {
    const data = await cachedJson("/api/v1/bible/books");
    els.bibleBookSelect.innerHTML = (data.books || [])
      .map(
        (b) =>
          `<option value="${escapeHtml(b.name)}">${escapeHtml(b.name)} (${
            b.testament === "Old Testament" ? "OT" : "NT"
          })</option>`
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

async function lookupScripture(reference) {
  if (!els.scriptureResult) return;
  const ref = (reference || "").trim();
  if (ref.length < 3) {
    if (els.scriptureInput) els.scriptureInput.focus();
    return;
  }
  els.scriptureResult.innerHTML = `<p class="muted-placeholder">Opening ${escapeHtml(ref)}...</p>`;
  try {
    const params = new URLSearchParams({ reference: ref, offline: String(state.offline) });
    const data = await cachedJson(`/api/v1/bible/passage?${params}`);
    state.lastScripture = data;

    const highlights = prefs.get("verseHighlights", {});
    const verses = Array.isArray(data.verses) ? data.verses : [];
    const paragraphs = verses.length
      ? verses
          .map((verse) => {
            const key = `${verse.book}|${verse.chapter}:${verse.verse}`;
            const highlighted = Boolean(highlights[key]);
            return `
              <div class="scripture-verse ${highlighted ? "highlighted" : ""}" data-verse-key="${escapeHtml(key)}">
                <span class="verse-num">${verse.verse}</span>
                <span class="verse-text">${escapeHtml(verse.text)}</span>
                <button type="button" class="verse-action" data-verse-action="highlight" aria-label="Highlight verse ${verse.verse}">
                  ${highlighted ? "★" : "☆"}
                </button>
                <button type="button" class="verse-action" data-verse-action="save" aria-label="Save verse ${verse.verse}">
                  &#43;
                </button>
              </div>`;
          })
          .join("")
      : String(data.text || "")
          .split(/\n+/)
          .map((line) => line.trim())
          .filter(Boolean)
          .map((line) => `<p style="margin:0 0 0.45rem;">${escapeHtml(line)}</p>`)
          .join("");
    els.scriptureResult.innerHTML = `
      <div class="ccc-item">
        <div class="ccc-item-header">
          <span class="ccc-badge">${escapeHtml(data.reference)}</span>
          <span class="ccc-section-title">
            ${escapeHtml(data.translation)}${data.source === "cache" ? " &bull; cached for offline" : ""}
          </span>
        </div>
        <div class="reading-text" style="font-family:var(--font-serif);">${paragraphs}</div>
        <div class="action-row" style="margin-top:0.6rem;">
          <button type="button" class="btn-audio" data-scripture-action="listen">Listen</button>
          <button type="button" class="btn-audio" data-scripture-action="copy">Copy</button>
          <button type="button" class="btn-audio" data-scripture-action="share">Share</button>
          <button type="button" class="btn-audio" data-scripture-action="save">Save</button>
        </div>
      </div>
    `;
  } catch (err) {
    els.scriptureResult.innerHTML = `<div class="empty-sanctuary-state"><p>${escapeHtml(err.message)}</p></div>`;
  }
}

async function loadDevotions() {
  const [stationsResult, mercyResult, hourResult, sorrowsResult] = await Promise.allSettled([
    cachedJson("/api/v1/devotions/stations"),
    cachedJson("/api/v1/devotions/divine-mercy"),
    cachedJson("/api/v1/devotions/holy-hour"),
    cachedJson("/api/v1/devotions/seven-sorrows"),
  ]);

  if (stationsResult.status === "fulfilled" && els.stationsList) {
    const data = stationsResult.value;
    const stations = (data.stations || [])
      .map(
        (s) => `
        <details class="reading-item">
          <summary>
            <span>${s.number}. ${escapeHtml(s.title)}</span>
            <span class="reading-citation">${escapeHtml(s.scripture)}</span>
          </summary>
          <div class="reading-text">
            <p style="margin:0 0 0.5rem;">${escapeHtml(s.meditation)}</p>
            <p style="margin:0; font-style:italic; color:var(--text-muted);">${escapeHtml(s.prayer)}</p>
          </div>
        </details>
      `
      )
      .join("");
    els.stationsList.innerHTML = `
      <p class="muted-placeholder" style="margin-bottom:0.6rem;">${escapeHtml(data.opening)}</p>
      ${stations}
      <p class="muted-placeholder" style="margin-top:0.6rem;">${escapeHtml(data.closing)}</p>
    `;
  }

  if (sorrowsResult.status === "fulfilled" && els.sevenSorrowsList) {
    const data = sorrowsResult.value;
    els.sevenSorrowsList.innerHTML = `
      <p class="muted-placeholder" style="white-space:pre-line; margin-bottom:0.6rem;">${escapeHtml(data.opening)}</p>
      ${(data.sorrows || [])
        .map(
          (s) => `
        <details class="reading-item">
          <summary>
            <span>${s.number}. ${escapeHtml(s.title)}</span>
            <span class="reading-citation">${escapeHtml(s.scripture)}</span>
          </summary>
          <div class="reading-text">
            <p style="margin:0 0 0.5rem;">${escapeHtml(s.meditation)}</p>
            <p style="margin:0; font-style:italic; color:var(--text-muted);">${escapeHtml(data.decade_prayer)}</p>
          </div>
        </details>`
        )
        .join("")}
      <p class="muted-placeholder" style="white-space:pre-line; margin-top:0.6rem;">${escapeHtml(data.closing)}</p>
    `;
  }

  if (hourResult.status === "fulfilled" && els.holyHourList) {
    const data = hourResult.value;
    const meditations = (data.meditations || [])
      .map(
        (m) => `
        <details class="reading-item">
          <summary>
            <span>${escapeHtml(m.title)}</span>
            <span class="reading-citation">${escapeHtml(m.scripture)}</span>
          </summary>
          <div class="reading-text">${escapeHtml(m.reflection)}</div>
        </details>
      `
      )
      .join("");
    els.holyHourList.innerHTML = `
      <details class="reading-item">
        <summary><span>Opening Hymn</span><span class="reading-citation">O Salutaris Hostia</span></summary>
        <div class="reading-text" style="white-space:pre-line;">${escapeHtml(data.opening_hymn)}</div>
      </details>
      <p class="muted-placeholder" style="margin:0.6rem 0;">${escapeHtml(data.exposition_prayer)}</p>
      ${meditations}
      <p class="muted-placeholder" style="margin:0.6rem 0;">${escapeHtml(data.silence_guidance)}</p>
      <details class="reading-item">
        <summary><span>Closing Hymn</span><span class="reading-citation">Tantum Ergo</span></summary>
        <div class="reading-text" style="white-space:pre-line;">${escapeHtml(data.closing_hymn)}</div>
      </details>
      <p class="muted-placeholder" style="margin-top:0.6rem;">${escapeHtml(data.benediction_prayer)}</p>
    `;
  }

  if (mercyResult.status === "fulfilled" && els.divineMercyList) {
    const data = mercyResult.value;
    const decades = (data.decades || [])
      .map(
        (d) => `
        <details class="reading-item">
          <summary>
            <span>Decade ${d.number}: ${escapeHtml(d.mystery)}</span>
            <span class="reading-citation">10 beads</span>
          </summary>
          <div class="reading-text">
            <p style="margin:0 0 0.5rem;">${escapeHtml(d.meditation)}</p>
            <p style="margin:0 0 0.4rem;"><strong>On the large bead:</strong> ${escapeHtml(data.decade_invocation)}</p>
            <p style="margin:0; font-style:italic;">10&times; ${escapeHtml(data.short_invocation)}</p>
          </div>
        </details>
      `
      )
      .join("");
    els.divineMercyList.innerHTML = `
      <p class="muted-placeholder" style="white-space:pre-line; margin-bottom:0.6rem;">${escapeHtml(data.opening)}</p>
      ${decades}
      <p class="muted-placeholder" style="white-space:pre-line; margin-top:0.6rem;">${escapeHtml(data.closing)}</p>
    `;
  }
}

async function loadExamination() {
  if (!els.examinationList) return;
  try {
    const data = await cachedJson("/api/v1/confession/examination");
    state.examination = data;
    if (els.examinationNote) els.examinationNote.textContent = data.pastoral_note || "";
    if (els.examinationHowTo) els.examinationHowTo.textContent = data.how_to || "";
    els.examinationList.innerHTML = (data.commandments || [])
      .map(
        (c) => `
        <details class="reading-item">
          <summary>
            <span>${c.number}. ${escapeHtml(c.title)}</span>
            <span class="reading-citation">${(c.questions || []).length} questions</span>
          </summary>
          <div class="reading-text">
            ${(c.questions || [])
              .map(
                (q, idx) => `
              <label class="examination-question">
                <input type="checkbox" data-exam-q="${c.number}-${idx}" />
                <span>${escapeHtml(q)}</span>
              </label>`
              )
              .join("")}
          </div>
        </details>
      `
      )
      .join("");
    if (els.actOfContrition) els.actOfContrition.textContent = data.act_of_contrition || "";
    if (els.confessionalGuide) {
      els.confessionalGuide.innerHTML = (data.confessional_guide || [])
        .map((step) => `<p style="margin:0 0 0.5rem;">${escapeHtml(step)}</p>`)
        .join("");
    }
    const savedExam = prefs.get(`exam:${state.date}`, {});
    els.examinationList.querySelectorAll("input[data-exam-q]").forEach((box) => {
      box.checked = Boolean(savedExam[box.dataset.examQ]);
    });
    renderWalkthrough();
  } catch {
    // Non-blocking
  }
}

function walkthroughSteps() {
  const exam = state.examination;
  const contrition = exam?.act_of_contrition || "O my God, I am heartily sorry for having offended you...";
  const guide = exam?.confessional_guide || [];
  const note = exam?.pastoral_note || "";
  return [
    {
      title: "1. Prepare",
      html: `
        <p>Find a quiet place and take one slow breath. You are not going to a courtroom; you are going to meet mercy.</p>
        <p><em>Come, Holy Spirit. Give me light to see myself honestly and courage to bring what I see to Confession.</em></p>
        <p class="muted-placeholder">When you are ready, move to the examination.</p>
      `,
    },
    {
      title: "2. Examine",
      html: `
        <p>Use the Examination of Conscience above. Read each commandment slowly and notice what stirs.</p>
        ${note ? `<p class="muted-placeholder">${escapeHtml(note)}</p>` : ""}
        <p>You do not need a perfect list. Bring the one or two things God is showing you.</p>
      `,
    },
    {
      title: "3. Be Sorry",
      html: `
        <p>Sorrow is not self-hatred. It is turning toward the Father who runs to meet you.</p>
        <p style="font-family:var(--font-serif);">${escapeHtml(contrition)}</p>
      `,
    },
    {
      title: "4. Confess",
      html: `
        <p>Say it simply. The priest is there to help you, not to trap you.</p>
        ${guide.map((step) => `<p>${escapeHtml(step)}</p>`).join("")}
      `,
    },
    {
      title: "5. Give Thanks",
      html: `
        <p>Your sins are forgiven. Do your penance, thank God, and let it go.</p>
        <p><em>Thank you, Father, for your mercy. Help me to begin again in peace.</em></p>
        <p class="muted-placeholder">Optional: after Confession you can clear your saved reflections with "Wipe Memory" above for a clean slate.</p>
      `,
    },
  ];
}

function renderWalkthrough() {
  if (!els.walkthroughBody) return;
  const steps = walkthroughSteps();
  const step = Math.min(Math.max(state.walkthroughStep, 0), steps.length - 1);
  state.walkthroughStep = step;
  if (els.walkthroughTitle) els.walkthroughTitle.textContent = steps[step].title;
  if (els.walkthroughProgress) {
    els.walkthroughProgress.textContent = `Step ${step + 1} of ${steps.length}`;
  }
  els.walkthroughBody.innerHTML = steps[step].html;
  if (els.walkthroughBack) els.walkthroughBack.disabled = step === 0;
  if (els.walkthroughNext) {
    els.walkthroughNext.textContent = step === steps.length - 1 ? "Begin Again" : "Next";
  }
}

async function loadIntentions() {
  if (!els.intentionsList) return;
  try {
    const res = await fetch("/api/v1/intentions");
    if (!res.ok) return;
    const data = await res.json();
    const intentions = data.intentions || [];
    state.intentions = intentions;
    renderTodayGlance();
    if (els.intentionsCount) {
      const open = intentions.filter((i) => i.status === "open").length;
      els.intentionsCount.textContent = `${open} open`;
    }
    if (intentions.length === 0) {
      els.intentionsList.innerHTML = `<p class="muted-placeholder">No intentions yet. Add one above and I will keep it before the Lord with you.</p>`;
      return;
    }
    els.intentionsList.innerHTML = intentions
      .map(
        (i) => `
        <div class="memory-entry-item intention-item ${i.status === "answered" ? "answered" : ""}">
          <span>${i.status === "answered" ? "&#10003; " : ""}${escapeHtml(i.text)}</span>
          <span class="memory-entry-meta">${escapeHtml((i.created_at || "").slice(0, 10))}</span>
          <button type="button" class="btn-ghost btn-toggle-intention" data-intention-id="${i.id}" data-intention-status="${i.status}">
            ${i.status === "answered" ? "Reopen" : "Answered"}
          </button>
          <button type="button" class="btn-ghost btn-delete-intention" data-intention-id="${i.id}">Forget</button>
        </div>
      `
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

async function loadNovenaTemplates() {
  if (!els.novenaTemplate) return;
  try {
    const data = await cachedJson("/api/v1/novenas/templates");
    state.novenaTemplates = data.templates || [];
    els.novenaTemplate.innerHTML = state.novenaTemplates
      .map((t) => `<option value="${escapeHtml(t.id)}">${escapeHtml(t.title)}</option>`)
      .join("");
    updateNovenaTemplateDescription();
  } catch {
    // Non-blocking
  }
}

function updateNovenaTemplateDescription() {
  if (!els.novenaTemplate || !els.novenaTemplateDescription) return;
  const chosen = state.novenaTemplates.find((t) => t.id === els.novenaTemplate.value);
  els.novenaTemplateDescription.textContent = chosen ? chosen.description : "";
}

async function loadNovenas() {
  if (!els.novenasList) return;
  try {
    const data = await cachedJson("/api/v1/novenas");
    const novenas = data.novenas || [];
    state.novenas = novenas;
    renderTodayGlance();
    if (els.novenasCount) {
      const active = novenas.filter((n) => n.status === "active").length;
      els.novenasCount.textContent = `${active} active`;
    }
    if (novenas.length === 0) {
      els.novenasList.innerHTML = `<p class="muted-placeholder">No novenas yet. Choose one above to begin nine days of prayer.</p>`;
      return;
    }
    const today = new Date().toISOString().slice(0, 10);
    els.novenasList.innerHTML = novenas
      .map((n) => {
        const prayedToday = n.last_prayed_on === today;
        const focus =
          n.status === "active" ? (n.daily_intentions || [])[n.days_completed] || "" : "";
        const progress = Math.min(100, Math.round((n.days_completed / 9) * 100));
        return `
        <div class="novena-item ${n.status === "completed" ? "completed" : ""}">
          <div class="novena-header">
            <strong>${escapeHtml(n.title)}</strong>
            <span class="memory-entry-meta">
              Day ${n.days_completed} of 9${n.status === "completed" ? " &bull; complete" : ""}
            </span>
          </div>
          ${n.intention ? `<div class="novena-intention">For: ${escapeHtml(n.intention)}</div>` : ""}
          <div class="novena-progress" aria-label="Novena progress"><span style="width:${progress}%"></span></div>
          ${focus ? `<div class="novena-focus">Today's focus: ${escapeHtml(focus)}</div>` : ""}
          ${
            n.prayer
              ? `<details class="reading-item" style="margin-top:0.5rem;">
                   <summary><span>Prayer</span></summary>
                   <div class="reading-text">${escapeHtml(n.prayer)}</div>
                 </details>`
              : ""
          }
          <div class="action-row" style="margin-top:0.5rem;">
            ${
              n.status === "active"
                ? `<button type="button" class="btn-primary btn-pray-novena" data-novena-id="${n.id}" ${prayedToday ? "disabled" : ""}>
                     ${prayedToday ? "Prayed Today ✓" : "Pray Today"}
                   </button>`
                : ""
            }
            <button type="button" class="btn-ghost btn-delete-novena" data-novena-id="${n.id}">Remove</button>
          </div>
        </div>
      `;
      })
      .join("");
  } catch {
    // Non-blocking
  }
}

async function loadCccPlan() {
  if (!els.cccPlanSummary) return;
  try {
    const data = await cachedJson(`/api/v1/ccc/plan?date=${encodeURIComponent(state.date)}`);
    renderCccPlan(data);
  } catch {
    els.cccPlanSummary.textContent =
      "The Catechism reading plan is unavailable offline until it has been loaded once.";
  }
}

function renderCccPlan(day) {
  state.cccPlan = day;
  if (els.cccPlanProgressLabel) {
    els.cccPlanProgressLabel.textContent = `${day.completed_days} / ${day.total_days} days`;
  }
  if (els.cccPlanProgressBar) {
    els.cccPlanProgressBar.style.width = `${day.percent_complete}%`;
  }
  if (els.cccPlanSummary) {
    els.cccPlanSummary.textContent = `Day ${day.day_number} of ${day.total_days} — CCC §${day.start_paragraph}–${day.end_paragraph}${day.completed ? " • completed" : ""}`;
  }
  if (els.btnToggleCccPlan) {
    els.btnToggleCccPlan.textContent = day.completed ? "Mark Incomplete" : "Mark Today Complete";
  }
  if (els.cccPlanList) {
    els.cccPlanList.innerHTML =
      (day.paragraphs || [])
        .map(
          (p) => `
        <details class="reading-item">
          <summary>
            <span>${escapeHtml(p.citation)}</span>
            <span class="reading-citation">${escapeHtml(p.section)}</span>
          </summary>
          <div class="reading-text">${escapeHtml(p.text)}</div>
        </details>
      `
        )
        .join("") ||
      `<p class="muted-placeholder">No Catechism paragraphs indexed for this range.</p>`;
  }
}

async function toggleCccPlan() {
  if (!state.cccPlan) return;
  try {
    const res = await fetch("/api/v1/ccc/plan", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: state.date, completed: !state.cccPlan.completed }),
    });
    if (res.ok) {
      renderCccPlan(await res.json());
    }
  } catch {
    showToast("Could not update the reading plan while offline.", "error");
  }
}

async function loadNtPlan() {
  if (!els.ntPlanSummary) return;
  try {
    const data = await cachedJson(`/api/v1/bible/plan?date=${encodeURIComponent(state.date)}`);
    renderNtPlan(data);
  } catch {
    els.ntPlanSummary.textContent =
      "The New Testament plan is unavailable offline until it has been loaded once.";
  }
}

function renderNtPlan(day) {
  state.ntPlan = day;
  if (els.ntPlanProgressLabel) {
    els.ntPlanProgressLabel.textContent = `${day.completed_days} / ${day.total_days} days`;
  }
  if (els.ntPlanProgressBar) {
    els.ntPlanProgressBar.style.width = `${day.percent_complete}%`;
  }
  if (els.ntPlanSummary) {
    const chapters = (day.chapters || []).length;
    els.ntPlanSummary.textContent =
      `Day ${day.day_number} of ${day.total_days}` +
      (chapters ? ` — ${chapters} chapter${chapters === 1 ? "" : "s"}` : " — a day of rest") +
      (day.completed ? " • completed" : "");
  }
  if (els.ntPlanChapters) {
    els.ntPlanChapters.innerHTML =
      (day.chapters || [])
        .map(
          (reference) =>
            `<button type="button" class="chip-btn nt-chapter-chip" data-reference="${escapeHtml(reference)}">${escapeHtml(reference)}</button>`
        )
        .join("") ||
      `<span class="muted-placeholder">No assigned chapters today. Rest with the Word you have already read.</span>`;
  }
  if (els.btnToggleNtPlan) {
    els.btnToggleNtPlan.textContent = day.completed ? "Mark Incomplete" : "Mark Today Complete";
  }
}

async function toggleNtPlan() {
  if (!state.ntPlan) return;
  try {
    const res = await fetch("/api/v1/bible/plan", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: state.date, completed: !state.ntPlan.completed }),
    });
    if (res.ok) renderNtPlan(await res.json());
  } catch {
    showToast("Could not update the reading plan while offline.", "error");
  }
}

async function searchSaints(query) {
  if (!els.saintsSearchResults) return;
  const q = (query || "").trim();
  if (q.length < 2) {
    els.saintsSearchInput?.focus();
    return;
  }
  els.saintsSearchResults.innerHTML = `<p class="muted-placeholder">Searching the liturgical year for "${escapeHtml(q)}"...</p>`;
  try {
    const params = new URLSearchParams({ q, offline: String(state.offline) });
    const data = await cachedJson(`/api/v1/saints/search?${params}`);
    const results = data.results || [];
    if (results.length === 0) {
      els.saintsSearchResults.innerHTML = `<p class="muted-placeholder">No celebrations matched "${escapeHtml(q)}" in ${data.year}.</p>`;
      return;
    }
    els.saintsSearchResults.innerHTML = results
      .map(
        (r) => `
        <button type="button" class="calendar-row" data-cal-date="${escapeHtml(r.date)}">
          <span class="liturgy-dot" data-colour="${escapeHtml(r.colour || "green")}"></span>
          <span class="calendar-date-label">${escapeHtml(String(r.date).slice(5))}</span>
          <span style="flex:1;">${escapeHtml(r.title)}</span>
          <span class="reading-citation">${escapeHtml(r.rank)}</span>
        </button>
      `
      )
      .join("");
  } catch {
    els.saintsSearchResults.innerHTML = `<p class="muted-placeholder">Saint search is unavailable offline until this year has been loaded once.</p>`;
  }
}

async function loadLitanies() {
  if (!els.litaniesList) return;
  try {
    const data = await cachedJson("/api/v1/litanies");
    els.litaniesList.innerHTML = (data.litanies || [])
      .map(
        (litany) => `
        <details class="reading-item">
          <summary>
            <span>${escapeHtml(litany.title)}</span>
            <span class="reading-citation">litany</span>
          </summary>
          <div class="reading-text">
            <p style="margin:0 0 0.5rem; font-style:italic; color:var(--text-muted);">${escapeHtml(litany.description)}</p>
            ${(litany.opening || [])
              .map((line) => `<p style="margin:0 0 0.35rem;">${escapeHtml(line)}</p>`)
              .join("")}
            ${(litany.invocations || [])
              .map(
                (line) =>
                  `<p style="margin:0 0 0.35rem;">${escapeHtml(line)}${
                    litany.response ? ` <em>${escapeHtml(litany.response)}</em>` : ""
                  }</p>`
              )
              .join("")}
            ${
              litany.closing
                ? `<p style="margin-top:0.6rem; font-style:italic;">${escapeHtml(litany.closing)}</p>`
                : ""
            }
          </div>
        </details>
      `
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

async function loadCustomPrayers() {
  if (!els.customPrayersList) return;
  try {
    const data = await cachedJson("/api/v1/prayers/custom");
    const prayers = data.prayers || [];
    if (prayers.length === 0) {
      els.customPrayersList.innerHTML = "";
      return;
    }
    els.customPrayersList.innerHTML = prayers
      .map(
        (p) => `
        <details class="reading-item">
          <summary>
            <span>${escapeHtml(p.title)}</span>
            <span class="reading-citation">my prayer</span>
          </summary>
          <div class="reading-text">
            <div>${escapeHtml(p.text)}</div>
            ${p.latin_text ? `<p style="margin-top:0.4rem; font-style:italic;">${escapeHtml(p.latin_text)}</p>` : ""}
            <button type="button" class="btn-ghost btn-delete-custom-prayer" data-id="${p.id}" style="margin-top:0.5rem;">
              Remove
            </button>
          </div>
        </details>
      `
      )
      .join("");
  } catch {
    // Non-blocking
  }
}

function rosaryPrayerForState() {
  const mystery = state.rosaryMysteries[state.rosaryDecade - 1];
  const mysteryLines = mystery
    ? `Contemplate: ${mystery.number}. ${mystery.title}\n${mystery.scripture} • Fruit: ${mystery.fruit}\n\n`
    : "";
  if (state.rosaryBead === 0) {
    return {
      title: `Decade ${state.rosaryDecade} of 5 — Our Father`,
      text: `${mysteryLines}${ROSARY_PRAYERS.ourFather}`,
    };
  }
  if (state.rosaryBead <= 10) {
    return { title: `Hail Mary ${state.rosaryBead} of 10`, text: ROSARY_PRAYERS.hailMary };
  }
  let text = `${ROSARY_PRAYERS.gloryBe}\n\n${ROSARY_PRAYERS.fatima}`;
  if (state.rosaryDecade === 5) {
    text += `\n\n${ROSARY_PRAYERS.hailHolyQueen}`;
  }
  return { title: "Glory Be & Fatima Prayer", text };
}

function persistRosaryState() {
  prefs.set("rosary", { decade: state.rosaryDecade, bead: state.rosaryBead });
}

function renderRosaryBeads() {
  if (!els.beadRow) return;
  els.beadDecadeLabel.textContent = `Decade ${state.rosaryDecade} of 5`;
  if (state.rosaryBead === 0) {
    els.beadStepLabel.textContent = "Our Father (0 / 10 Hail Marys)";
  } else if (state.rosaryBead <= 10) {
    els.beadStepLabel.textContent = `Hail Mary ${state.rosaryBead} of 10`;
  } else {
    els.beadStepLabel.textContent = "Glory Be & Fatima Prayer";
  }

  const beads = [];
  for (let i = 0; i <= 10; i += 1) {
    const cls = i === 0 ? "bead-dot bead-of" : "bead-dot";
    const prayed = state.rosaryBead > i ? " prayed" : "";
    beads.push(`<span class="${cls}${prayed}" title="${i === 0 ? "Our Father" : `Hail Mary ${i}`}"></span>`);
  }
  els.beadRow.innerHTML = beads.join("");

  if (els.rosaryPrayer) {
    const prayer = rosaryPrayerForState();
    els.rosaryPrayer.innerHTML = `<strong>${escapeHtml(prayer.title)}</strong><p>${escapeHtml(prayer.text)}</p>`;
  }
}

function advanceRosaryBead() {
  if (state.rosaryBead < 11) {
    state.rosaryBead += 1;
  } else if (state.rosaryDecade < 5) {
    state.rosaryDecade += 1;
    state.rosaryBead = 0;
  } else {
    playGentleChime();
    state.rosaryDecade = 1;
    state.rosaryBead = 0;
  }
  persistRosaryState();
  renderRosaryBeads();
}

function restoreSession() {
  const params = new URLSearchParams(window.location.search);
  const validModes = ["daily", "checkin", "examen", "confession", "lectio"];
  const validSources = ["readings", "catechism", "devotions", "calendar"];
  const requestedMode = params.get("tab") || prefs.get("modeTab", "daily");
  const requestedSource = params.get("source") || prefs.get("sourceTab", "readings");
  switchTab(validModes.includes(requestedMode) ? requestedMode : "daily");
  switchSourceTab(validSources.includes(requestedSource) ? requestedSource : "readings");

  const rosaryState = prefs.get("rosary", null);
  if (rosaryState && Number.isInteger(rosaryState.decade) && Number.isInteger(rosaryState.bead)) {
    state.rosaryDecade = Math.min(5, Math.max(1, rosaryState.decade));
    state.rosaryBead = Math.min(11, Math.max(0, rosaryState.bead));
  }

  const savedTimer = prefs.get("timer", null);
  if (savedTimer && Number.isInteger(savedTimer.seconds) && savedTimer.seconds > 0) {
    state.timerSeconds = savedTimer.seconds;
    state.timerRemaining = Number.isInteger(savedTimer.remaining)
      ? Math.max(0, savedTimer.remaining)
      : savedTimer.seconds;
  }
}

async function init() {
  applyPreferences();
  bindEvents();
  restoreSession();
  renderTimer();
  renderRosaryBeads();
  renderWalkthrough();
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/static/sw.js").catch(() => {});
  }
  await checkEngineHealth();
  // Boot every independent section in parallel so a slow live readings fetch
  // never blocks the prayer treasury, devotions, or saved memory from appearing.
  await Promise.all([
    loadLiturgyContext(),
    loadSeasonMemory(),
    loadBookmarks(),
    loadPrayers(),
    loadDevotions(),
    loadExamination(),
    loadIntentions(),
    loadNovenaTemplates(),
    loadNovenas(),
    loadBibleBooks(),
    loadLitanies(),
    loadCustomPrayers(),
    loadRhythm(),
    loadStreaks(),
    loadPrayerJournal(),
    loadPrayerRule(),
    loadAnnualReview(),
  ]);
  renderTodayGlance();
}

init();
