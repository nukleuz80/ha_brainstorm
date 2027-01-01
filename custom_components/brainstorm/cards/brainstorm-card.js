import { LEVEL_CSS, SOCIAL_CSS, BRING_SEND_CSS, bringBadge, bringSentText, unblockedText, canSendToBring, renderBringSend, canHandOver, canHandOverProject, canMakeReward, choreopsBadge, choreopsRewardBadge, renderChoreHandover, renderChoreProject, renderChoreReward, commentBadge, renderComments, renderTrash, renderSpeech, renderTemplates, saveAsTemplate, needsPersonalData, reactionBadges, voteBadge, addMoreFields, levelLabel, uiLevel, MARKERS, NODE_SHAPES, NUMBERING, numberingLabel, parentOptions, shapeLabel, sortChoices, alexaEchos, habitBadge, habitField, readHabit, snoozeBadge, snoozeField, readSnooze, SNOOZE_CHOICES, snoozeDay, snoozeLabel, parseSnoozeInput, renderHabit, myDayBadge, myDayOptions, myDayRank, repeatBadge, repeatOptions, readRotation, rotationFields, rotationInvalid, wireRotation, emptyFilter, ideaMatches, loadRules, ruleFor, numberLabels, attachmentBadge, blockedBadge, dateLocale, dueFromInputValues, dueInputFormat, dueInputValues, formatDueInput, formatText, ideaMarkers, inProgressBadge, timeBadge, markerBadges, markerIcon, markerLabel, nextProgress, parseDueInput, progressBadge, renderAttachments, setLanguage, shortDate, t, linkedListMark, linkedListOf, linkedListSign, linkedListText, batteriesBringText, batteriesNeeded, calendarBadge, calendarOptions, readCalendar, renderStatistics, MIC_CSS, loadSessionLinks, sendToSession, micAvailable, micTextarea, startDictation, wireMics } from "./brainstorm-i18n.js?v=2.0.0-beta.74";

// Same check as isSample() in brainstorm-onboarding.js, without loading it
const hasSampleTag = (idea) => Array.isArray(idea && idea.tags)
  && idea.tags.some((tag) => ["beispiel", "example"].includes(String(tag).toLowerCase()));

/**
 * Brainstorm Card for Home Assistant
 * Modern, sleek quick capture and idea manager
 * Version 2.0.0-beta.74 - Fixes aus dem Codex-Review (Wiederholung, Zeiten, Store, Karte)
 */
// The bulb lies next to this file, wherever Home Assistant serves it from
const BULB_URL = new URL("./brainstorm-bulb.svg", import.meta.url).href;

const BRAINSTORM_CARD_DEFAULTS = {
  title: "Brainstorm Hub",
  sensor: "sensor.brainstorm_ideen_ubersicht",
  show_last_alexa: false,
  last_alexa_entity: "sensor.last_alexa",
  color_mode: "multicolor",
  default_category: "all",
  max_items: 0,
  show_logo: true,
  show_quick_input: true,
  show_mic: true,
  show_search: true,
  show_categories: true,
  hide_empty_categories: true,
  compact_mode: false,
  show_badge: true,
  show_mindmap_button: true,
  show_color_toggle: true,
  show_source_icons: true,
  show_timestamps: true,
  allow_edit: true,
  allow_delete: true,
};

const IDEA_PRIORITY_RANK = new Map([
  ["urgent", 0], ["high", 1], ["medium", 2], ["low", 3],
]);

const IDEA_LIST_SORTS = { manual: 1, priority: 1, oldest: 1, newest: 1 };

class BrainstormCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._selectedCategory = "all";
    this._ideaListSort = "manual";
    this._viewMode = "list"; // 'list' | 'mindmap'
    // Rules from the mind map color fitting notes here as well
    this._rules = [];
    this._rulesLoaded = false;
    this._onKeyDown = (event) => {
      if (event.key !== "Escape") return;
      const menu = this.shadowRoot.getElementById("appleContextMenu");
      const modal = this.shadowRoot.getElementById("mindmapModal");
      if (this._isDialogOpen) this._closeDialog();
      else if (menu?.style.display === "flex") this._closeContextMenu();
      else if (modal?.style.display === "flex") modal.style.display = "none";
    };
    this._onRulesChanged = (e) => {
      this._rules = (e.detail && e.detail.rules) || [];
      this._lastUpdated = null;
      if (this._initialized && !this._isDialogOpen) this._updateContent();
    };
    this._config = { ...BRAINSTORM_CARD_DEFAULTS };
    let savedColorMode = "multicolor";
    try {
      savedColorMode = localStorage.getItem("brainstorm_color_mode") || "multicolor";
    } catch {}
    this._colorMode = savedColorMode; // 'multicolor' | 'theme'
    this._lastColorMode = null;
    this._lastAlexaKey = null;
    this._initialized = false;
    this._lastUpdated = null;
    this._lastCategory = "all";
    this._isDialogOpen = false;
  }

  static async getConfigElement() {
    if (window.loadCardHelpers) {
      try {
        const helpers = await window.loadCardHelpers();
        if (helpers && helpers.createCardElement) {
          await helpers.createCardElement({ type: "entities", entities: [] });
        }
      } catch {}
    }
    return document.createElement("brainstorm-card-editor");
  }

  getConfigElement() {
    return BrainstormCard.getConfigElement();
  }

  static getStubConfig(hass) {
    return {
      ...BRAINSTORM_CARD_DEFAULTS,
      show_last_alexa: false,
      last_alexa_entity: "sensor.last_alexa",
    };
  }

  setConfig(config) {
    if (!config) config = {};
    this._rawConfig = config;
    const parsedConfig = { ...BRAINSTORM_CARD_DEFAULTS };
    for (const key of Object.keys(BRAINSTORM_CARD_DEFAULTS)) {
      if (key in config) {
        if (typeof BRAINSTORM_CARD_DEFAULTS[key] === "boolean") {
          parsedConfig[key] = config[key] === true || config[key] === "true";
        } else if (typeof BRAINSTORM_CARD_DEFAULTS[key] === "number") {
          parsedConfig[key] = Number(config[key]) || 0;
        } else {
          parsedConfig[key] = config[key];
        }
      }
    }
    this._config = { ...config, ...parsedConfig };

    if (config.color_mode) {
      this._colorMode = config.color_mode;
    }
    this._restoreSelectedCategory();
    this._restoreIdeaListSort();
    const sortSelect = this.shadowRoot.getElementById("ideaListSort");
    if (sortSelect) sortSelect.value = this._ideaListSort;
    if (
      this._config.default_category &&
      !this._hasSavedCategory &&
      (!this._initialized || this._selectedCategory === "all")
    ) {
      this._selectedCategory = String(this._config.default_category).trim();
    }
    this._lastUpdated = null; // Force refresh on config change
    this._lastColorMode = null;
    if (this._initialized) {
      this._updateContent();
    }
  }

  _restoreIdeaListSort() {
    const { sensor, title } = this._config;
    const storageKey = `brainstorm_list_sort_${JSON.stringify([sensor, title])}`;
    if (this._ideaListSortStorageKey === storageKey) return;
    this._ideaListSortStorageKey = storageKey;
    this._ideaListSort = "manual";
    try {
      const saved = localStorage.getItem(storageKey);
      if (Object.hasOwn(IDEA_LIST_SORTS, saved)) this._ideaListSort = saved;
    } catch {
      // The sort still works for the current card if browser storage is unavailable.
    }
  }

  _categoryStorageKey() {
    const title = (this._config && this._config.title) || "default";
    return `brainstorm_selected_category_list_${title}`;
  }

  _restoreSelectedCategory() {
    if (this._categoryRestored) return;
    this._categoryRestored = true;
    try {
      const saved = localStorage.getItem(this._categoryStorageKey());
      if (saved) {
        this._selectedCategory = saved;
        this._hasSavedCategory = true;
      }
    } catch (e) {
      // Without browser storage the card simply starts with its default
    }
  }

  _collapsedStorageKey() {
    const title = (this._config && this._config.title) || "default";
    return `brainstorm_collapsed_${title}`;
  }

  // Main tasks whose subtasks are folded away, remembered per card and browser
  _collapsedIds() {
    if (!this._collapsed) {
      this._collapsed = new Set();
      try {
        const saved = JSON.parse(localStorage.getItem(this._collapsedStorageKey()) || "[]");
        if (Array.isArray(saved)) saved.forEach((id) => this._collapsed.add(String(id)));
      } catch (e) {
        // Without browser storage every main task starts unfolded
      }
    }
    return this._collapsed;
  }

  _toggleCollapsed(id) {
    const collapsed = this._collapsedIds();
    if (collapsed.has(id)) collapsed.delete(id);
    else collapsed.add(id);
    try {
      localStorage.setItem(this._collapsedStorageKey(), JSON.stringify([...collapsed]));
    } catch (e) {
      // Without browser storage the folding only lasts until the next reload
    }
    // The list is only redrawn on changes, so ask for it explicitly
    this._lastUpdated = null;
    this._updateContent();
  }

  _categoryListStorageKey() {
    const title = this._config.title || "default";
    return `brainstorm_category_lists_folded_${title}`;
  }

  _collapsedCategoryLists(searching) {
    const query = searching ? this._searchQuery.trim() : null;
    if (query !== this._categoryListFoldQuery) {
      this._categoryListFoldQuery = query;
      this._searchCategoryListFolds = new Set();
    }
    // Reveal matching categories for each new query without changing the saved grid.
    if (searching) return this._searchCategoryListFolds;

    const key = this._categoryListStorageKey();
    if (this._categoryListFoldKey !== key) {
      this._categoryListFoldKey = key;
      this._categoryListFolds = new Set();
      try {
        const saved = JSON.parse(localStorage.getItem(key) || "[]");
        if (Array.isArray(saved)) this._categoryListFolds = new Set(saved);
      } catch {
        // The current card can still fold lists without browser storage.
      }
    }
    return this._categoryListFolds;
  }

  _setCategoryListsFolded(categories, folded, searching) {
    const collapsed = this._collapsedCategoryLists(searching);
    for (const category of categories) {
      if (folded) collapsed.add(category);
      else collapsed.delete(category);
    }
    if (!searching) {
      try {
        localStorage.setItem(this._categoryListStorageKey(), JSON.stringify([...collapsed]));
      } catch {}
    }
    this._lastUpdated = null;
    this._updateContent();

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const angles = folded ? [0, -90] : [-90, 0];
    for (const button of this.shadowRoot.querySelectorAll(".category-list-toggle")) {
      if (categories.includes(button.dataset.category)) {
        button.querySelector(".category-chevron").animate(
          angles.map((angle) => ({ transform: `rotate(${angle}deg)` })),
          { duration: 160, easing: "ease-out" },
        );
      }
    }
  }

  _pillsFoldedKey() {
    const title = (this._config && this._config.title) || "default";
    return `brainstorm_pills_folded_${title}`;
  }

  _pillsFolded() {
    try {
      return localStorage.getItem(this._pillsFoldedKey()) === "1";
    } catch (e) {
      return this._categoriesFolded ?? false;
    }
  }

  // The saved preference only affects narrow cards.
  _setPillsFolded(folded) {
    this._categoriesFolded = folded;
    try {
      localStorage.setItem(this._pillsFoldedKey(), folded ? "1" : "0");
    } catch (e) {
      // Without browser storage the folding only lasts until the next reload
    }
    this._lastUpdated = null;
    this._updateContent();
    this.shadowRoot.getElementById("foldCategoriesBtn")?.focus({ preventScroll: true });
  }

  _pillFoldLabel(folded, count) {
    return folded
      ? t("Kategorien ({count})", { count })
      : t("Einklappen");
  }

  _saveSelectedCategory() {
    try {
      localStorage.setItem(this._categoryStorageKey(), this._selectedCategory);
    } catch (e) {
      // Without browser storage the selection only lasts until the next reload
    }
  }

  // The selected category may have been renamed or deleted in the meantime,
  // also on another device while this card is open
  _checkSavedCategory(categories, showCompleted, renames = {}) {
    const selected = this._selectedCategory;
    if (selected === "all" || (selected === "__completed__" && showCompleted) || categories.includes(selected)) return;
    const renamed = renames[selected];
    this._selectedCategory = renamed && categories.includes(renamed) ? renamed : "all";
    this._saveSelectedCategory();
  }

  _selectCategory(category) {
    if (this._selectedCategory !== category) {
      this._selectedCategory = category;
      this._saveSelectedCategory();
      this._lastUpdated = null;
      this._updateContent();
    }
    this.shadowRoot.querySelector('[role="tab"][aria-selected="true"]')?.focus();
  }

  _renderCategoryTabs(sensor, categories, counts, activeCount, completedCount) {
    const nav = this.shadowRoot.getElementById("pillsContainer");
    const tabList = this.shadowRoot.getElementById("categoryTabs");
    const panels = this.shadowRoot.getElementById("categoryPanels");
    const showTabs = this._config.show_categories === true;
    const restoreFocus = tabList.contains(this.shadowRoot.activeElement);
    const selected = this._selectedCategory;
    const folded = this._pillsFolded();
    const tabs = [
      { key: "all", label: t("Alle"), count: activeCount },
      ...categories.map((key) => ({ key, label: key, count: counts.get(key) || 0 })),
    ];
    if (completedCount > 0) tabs.push({ key: "__completed__", label: t("Erledigt"), count: completedCount });

    nav.hidden = !showTabs;
    nav.classList.toggle("folded", folded);
    tabList.setAttribute("aria-label", t("Kategorien"));
    tabList.innerHTML = showTabs ? tabs.map(({ key, label, count }, index) => {
      const active = selected === key;
      return `<button type="button" class="category-tab" id="category-tab-${index}" role="tab"
        aria-selected="${active}" aria-controls="category-panel-${index}" tabindex="${active ? 0 : -1}" data-cat="${this._escapeHtml(key)}">
        <ha-icon icon="${this._escapeHtml(this._getCategoryIcon(key))}" aria-hidden="true"></ha-icon>
        <span class="category-tab-label">${this._escapeHtml(label)}</span>${linkedListMark(sensor, key)}
        <span class="category-count">${count}</span>
      </button>`;
    }).join("") : "";
    const foldButton = this.shadowRoot.getElementById("foldCategoriesBtn");
    const foldLabel = this._pillFoldLabel(folded, categories.length);
    foldButton.setAttribute("aria-label", foldLabel);
    foldButton.title = foldLabel;
    foldButton.firstElementChild.setAttribute("icon", folded ? "mdi:arrow-expand-horizontal" : "mdi:arrow-collapse-horizontal");
    foldButton.setAttribute("aria-expanded", String(!folded));

    panels.innerHTML = showTabs ? tabs.map(({ key }, index) => {
      const active = selected === key;
      return `<div id="category-panel-${index}" role="tabpanel" aria-labelledby="category-tab-${index}"
        ${active ? 'tabindex="0"' : "hidden"}></div>`;
    }).join("") : "";
    const panel = showTabs ? panels.children[tabs.findIndex(({ key }) => key === selected)] : panels;
    panel.innerHTML = '<div class="ideas-list" id="ideasList"></div>';

    const activeTab = tabList.querySelector('[aria-selected="true"]');
    if (activeTab) {
      if (restoreFocus) activeTab.focus({ preventScroll: true });
      const tabBounds = activeTab.getBoundingClientRect();
      const listBounds = tabList.getBoundingClientRect();
      if (tabBounds.left < listBounds.left) tabList.scrollLeft += tabBounds.left - listBounds.left;
      else if (tabBounds.right > listBounds.right) tabList.scrollLeft += tabBounds.right - listBounds.right;
    }
    return panel.firstElementChild;
  }

  _setupCategoryTabs() {
    const tabList = this.shadowRoot.getElementById("categoryTabs");
    tabList.addEventListener("click", (event) => {
      const tab = event.target.closest('[role="tab"]');
      if (tab) this._selectCategory(tab.dataset.cat);
    });
    tabList.addEventListener("keydown", (event) => {
      const { key } = event;
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(key)) return;
      const tabs = [...tabList.children].filter((tab) => tab.getClientRects().length);
      const index = tabs.indexOf(event.target);
      if (index === -1) return;
      event.preventDefault();
      const rtl = getComputedStyle(tabList).direction === "rtl";
      const step = (key === "ArrowRight") !== rtl ? 1 : -1;
      const target = key === "Home" ? 0 : key === "End" ? tabs.length - 1 : (index + step + tabs.length) % tabs.length;
      this._selectCategory(tabs[target].dataset.cat);
    });
    this.shadowRoot.getElementById("addCatBtn").addEventListener("click", () => this._addCategory());
    this.shadowRoot.getElementById("manageCategoriesBtn").addEventListener("click", () => this._manageCategories());
    this.shadowRoot.getElementById("foldCategoriesBtn").addEventListener("click", () => this._setPillsFolded(!this._pillsFolded()));
  }

  _onPrivateData() {
    if (this._initialized && !this._isDialogOpen) this._updateContent();
  }

  /** Remember which session works on which category, at most every two minutes. */
  _refreshSessionLinks() {
    const now = Date.now();
    if (this._sessionLinksBusy || now - (this._sessionLinksAt || 0) < 120000) return;
    this._sessionLinksBusy = true;
    this._sessionLinksAt = now;
    loadSessionLinks(this._hass)
      .then((links) => {
        this._sessionLinks = links;
      })
      .catch((err) => console.warn("[Brainstorm] Could not read the linked sessions:", err))
      .finally(() => {
        this._sessionLinksBusy = false;
      });
  }

  set hass(hass) {
    setLanguage(hass);
    this._hass = hass;
    this._refreshPrivateData();
    this._refreshSessionLinks();
    if (!this._rulesLoaded) {
      this._rulesLoaded = true;
      loadRules(hass).then((rules) => {
        this._rules = rules;
        if (!rules.length) return;
        this._lastUpdated = null;
        if (this._initialized && !this._isDialogOpen) this._updateContent();
      });
    }
    if (!this._initialized) {
      this._initDom();
    } else {
      if (!this._isDialogOpen) {
        this._updateContent();
      }
      const popupMindmap = this.shadowRoot.getElementById("popupMindmap");
      const mindmapModal = this.shadowRoot.getElementById("mindmapModal");
      if (popupMindmap && mindmapModal && mindmapModal.style.display === "flex") {
        popupMindmap.hass = hass;
      }
    }
  }

  _getSensorEntity() {
    const state = this._getRawSensorEntity();
    if (!state || !needsPersonalData(state.attributes)) return state;
    // With private ideas, the sensor holds no ideas and the user's own come separately
    return {
      ...state,
      last_updated: `${state.last_updated}_${this._privateVersion || 0}`,
      attributes: { ...state.attributes, ...(this._privateData || {}) },
    };
  }

  _refreshPrivateData() {
    const state = this._getRawSensorEntity();
    if (!state || !needsPersonalData(state.attributes)) return;
    if (this._privateFetchKey === state.last_updated) return;
    const key = state.last_updated;
    this._privateFetchKey = key;
    this._hass
      .callWS({ type: "brainstorm/ideas" })
      .then((data) => {
        if (this._privateFetchKey !== key) return;
        this._privateData = data;
        this._privateVersion = (this._privateVersion || 0) + 1;
        this._onPrivateData();
      })
      .catch((err) => console.error("[Brainstorm] Failed to load ideas:", err));
  }

  _getRawSensorEntity() {
    if (!this._hass) return null;
    const configured = (this._config && this._config.sensor) || "sensor.brainstorm_ideen_ubersicht";
    if (
      this._hass.states &&
      this._hass.states[configured] &&
      this._hass.states[configured].attributes &&
      Array.isArray(this._hass.states[configured].attributes.ideas)
    ) {
      return this._hass.states[configured];
    }
    if (this._hass.states && this._hass.states["sensor.brainstorm_hub_brainstorm_ideen_ubersicht"]) {
      return this._hass.states["sensor.brainstorm_hub_brainstorm_ideen_ubersicht"];
    }
    if (this._hass.states && this._hass.states["sensor.brainstorm_ideen_ubersicht"]) {
      return this._hass.states["sensor.brainstorm_ideen_ubersicht"];
    }
    return this._hass.states ? this._hass.states[configured] : null;
  }

  _getLastAlexaInfo() {
    if (!this._config || this._config.show_last_alexa !== true) return null;
    const entityId = (this._config && this._config.last_alexa_entity) || "sensor.last_alexa";
    if (!this._hass || !this._hass.states || !this._hass.states[entityId]) {
      return null;
    }
    const stateObj = this._hass.states[entityId];
    if (!stateObj || stateObj.state === "unavailable" || stateObj.state === "unknown" || !stateObj.state) {
      return null;
    }

    let targetEntityId = stateObj.state;
    let displayName = "";
    let mediaState = null;

    if (
      typeof targetEntityId === "string" &&
      (targetEntityId.startsWith("media_player.") || targetEntityId.startsWith("sensor."))
    ) {
      const targetObj = this._hass.states[targetEntityId];
      if (targetObj) {
        displayName = (targetObj.attributes && targetObj.attributes.friendly_name) || targetEntityId;
        mediaState = targetObj.state;
      } else {
        displayName = targetEntityId.replace(/^media_player\./, "").replace(/_/g, " ");
      }
    } else if (stateObj.entity_id.startsWith("media_player.")) {
      displayName = (stateObj.attributes && stateObj.attributes.friendly_name) || stateObj.entity_id;
      mediaState = stateObj.state;
      targetEntityId = stateObj.entity_id;
    } else {
      displayName = stateObj.state;
      targetEntityId = stateObj.entity_id;
    }

    return {
      entityId: targetEntityId,
      name: displayName,
      state: mediaState || stateObj.state,
    };
  }

  _openEntityMoreInfo(entityId) {
    if (!entityId) return;
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        detail: { entityId },
        bubbles: true,
        composed: true,
      })
    );
  }

  // Names the to-do list a category is kept in step with
  _renderLinkedListHint() {
    const hint = this.shadowRoot && this.shadowRoot.getElementById("linkedListHint");
    if (!hint) return;
    const sensor = this._getSensorEntity();
    const link = this._selectedCategory !== "all" ? linkedListOf(sensor, this._selectedCategory) : null;
    if (!link) {
      hint.style.display = "none";
      hint.textContent = "";
      return;
    }
    hint.textContent = linkedListText(link);
    hint.title = link.entity;
    hint.style.display = "block";
  }

  _escapeHtml(text) {
    if (text === null || text === undefined) return "";
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  _getCategoryColor(category) {
    if (this._colorMode === "theme") {
      return "var(--primary-color, #a855f7)";
    }
    if (!category) return "#2563eb";

    // 0. Check custom color from sensor attributes first
    const sensor = this._getSensorEntity();
    if (sensor && sensor.attributes && sensor.attributes.category_colors) {
      const customColor = sensor.attributes.category_colors[category];
      if (customColor && CSS.supports("color", customColor)) return customColor;
    }

    const catNorm = String(category).trim().toLowerCase();

    // 1. Curated, high-contrast, beautiful palette for all standard categories
    const categoryPalette = {
      "inbox": "#2563eb",         // Royal / Tech Blue 🔵
      "smarthome": "#06b6d4",     // Vivid Aqua / Cyan 🔷
      "haus & garten": "#10b981", // Fresh Emerald Green 🟢
      "haus": "#10b981",
      "garten": "#10b981",
      "projekte": "#6366f1",      // Vibrant Indigo 🟣
      "projekt": "#6366f1",
      "alltag": "#f59e0b",        // Warm Amber / Gold 🟡
      "brainstorm": "#a855f7",    // Electric Purple 🔮
      "ideen": "#ec4899",         // Vivid Pink / Rose 🌸
      "idee": "#ec4899",
      "einkauf": "#ea580c",       // Coral Orange 🍊
      "shopping": "#ea580c",
      "finanzen": "#14b8a6",      // Mint / Teal 🪙
      "finanz": "#14b8a6",
      "familie": "#f43f5e",       // Deep Rose ❤️
      "kinder": "#fb7185",
      "arbeit": "#0284c7",        // Sky Blue 💼
      "beruf": "#0284c7",
      "work": "#0284c7",
      "gesundheit": "#84cc16",    // Lime Green 🍏
      "sport": "#84cc16",
      "fitness": "#84cc16",
      "auto": "#e11d48",          // Crimson 🚗
      "urlaub": "#38bdf8",        // Ocean Cyan 🏖️
      "reise": "#38bdf8",
      "notizen": "#8b5cf6",
      "schlaue antworten": "#8b5cf6",
    };

    if (categoryPalette[catNorm]) {
      return categoryPalette[catNorm];
    }

    // 2. Deterministic hash palette for any custom/new user-defined category
    const fallbackPalette = [
      "#06b6d4", // Cyan
      "#10b981", // Emerald
      "#f59e0b", // Amber
      "#a855f7", // Purple
      "#ec4899", // Pink
      "#2563eb", // Blue
      "#ea580c", // Orange
      "#14b8a6", // Teal
      "#6366f1", // Indigo
      "#f43f5e", // Rose
      "#84cc16", // Lime
      "#0284c7", // Sky Blue
      "#d946ef", // Fuchsia
      "#eab308", // Yellow
    ];

    let hash = 0;
    for (let i = 0; i < catNorm.length; i++) {
      hash = (hash << 5) - hash + catNorm.charCodeAt(i);
      hash |= 0;
    }
    const idx = Math.abs(hash) % fallbackPalette.length;
    return fallbackPalette[idx];
  }

  _getCategoryIcon(category) {
    if (!category) return "mdi:bookmark-outline";
    if (category === "all") return "mdi:layers-outline";
    if (category === "__completed__") return "mdi:check-circle-outline";

    // 1. Check custom icon from sensor attributes first
    const sensor = this._getSensorEntity();
    if (sensor && sensor.attributes && sensor.attributes.category_icons) {
      const customIcon = sensor.attributes.category_icons[category];
      if (customIcon && /^[\w-]+:[\w-]+$/.test(customIcon)) return customIcon;
    }

    // 2. Curated default icons
    const catNorm = String(category).trim().toLowerCase();
    const defaultIcons = {
      "inbox": "mdi:inbox",
      "smarthome": "mdi:home-automation",
      "smart home": "mdi:home-automation",
      "haus & garten": "mdi:flower",
      "haus": "mdi:home-roof",
      "garten": "mdi:flower",
      "projekte": "mdi:clipboard-check-outline",
      "projekt": "mdi:clipboard-check-outline",
      "alltag": "mdi:calendar-check",
      "brainstorm": "mdi:brain",
      "ideen": "mdi:lightbulb-outline",
      "idee": "mdi:lightbulb-outline",
      "familie": "mdi:account-group",
      "kinder": "mdi:account-child",
      "einkauf": "mdi:cart",
      "shopping": "mdi:cart",
      "schlaue antworten": "mdi:comment-question-outline",
      "finanzen": "mdi:cash-multiple",
      "finanz": "mdi:cash-multiple",
      "arbeit": "mdi:briefcase",
      "beruf": "mdi:briefcase",
      "work": "mdi:briefcase",
      "gesundheit": "mdi:heart-pulse",
      "fitness": "mdi:dumbbell",
      "sport": "mdi:dumbbell",
      "auto": "mdi:car",
      "urlaub": "mdi:beach",
      "reise": "mdi:airplane",
      "notizen": "mdi:notebook-outline",
      "notiz": "mdi:notebook-outline",
    };
    return defaultIcons[catNorm] || "mdi:tag-outline";
  }

  _getSourceBadge(source, device) {
    const s = (source || "").toLowerCase();
    let icon = "📝";
    let name = t("Notiz");
    if (s.includes("alexa") || s === "voice") {
      icon = "🗣️";
      name = "Alexa";
    } else if (s.includes("siri")) {
      icon = '<ha-icon icon="mdi:apple" style="--mdc-icon-size: 14px; width: 14px; height: 14px;"></ha-icon>';
      name = "Siri";
    } else if (s.includes("assist")) {
      icon = "✨";
      name = "Assist";
    } else if (s.includes("companion_voice") || s.includes("mic") || s.includes("speech")) {
      icon = "🎙️";
      name = t("Sprache");
    } else if (s.includes("companion") || s.includes("mobile") || s.includes("handy")) {
      icon = "📱";
      name = t("Handy");
    } else if (s.includes("dashboard")) {
      icon = "💻";
      name = "Dashboard";
    } else if (s === "battery") {
      icon = "🔋";
      name = t("Batterie");
    } else if (s === "sensor") {
      icon = "📟";
      name = "Sensor";
    } else if (s === "waste") {
      icon = "🗑️";
      name = t("Abfallkalender");
    } else if (s === "mail") {
      icon = "📧";
      name = "Mail";
    } else if (s === "telegram") {
      // The original logo, like the one of WhatsApp
      icon = '<img class="source-logo" src="/api/brainstorm/brand/telegram_bot/on.png" alt="" width="14" height="14" style="vertical-align: -2px;">';
      name = "Telegram";
    } else if (s === "whatsapp") {
      // The original logo, served by Brainstorm without a login like in the settings
      icon = '<img class="source-logo" src="/api/brainstorm/brand/whatsapp/on.png" alt="" width="14" height="14" style="vertical-align: -2px;">';
      name = "WhatsApp";
    }

    if (device && String(device).trim()) {
      const cleanDev = String(device).trim();
      return `<span class="source-badge" title="${t("Quelle: {name} • Gerät: {device}", { name, device: this._escapeHtml(cleanDev) })}">${icon} ${this._escapeHtml(name)} <span class="source-device">(${this._escapeHtml(cleanDev)})</span></span>`;
    }
    return `<span class="source-badge" title="${t("Quelle: {name}", { name })}">${icon} ${this._escapeHtml(name)}</span>`;
  }

  _getSourceIcon(source) {
    return this._getSourceBadge(source);
  }

  _formatTime(isoString) {
    if (!isoString) return "";
    try {
      const date = new Date(isoString);
      const now = new Date();
      const diffSec = Math.floor((now - date) / 1000);
      if (diffSec < 60) return t("gerade eben");
      if (diffSec < 3600) return t("vor {count} Min.", { count: Math.floor(diffSec / 60) });
      if (diffSec < 86400) return t("vor {count} Std.", { count: Math.floor(diffSec / 3600) });
      return date.toLocaleDateString(dateLocale(), { day: "2-digit", month: "2-digit" });
    } catch {
      return "";
    }
  }

  _getPriorityBadge(priority, id = "") {
    const p = (priority || "medium").toLowerCase();
    const idAttr = id ? `data-id="${this._escapeHtml(id)}"` : "";
    if (p === "urgent") {
      return `<span class="prio-tag urgent" ${idAttr} data-prio="urgent" title="${t("Priorität: 🔥 Dringend (Klicken zum Umschalten)")}">${t("🔥 Dringend")}</span>`;
    }
    if (p === "high") {
      return `<span class="prio-tag high" ${idAttr} data-prio="high" title="${t("Priorität: 🔴 Hoch (Klicken zum Umschalten)")}">${t("🔴 Hoch")}</span>`;
    }
    if (p === "low") {
      return `<span class="prio-tag low" ${idAttr} data-prio="low" title="${t("Priorität: 🟢 Niedrig (Klicken zum Umschalten)")}">${t("🟢 Niedrig")}</span>`;
    }
    return `<span class="prio-tag medium" ${idAttr} data-prio="medium" title="${t("Priorität: 🟡 Mittel (Klicken zum Umschalten)")}">${t("🟡 Mittel")}</span>`;
  }

  _cyclePriority(currentPrio) {
    const cycle = {
      medium: "high",
      high: "urgent",
      urgent: "low",
      low: "medium",
    };
    return cycle[currentPrio] || "medium";
  }

  _dueDateForAction(action, due) {
    const now = new Date();
    const result = new Date(now);
    if (action === "due-evening") {
      result.setHours(19, 0, 0, 0);
      if (result <= now) result.setDate(result.getDate() + 1);
      return result;
    }
    if (action === "due-morning") {
      result.setDate(result.getDate() + 1);
      result.setHours(8, 0, 0, 0);
      return result;
    }
    if (action === "due-week") {
      result.setDate(result.getDate() + ((8 - result.getDay()) % 7 || 7));
      result.setHours(9, 0, 0, 0);
      return result;
    }
    const input = window.prompt(
      t("Wann soll Brainstorm erinnern? ({format})", { format: dueInputFormat() }),
      this._formatDueInput(due ? new Date(due) : this._dueDateForAction("due-morning"))
    );
    if (input === null) return undefined;
    const parsed = parseDueInput(input);
    if (!parsed) {
      window.alert(t("Bitte im Format {format} eingeben.", { format: dueInputFormat() }));
      return undefined;
    }
    return parsed;
  }

  _formatDueInput(date) {
    return formatDueInput(date);
  }

  _formatDueBadge(due) {
    const date = new Date(due);
    if (Number.isNaN(date.getTime())) return "";
    const now = new Date();
    const pad = (value) => String(value).padStart(2, "0");
    const clock = `${date.getHours()}:${pad(date.getMinutes())}`;
    const tomorrow = new Date(now);
    tomorrow.setDate(tomorrow.getDate() + 1);
    let label = `${shortDate(date)} ${clock}`;
    if (date.toDateString() === now.toDateString()) label = t("Heute {clock}", { clock });
    else if (date.toDateString() === tomorrow.toDateString()) label = t("Morgen {clock}", { clock });
    const overdue = date < now;
    return `<span class="due-badge ${overdue ? "overdue" : ""}" title="${overdue ? t("Überfällig") : t("Erinnerung")}">⏰ ${label}</span>`;
  }

  _searchActive() {
    return this._config.show_search !== false && Boolean((this._searchQuery || "").trim());
  }

  /**
   * Keep the ideas that fit the search, together with their parents and
   * children, so a found subtask still shows where it belongs.
   */
  _applySearch(ideas, myDay = false) {
    const filter = emptyFilter();
    filter.query = myDay ? "" : this._searchQuery || "";
    filter.myDay = myDay;
    const byId = new Map(ideas.map((idea) => [idea.id, idea]));
    const keep = new Set();
    ideas.forEach((idea) => {
      if (!ideaMatches(idea, filter)) return;
      keep.add(idea.id);
      let parent = idea.parent_id;
      while (parent && byId.has(parent) && !keep.has(parent)) {
        keep.add(parent);
        parent = byId.get(parent).parent_id;
      }
    });
    const hits = new Set(keep);
    ideas.forEach((idea) => {
      if (idea.parent_id && hits.has(idea.parent_id)) keep.add(idea.id);
    });
    this._searchHits = hits;
    return ideas.filter((idea) => keep.has(idea.id));
  }

  _setupSearch() {
    const search = this.shadowRoot.getElementById("listSearch");
    const input = this.shadowRoot.getElementById("listSearchInput");
    const clear = this.shadowRoot.getElementById("listSearchClear");
    const toggle = this.shadowRoot.getElementById("listSearchToggle");
    if (input._bound) return;
    input._bound = true;
    input.value = this._searchQuery || "";
    let timer = null;
    const setExpanded = (expanded) => {
      search.classList.toggle("expanded", expanded);
      toggle.setAttribute("aria-expanded", String(expanded));
      const label = expanded ? t("Suche schließen") : t("Notizen durchsuchen");
      toggle.setAttribute("aria-label", label);
      toggle.title = label;
      toggle.firstElementChild.setAttribute("icon", expanded ? "mdi:close" : "mdi:magnify");
    };
    const apply = () => {
      clearTimeout(timer);
      this._searchQuery = input.value;
      clear.style.display = input.value ? "" : "none";
      this._lastUpdated = null;
      this._updateContent();
    };
    const close = () => {
      setExpanded(false);
      input.value = "";
      apply();
      toggle.focus({ preventScroll: true });
    };
    setExpanded(Boolean(input.value));
    toggle.addEventListener("click", () => {
      if (search.classList.contains("expanded")) {
        close();
      } else {
        setExpanded(true);
        input.focus();
      }
    });
    input.addEventListener("focus", () => setExpanded(true));
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(apply, 150);
    });
    input.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      if (input.value) {
        event.stopPropagation();
        input.value = "";
        apply();
      } else if (toggle.getClientRects().length) {
        event.stopPropagation();
        close();
      }
    });
    clear.addEventListener("click", () => {
      input.value = "";
      apply();
      input.focus();
    });
  }

  _applyShareFilter(ideas) {
    if (!this._privacyAttributes) return ideas;
    const filter = this._shareFilter || "all";
    if (filter === "mine") return ideas.filter((i) => i.access === "owner");
    if (filter === "shared") return ideas.filter((i) => i.access !== "owner");
    return ideas;
  }

  _renderShareFilter(attributes, categoryLists, searching) {
    const bar = this.shadowRoot.getElementById("shareFilter");
    if (!bar) return;
    const selected = this._selectedCategory;
    const isCompletedView = selected === "__completed__";
    const canSelect = this._config.allow_edit === true && !isCompletedView;
    if (isCompletedView) this._selectionMode = false;
    if (!attributes.privacy && !canSelect && isCompletedView) {
      bar.style.display = "none";
      return;
    }
    const filter = this._shareFilter || "all";
    const canShareCategory =
      attributes.privacy && selected && selected !== "all" && !isCompletedView;
    const batteries = isCompletedView ? "" : batteriesNeeded(attributes.battery_notes, selected);
    const foldAll = categoryLists.some(({ folded }) => !folded);
    const foldAllLabel = foldAll ? t("Alle einklappen") : t("Alle ausklappen");
    const button = (value, label) =>
      `<button class="share-filter-btn ${filter === value ? "active" : ""}" data-filter="${value}" aria-pressed="${filter === value}">${label}</button>`;
    const focused = bar.contains(this.shadowRoot.activeElement) ? this.shadowRoot.activeElement : null;
    const scrollLeft = bar.scrollLeft;
    bar.style.display = "flex";
    bar.innerHTML = `
      ${attributes.privacy ? `${button("all", t("Alle"))}${button("mine", t("Meine"))}${button("shared", t("Mit mir geteilt"))}` : ""}
      ${batteries ? `<button class="share-filter-btn" id="batteriesBringBtn" title="${this._escapeHtml(t("Für die offenen Batterie-Aufgaben: {list}", { list: batteries }))}">${t("🛒 Batterien auf Bring!")}</button>` : ""}
      ${canShareCategory ? `<button class="share-filter-btn share-category-btn" id="shareCategoryBtn">${t("👥 {category} freigeben", { category: this._escapeHtml(selected) })}</button>` : ""}
      ${isCompletedView ? "" : `<button class="share-filter-btn ${this._myDayOnly ? "active" : ""}" id="myDayBtn" aria-pressed="${!!this._myDayOnly}" title="${t("Nur Notizen, die du dir für heute vorgenommen hast")}">${t("☀️ Mein Tag")}</button>`}
      ${canSelect ? `<button class="share-filter-btn compact-filter ${this._selectionMode ? "active" : ""}" id="selectionToggleBtn" data-lvl="normal" aria-pressed="${!!this._selectionMode}" aria-label="${t("☑️ Auswählen")}" title="${t("☑️ Auswählen")}"><ha-icon class="mobile-filter-icon" icon="mdi:checkbox-marked-outline" aria-hidden="true"></ha-icon><span class="filter-label">${t("☑️ Auswählen")}</span></button>` : ""}
      ${canSelect ? `<button class="share-filter-btn compact-filter" id="templatesBtn" data-lvl="normal" aria-label="${t("📋 Vorlagen")}" title="${t("Eigene Vorlagen: Notizen mit Unteraufgaben immer wieder anlegen")}"><ha-icon class="mobile-filter-icon" icon="mdi:clipboard-text-outline" aria-hidden="true"></ha-icon><span class="filter-label">${t("📋 Vorlagen")}</span></button>` : ""}
      ${canSelect ? `<button class="share-filter-btn compact-filter" id="trashBtn" data-lvl="normal" aria-label="${t("🗑️ Papierkorb")}" title="${t("Papierkorb: gelöschte Notizen zurückholen")}"><ha-icon class="mobile-filter-icon" icon="mdi:trash-can-outline" aria-hidden="true"></ha-icon><span class="filter-label">${t("🗑️ Papierkorb")}</span></button>` : ""}
      ${categoryLists.length ? `
        <button type="button" class="share-filter-btn compact-filter" id="foldCategoryListsBtn" aria-controls="categoryGrid"
          aria-label="${foldAllLabel}" title="${foldAllLabel}">
          <ha-icon class="mobile-filter-icon" icon="${foldAll ? "mdi:unfold-less-horizontal" : "mdi:unfold-more-horizontal"}" aria-hidden="true"></ha-icon>
          <span class="filter-label">${foldAllLabel}</span>
        </button>` : ""}
    `;
    bar.querySelector("#foldCategoryListsBtn")?.addEventListener("click", () => {
      const categories = categoryLists.filter(({ folded }) => folded !== foldAll).map(({ category }) => category);
      this._setCategoryListsFolded(categories, foldAll, searching);
    });
    if (focused) {
      const replacement = [...bar.children].find((button) => focused.id
        ? button.id === focused.id : button.dataset.filter === focused.dataset.filter);
      replacement?.focus({ preventScroll: true });
    }
    bar.scrollLeft = scrollLeft;
    const batteriesBtn = bar.querySelector("#batteriesBringBtn");
    if (batteriesBtn) {
      batteriesBtn.addEventListener("click", async () => {
        batteriesBtn.disabled = true;
        try {
          const result = await this._hass.callWS({
            type: "call_service",
            domain: "brainstorm",
            service: "batteries_to_bring",
            service_data: {},
            return_response: true,
          });
          this._notify(batteriesBringText((result && result.response) || {}, attributes.bring));
        } catch (err) {
          this._notify((err && err.message) || t("Das hat nicht geklappt."));
        } finally {
          batteriesBtn.disabled = false;
        }
      });
    }
    const myDayBtn = bar.querySelector("#myDayBtn");
    if (myDayBtn) {
      myDayBtn.addEventListener("click", () => {
        this._myDayOnly = !this._myDayOnly;
        this._lastUpdated = null;
        this._updateContent();
      });
    }
    const templatesBtn = bar.querySelector("#templatesBtn");
    if (templatesBtn) {
      templatesBtn.addEventListener("click", () => {
        const current = this._selectedCategory;
        const category = current && current !== "all" && current !== "__completed__" ? current : null;
        this._openDialog(t("📋 Vorlagen"), (body) => renderTemplates(body, { hass: this._hass, category, close: () => this._closeDialog(), prefix: "action-dialog" }));
      });
    }
    const trashBtn = bar.querySelector("#trashBtn");
    if (trashBtn) {
      trashBtn.addEventListener("click", () =>
        this._openDialog(t("🗑️ Papierkorb"), (body) => renderTrash(body, { hass: this._hass, close: () => this._closeDialog(), prefix: "action-dialog" }))
      );
    }
    const selectionToggle = bar.querySelector("#selectionToggleBtn");
    if (selectionToggle) {
      selectionToggle.addEventListener("click", () => {
        this._selectionMode = !this._selectionMode;
        this._selectedIds = new Set();
        this._lastUpdated = null;
        this._updateContent();
      });
    }
    bar.querySelectorAll("[data-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._shareFilter = btn.getAttribute("data-filter");
        this._lastUpdated = null;
        this._updateContent();
      });
    });
    const shareCategory = bar.querySelector("#shareCategoryBtn");
    if (shareCategory) {
      shareCategory.addEventListener("click", () => {
        const shares = (attributes.category_shares || {})[selected] || {};
        this._showShareDialog(null, selected, shares);
      });
    }
  }

  _setupMicButton() {
    const button = this.shadowRoot.getElementById("micBtn");
    if (!button) return;
    // Browsers only allow the microphone over HTTPS
    const available = this._config.show_mic !== false && micAvailable();
    button.style.display = available ? "" : "none";
    if (!button.dataset.bound) {
      button.dataset.bound = "true";
      button.addEventListener("click", () => this._toggleMic());
    }
  }

  _showMicStatus(text, keep = false) {
    const status = this.shadowRoot.getElementById("micStatus");
    if (!status) return;
    clearTimeout(this._micStatusTimer);
    status.textContent = text || "";
    status.style.display = text ? "block" : "none";
    if (text && !keep) {
      this._micStatusTimer = setTimeout(() => this._showMicStatus(""), 5000);
    }
  }

  _setMicState(state) {
    const button = this.shadowRoot.getElementById("micBtn");
    if (state === "idle") this._micSession = null;
    if (!button) return;
    button.classList.toggle("recording", state === "recording");
    button.classList.toggle("busy", state === "busy");
    const label = state === "recording" ? t("Aufnahme beenden") : t("Idee sprechen");
    button.title = label;
    button.setAttribute("aria-label", label);
    button.querySelector(".mic-label").textContent = state === "recording" ? t("Aufnahme beenden")
      : state === "busy" ? t("Wird erkannt …") : t("Sprechen");
  }

  async _toggleMic() {
    if (this._micSession) {
      if (this._micSession !== "starting") this._micSession.stop();
      return;
    }
    this._micSession = "starting";
    const session = await startDictation(this._hass, {
      onState: (state) => this._setMicState(state),
      onStatus: (text, keep) => this._showMicStatus(text, keep),
      onText: (text) => {
        const input = this.shadowRoot.getElementById("ideaInput");
        if (!input) return;
        input.value = input.value.trim() ? `${input.value.trim()} ${text}` : text;
        input.focus();
      },
    });
    if (this._micSession !== "starting") {
      // The card was taken off the page while the microphone started
      if (session) session.cancel();
      return;
    }
    this._micSession = session && session.active ? session : null;
  }

  connectedCallback() {
    window.addEventListener("keydown", this._onKeyDown);
    window.addEventListener("brainstorm-rules-changed", this._onRulesChanged);
  }

  disconnectedCallback() {
    window.removeEventListener("keydown", this._onKeyDown);
    this._endDialogMics();
    window.removeEventListener("brainstorm-rules-changed", this._onRulesChanged);
    if (this._micSession && this._micSession !== "starting") this._micSession.cancel();
    this._micSession = null;
  }

  _selectedIdeas() {
    const byId = this._ideasById || {};
    return [...(this._selectedIds || [])].map((id) => byId[id]).filter(Boolean);
  }

  _applySelectionMode() {
    const list = this.shadowRoot.getElementById("ideasList");
    if (!list) return;
    list.classList.toggle("selection-mode", !!this._selectionMode);
    if (this._selectionMode) {
      this._selectedIds = this._selectedIds || new Set();
      list.querySelectorAll(".idea-item").forEach((row) => {
        const id = row.getAttribute("data-id");
        const item = (this._ideasById || {})[id];
        if (!item || item.access === "view") {
          row.classList.add("not-selectable");
          return;
        }
        const check = row.querySelector(".check-btn");
        const paint = () => {
          const isSelected = this._selectedIds.has(id);
          row.classList.toggle("selected", isSelected);
          if (check) {
            check.classList.toggle("checked", isSelected);
            check.textContent = isSelected ? "✓" : "";
          }
        };
        paint();
        row.addEventListener(
          "click",
          (e) => {
            e.preventDefault();
            e.stopPropagation();
            if (this._selectedIds.has(id)) this._selectedIds.delete(id);
            else this._selectedIds.add(id);
            paint();
            this._renderSelectionBar();
          },
          true
        );
      });
    }
    this._renderSelectionBar();
  }

  _renderSelectionBar() {
    const bar = this.shadowRoot.getElementById("selectionBar");
    if (!bar) return;
    if (!this._selectionMode) {
      bar.style.display = "none";
      return;
    }
    const items = this._selectedIdeas();
    const count = items.length;
    const owned = items.filter((i) => !i.access || i.access === "owner");
    const canShare = !!this._privacyAttributes && owned.length > 0;
    bar.style.display = "flex";
    bar.innerHTML = `
      <span class="selection-count">${t("{count} ausgewählt", { count })}</span>
      <button class="share-filter-btn" data-bulk="all">${t("Alle")}</button>
      <button class="share-filter-btn" data-bulk="done" ${count ? "" : "disabled"}>${t("✓ Erledigen")}</button>
      <button class="share-filter-btn" data-bulk="move" ${count ? "" : "disabled"}>${t("🏷️ Verschieben")}</button>
      ${this._privacyAttributes ? `<button class="share-filter-btn" data-bulk="share" ${canShare ? "" : "disabled"}>${t("👥 Freigeben")}</button>` : ""}
      ${this._config.allow_delete === true ? `<button class="share-filter-btn" data-bulk="delete" ${owned.length ? "" : "disabled"}>${t("🗑️ Löschen")}</button>` : ""}
    `;
    bar.querySelectorAll("[data-bulk]").forEach((btn) => {
      btn.addEventListener("click", () => this._runBulkAction(btn.getAttribute("data-bulk")));
    });
  }

  async _runBulkAction(action) {
    if (action === "all") {
      Object.values(this._ideasById || {})
        .filter((item) => item.access !== "view")
        .forEach((item) => this._selectedIds.add(item.id));
      this._renderSelectionBar();
      this.shadowRoot
        .getElementById("ideasList")
        .querySelectorAll(".idea-item:not(.not-selectable)")
        .forEach((row) => {
          row.classList.add("selected");
          const check = row.querySelector(".check-btn");
          if (check) {
            check.classList.add("checked");
            check.textContent = "✓";
          }
        });
      return;
    }
    const items = this._selectedIdeas();
    const owned = items.filter((i) => !i.access || i.access === "owner");
    if (action === "done") {
      await this._applyToIdeas(items, { status: "completed" });
    } else if (action === "move") {
      this._showBulkMoveDialog(items);
    } else if (action === "share") {
      const skipped = items.length - owned.length;
      this._showShareDialog(owned.map((i) => i.id), null, {}, skipped);
    } else if (action === "delete") {
      this._showBulkDeleteDialog(owned, items.length - owned.length);
    }
  }

  async _applyToIdeas(items, fields) {
    const failed = [];
    for (const item of items) {
      try {
        await this._hass.callService("brainstorm", "update_idea", { id: item.id, ...fields });
      } catch (err) {
        failed.push(item.text);
      }
    }
    this._finishSelection(failed);
  }

  _finishSelection(failed) {
    if (failed.length) {
      window.alert(t("Nicht geändert: {items}", { items: failed.join(", ") }));
    }
    this._selectionMode = false;
    this._selectedIds = new Set();
    this._lastUpdated = null;
    this._updateContent();
  }

  _showBulkMoveDialog(items) {
    const sensor = this._getSensorEntity();
    const categories = (sensor && sensor.attributes.categories) || [];
    this._openDialog(t("🏷️ {count} Einträge verschieben", { count: items.length }), (body) => {
      body.innerHTML = `
        <select class="action-dialog-input" id="bulkMoveSelect" style="cursor: pointer; width: 100%;">
          ${categories.map((cat) => `<option value="${this._escapeHtml(cat)}">${this._escapeHtml(cat)}${linkedListSign(sensor, cat)}</option>`).join("")}
        </select>
        <div style="display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px;">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelBulkMove">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveBulkMove">${t("Verschieben")}</button>
        </div>
      `;
      body.querySelector("#cancelBulkMove").addEventListener("click", () => this._closeDialog());
      body.querySelector("#saveBulkMove").addEventListener("click", async () => {
        const category = body.querySelector("#bulkMoveSelect").value;
        this._closeDialog();
        await this._applyToIdeas(items, { category });
      });
    });
  }

  _showBulkDeleteDialog(items, skipped) {
    this._openDialog(t("🗑️ {count} Einträge löschen?", { count: items.length }), (body) => {
      body.innerHTML = `
        ${skipped ? `<div class="action-dialog-label">${t("{count} fremde Einträge bleiben erhalten.", { count: skipped })}</div>` : ""}
        <div style="display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px;">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelBulkDelete">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveBulkDelete">${t("Löschen")}</button>
        </div>
      `;
      body.querySelector("#cancelBulkDelete").addEventListener("click", () => this._closeDialog());
      body.querySelector("#saveBulkDelete").addEventListener("click", async () => {
        this._closeDialog();
        const failed = [];
        for (const item of items) {
          try {
            await this._hass.callService("brainstorm", "delete_idea", { id: item.id });
          } catch (err) {
            failed.push(item.text);
          }
        }
        this._finishSelection(failed);
      });
    });
  }

  _formatAuthorBadge(item) {
    if (!item.created_by || !item.author_name) return "";
    const name = this._escapeHtml(item.author_name);
    const picture = item.author_picture
      ? `<img class="author-picture" src="${this._escapeHtml(item.author_picture)}" alt="">`
      : "✍️";
    return `<span class="due-badge author-badge" title="${t("Eingetragen von {name}", { name })}">${picture} ${name}</span>`;
  }

  _formatShareBadge(item) {
    if (!item.access) return "";
    if (item.access !== "owner") {
            return `<span class="due-badge" title="${t(item.access === "view" ? "Geteilt von {name}, du darfst ansehen" : "Geteilt von {name}, du darfst bearbeiten", { name: this._escapeHtml(item.owner_name || "") })}">👥 ${this._escapeHtml(item.owner_name || t("Geteilt"))}${item.access === "view" ? " 👁️" : ""}</span>`;
    }
    const count = Object.keys(item.shares || {}).length;
    return count ? `<span class="due-badge" title="${t("Für andere freigegeben")}">👥 ${count}</span>` : "";
  }

  _showShareDialog(ids, category, current, skipped = 0) {
    const attributes = this._privacyAttributes || {};
    const users = [{ id: "all", name: t("Alle Benutzer") }, ...(attributes.share_users || [])];
    // Several ideas can differ, so nothing changes unless a level is chosen
    const isBulk = !category && ids.length > 1;
    const title = category
      ? `👥 ${this._escapeHtml(category)} freigeben`
      : isBulk
      ? t("👥 {count} Einträge freigeben", { count: ids.length })
      : t("👥 Freigeben");
    this._openDialog(title, (body) => {
      body.innerHTML = `
        ${skipped ? `<div class="action-dialog-label">${t("{count} fremde Einträge werden ausgelassen.", { count: skipped })}</div>` : ""}
        ${users
          .map(
            (user) => `
          <div class="action-dialog-label">${this._escapeHtml(user.name)}:</div>
          <select class="action-dialog-input share-level" data-user="${this._escapeHtml(user.id)}" style="cursor: pointer; width: 100%;">
            ${isBulk ? `<option value="__keep__" selected>${t("Nicht ändern")}</option>` : ""}
            <option value="" ${!isBulk && !current[user.id] ? "selected" : ""}>${t("Keine Freigabe")}</option>
            <option value="view" ${current[user.id] === "view" ? "selected" : ""}>${t("Ansehen")}</option>
            <option value="edit" ${current[user.id] === "edit" ? "selected" : ""}>${t("Bearbeiten")}</option>
          </select>`
          )
          .join("")}
        <div class="action-dialog-error" id="shareError" style="display: none;"></div>
        <div class="action-dialog-actions" style="display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px;">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelShareBtn">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveShareBtn">${t("Speichern")}</button>
        </div>
      `;
      body.querySelector("#cancelShareBtn").addEventListener("click", () => this._closeDialog());
      body.querySelector("#saveShareBtn").addEventListener("click", async () => {
        const shares = {};
        body.querySelectorAll(".share-level").forEach((select) => {
          if (select.value === "__keep__") return;
          shares[select.getAttribute("data-user")] = select.value || null;
        });
        const payload = category ? { category, shares } : { ids, shares };
        try {
          await this._hass.callService("brainstorm", "share", payload);
          this._closeDialog();
          if (isBulk) this._finishSelection([]);
        } catch (err) {
          const error = body.querySelector("#shareError");
          error.textContent = err.message || "Freigabe fehlgeschlagen.";
          error.style.display = "block";
        }
      });
    });
  }

  _renderSnoozedToggle(list, count, searching) {
    if (!count || searching || this._myDayOnly) return;
    const button = document.createElement("button");
    button.className = "snoozed-toggle";
    button.setAttribute("aria-expanded", String(!!this._showSnoozed));
    button.textContent = this._showSnoozed
      ? t("💤 Zurückgestellte ausblenden")
      : t("💤 {count} zurückgestellt", { count });
    button.title = t("Notizen, die erst später dran sind. Sie zählen nicht und kommen an ihrem Tag wieder nach oben.");
    button.addEventListener("click", () => {
      this._showSnoozed = !this._showSnoozed;
      // Same sensor state as before: without this the list would not redraw
      this._lastUpdated = null;
      this._updateContent();
    });
    list.appendChild(button);
  }

  _placeField(current) {
    const states = this._hass.states || {};
    const zones = Object.keys(states).filter((id) => id.startsWith("zone."));
    // Keep a temporarily missing zone selected when editing other fields.
    if (current && !zones.includes(current)) zones.push(current);
    if (!zones.length) return "";
    const name = (id) => states[id]?.attributes.friendly_name || id;
    zones.sort((a, b) => name(a).localeCompare(name(b)));
    return `<label class="action-dialog-label" for="editPlace">${t("Bei Ankunft erinnern")}</label>
      <select class="action-dialog-input" id="editPlace">
        <option value="">${t("Ohne Ort")}</option>
        ${zones.map((id) => `<option value="${this._escapeHtml(id)}"${id === current ? " selected" : ""}>${this._escapeHtml(name(id))}</option>`).join("")}
      </select>`;
  }

  _formatTargetBadges(item) {
    const name = (entityId) => {
      const state = entityId && this._hass && this._hass.states[entityId];
      return state ? state.attributes.friendly_name || entityId : entityId;
    };
    let badges = "";
    for (const zone of new Set([item.place, item.trigger?.zone].filter(Boolean))) {
      const place = zone === "zone.home" ? t("Zuhause") : name(zone);
      badges += `<span class="due-badge" title="${t("Erinnert an diesem Ort")}">📍 ${this._escapeHtml(place)}</span>`;
    }
    if (item.assignee) {
      badges += `<span class="due-badge" title="${t("Für diese Person")}">👤 ${this._escapeHtml(name(item.assignee))}</span>`;
    }
    return badges;
  }

  async _setItemDue(id, action) {
    const idea = (this._ideasById && this._ideasById[id]) || null;
    let due = null;
    if (action !== "due-clear") {
      const date = this._dueDateForAction(action, idea && idea.due);
      if (!date) return;
      due = date.toISOString();
    }
    try {
      await this._hass.callService("brainstorm", "update_idea", { id, due });
    } catch (err) {
      console.error("Failed to set reminder", err);
    }
  }

  async _setItemSnooze(item, choice) {
    let day = null;
    if (choice === "custom") {
      const input = window.prompt(t("Bis wann zurückstellen? ({format})", { format: t("TT.MM.JJJJ") }), "");
      if (input === null) return;
      day = parseSnoozeInput(input);
      if (!day) {
        window.alert(t("Bitte einen Tag in der Zukunft eingeben, z. B. {example}.", { example: t("1.3.") }));
        return;
      }
    } else if (choice !== "clear") {
      day = snoozeDay(choice);
    }
    try {
      await this._hass.callService("brainstorm", "update_idea", { id: item.id, snoozed_until: day });
    } catch (err) {
      console.error("Failed to put the note off", err);
      this._notify((err && err.message) || t("Das hat nicht geklappt."));
    }
  }

  async _toggleItemPriority(id, currentPrio) {
    const nextPrio = this._cyclePriority(currentPrio);
    try {
      await this._hass.callService("brainstorm", "update_idea", {
        id: id,
        priority: nextPrio,
      });
    } catch (err) {
      console.error("Failed to toggle priority", err);
    }
  }

  // Free speech: the AI splits several tasks with date and person into notes
  _openSpeech() {
    if (!this._hass) return;
    const inputEl = this.shadowRoot.getElementById("ideaInput");
    const catSelectEl = this.shadowRoot.getElementById("catSelect");
    const selectedCat = catSelectEl ? catSelectEl.value : "";
    let category = selectedCat && selectedCat !== "auto" ? selectedCat : null;
    if (!category && this._selectedCategory && this._selectedCategory !== "all" && this._selectedCategory !== "__completed__") {
      category = this._selectedCategory;
    }
    this._openDialog(t("🗣️ Frei reden"), (body) =>
      renderSpeech(body, {
        hass: this._hass,
        category,
        text: inputEl ? inputEl.value.trim() : "",
        close: () => this._closeDialog(),
        created: () => { if (inputEl) inputEl.value = ""; },
        prefix: "action-dialog",
      })
    );
  }

  async _submitIdea() {
    const inputEl = this.shadowRoot.getElementById("ideaInput");
    const catSelectEl = this.shadowRoot.getElementById("catSelect");
    const prioSelectEl = this.shadowRoot.getElementById("prioSelect");
    if (!inputEl) return;

    const text = inputEl.value.trim();
    if (!text) return;

    const selectedCat = catSelectEl ? catSelectEl.value : "";
    let category = selectedCat && selectedCat !== "auto" ? selectedCat : null;
    if (!category && this._selectedCategory && this._selectedCategory !== "all" && this._selectedCategory !== "__completed__") {
      category = this._selectedCategory;
    }
    const priority = prioSelectEl ? prioSelectEl.value : "medium";

    inputEl.value = "";
    inputEl.disabled = true;

    try {
      // A recipe link becomes the recipe with its ingredients, any other link a note
      if (/^https?:\/\/\S+$/i.test(text) && (await this._importRecipe(text, category))) return;
      const payload = {
        text: text,
        source: "dashboard",
        priority: priority,
      };
      if (category) {
        payload.category = category;
      }
      const result = await this._hass.callWS({
        type: "call_service",
        domain: "brainstorm",
        service: "add_idea",
        service_data: payload,
        return_response: true,
      });
      const idea = result && result.response && result.response.idea;
      if (idea && idea.duplicate) {
        this._notify(t("„{text}“ steht schon in {category} und wurde nach oben geholt.", { text: idea.text, category: idea.category }));
      }
    } catch (e) {
      console.error("Failed to add brainstorm idea", e);
    } finally {
      inputEl.disabled = false;
      inputEl.focus();
    }
  }

  async _importRecipe(url, category) {
    try {
      const result = await this._hass.callWS({
        type: "call_service",
        domain: "brainstorm",
        service: "import_recipe",
        service_data: category ? { url, category } : { url },
        return_response: true,
      });
      const recipe = (result && result.response) || {};
      if (!recipe.id) return false;
      this._notify(t("🍳 Rezept „{title}“ mit {count} Zutaten angelegt.", { title: recipe.title, count: recipe.ingredients }));
      return true;
    } catch (err) {
      // No recipe data or the page did not load: the link is kept as a note
      console.info("Brainstorm: link is not a recipe, kept as a note", err && err.message);
      return false;
    }
  }

  async _completeIdea(id) {
    const sensor = this._getSensorEntity();
    const before = ((sensor && sensor.attributes && sensor.attributes.ideas) || []).map((i) => ({ ...i }));
    try {
      await this._hass.callService("brainstorm", "update_idea", {
        id: id,
        status: "completed",
      });
      const hint = unblockedText(before, [id]);
      if (hint) {
        this.dispatchEvent(
          new CustomEvent("hass-notification", { detail: { message: hint }, bubbles: true, composed: true })
        );
      }
    } catch (e) {
      console.error("Failed to complete idea", e);
    }
  }

  async _uncompleteIdea(id) {
    try {
      await this._hass.callService("brainstorm", "update_idea", {
        id: id,
        status: "active",
      });
    } catch (e) {
      console.error("Failed to uncomplete idea", e);
    }
  }

  async _deleteIdea(id) {
    // A double tap reaches this twice before the row disappears
    this._deletingIds = this._deletingIds || new Set();
    if (this._deletingIds.has(id)) return;
    this._deletingIds.add(id);
    try {
      await this._hass.callService("brainstorm", "delete_idea", {
        id: id,
      });
    } catch (e) {
      this._deletingIds.delete(id);
      console.error("Failed to delete idea", e);
    }
  }

  // A new subtask under a main task, in the category of the main task
  _showAddSubtaskDialog(parent) {
    if (!this._hass) return;
    this._openDialog(t("🌿 Neue Unteridee"), (body) => {
      body.innerHTML = `
        <div class="action-dialog-label">${t("Unter: {text}", { text: this._escapeHtml(parent.text) })}</div>
        <div class="action-dialog-label">${t("Idee / Gedanke:")}</div>
        ${micTextarea(`<textarea class="action-dialog-textarea" id="addSubtaskText" placeholder="${t("Was möchtest du festhalten?...")}" rows="3"></textarea>`, "addSubtaskText")}
        <div class="action-dialog-footer">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelSubtaskBtn">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveSubtaskBtn" disabled>${t("Hinzufügen")}</button>
        </div>
      `;
      const textarea = body.querySelector("#addSubtaskText");
      const saveBtn = body.querySelector("#saveSubtaskBtn");
      const save = async () => {
        const text = textarea.value.trim();
        if (!text) return;
        saveBtn.disabled = true;
        try {
          await this._hass.callService("brainstorm", "add_idea", {
            text,
            category: parent.category,
            parent_id: parent.id,
            source: "dashboard",
          });
          this._closeDialog();
        } catch (err) {
          console.error("Failed to add subtask", err);
          saveBtn.disabled = false;
        }
      };
      textarea.addEventListener("input", () => {
        saveBtn.disabled = !textarea.value.trim();
      });
      textarea.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
          e.preventDefault();
          save();
        }
      });
      body.querySelector("#cancelSubtaskBtn").addEventListener("click", () => this._closeDialog());
      saveBtn.addEventListener("click", save);
      if (this._config.show_mic !== false) this._dialogMics = wireMics(body, () => this._hass);
      setTimeout(() => textarea.focus(), 50);
    });
  }

  // The AI suggests subtasks; nothing is stored until the person picks and saves
  _showSubtaskSuggestions(item, plan = false) {
    if (!this._hass) return;
    const title = plan ? t("📅 Plan erstellen") : t("✨ Unteraufgaben vorschlagen");
    this._openDialog(title, (body) => {
      const emptyMessage = plan ? t("Die KI hat keinen verwendbaren Plan geliefert.") : t("Die KI hat keine Unteraufgaben geliefert.");
      let start;
      let loading;
      const render = (state, suggestions = []) => {
        if (!this._isDialogOpen || (loading && !body.contains(loading))) return;
        const preview = `<div class="action-dialog-note-preview">${formatText(item.text)}</div>`;
        if (state === "loading") {
          body.innerHTML = `${preview}<div class="action-dialog-label suggest-status">${t("Die KI denkt nach …")}</div>`;
          loading = body.querySelector(".suggest-status");
          return;
        }
        loading = null;
        if (state === "error") {
          body.innerHTML = `
            ${preview}
            <div class="action-dialog-error" style="display: block;">${suggestions}</div>
            <div class="action-dialog-footer">
              <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelSuggestBtn">${t("Abbrechen")}</button>
              <button class="action-dialog-btn action-dialog-btn-primary" id="retrySuggestBtn">${t("Nochmal versuchen")}</button>
            </div>
          `;
          body.querySelector("#cancelSuggestBtn").addEventListener("click", () => this._closeDialog());
          body.querySelector("#retrySuggestBtn").addEventListener("click", load);
          return;
        }
        body.innerHTML = `
          ${preview}
          <div class="action-dialog-label">${plan ? t("Wähle die Schritte aus und passe Texte und Fälligkeitstage an. Die Uhrzeit ist 9 Uhr.") : t("Haken weg bei allem, was du nicht willst. Du kannst die Texte noch ändern.")}</div>
          <div class="suggest-list">
            ${suggestions
              .map(
                (step, index) => `
              <label class="suggest-row">
                <input type="checkbox" class="suggest-check" data-index="${index}" checked />
                <input type="text" class="action-dialog-input suggest-text" data-index="${index}" maxlength="200" value="${this._escapeHtml(plan ? step.text : step)}" />
              </label>
              ${plan ? `<input type="date" class="action-dialog-input suggest-due" data-index="${index}" aria-label="${t("Fälligkeit")}" required min="${this._escapeHtml(start)}" value="${this._escapeHtml(step.due)}" />` : ""}`
              )
              .join("")}
          </div>
          <div class="action-dialog-footer">
            <button class="action-dialog-btn action-dialog-btn-cancel" id="retrySuggestBtn">${t("Neue Vorschläge")}</button>
            <button class="action-dialog-btn action-dialog-btn-primary" id="saveSuggestBtn"></button>
          </div>
        `;
        const saveBtn = body.querySelector("#saveSuggestBtn");
        const picked = () =>
          [...body.querySelectorAll(".suggest-check")]
            .filter((box) => box.checked)
            .map((box) => {
              const selector = `[data-index="${box.dataset.index}"]`;
              const text = body.querySelector(".suggest-text" + selector).value.trim();
              if (!plan) return { text };
              const date = body.querySelector(".suggest-due" + selector).value;
              const due = date >= start && dueFromInputValues(date, "");
              return { text, due, verbatim: true };
            })
            .filter((step) => step.text);
        const canSave = (steps) => steps.length > 0 && (!plan ||
          steps.every(({ due }) => due && Date.parse(due) > Date.now()));
        const updateSave = () => {
          const steps = picked();
          const count = steps.length;
          saveBtn.textContent = t("{count} übernehmen", { count });
          saveBtn.disabled = !canSave(steps);
        };
        body.querySelectorAll(".suggest-check, .suggest-text, .suggest-due").forEach((el) => el.addEventListener("input", updateSave));
        updateSave();
        body.querySelector("#retrySuggestBtn").addEventListener("click", load);
        saveBtn.addEventListener("click", async () => {
          const steps = picked();
          if (!canSave(steps)) return;
          this._closeDialog();
          for (const step of steps) {
            try {
              await this._hass.callService("brainstorm", "add_idea", {
                ...step,
                category: item.category,
                parent_id: item.id,
                source: "dashboard",
              });
            } catch (err) {
              console.error("Failed to add subtask", err);
              if (plan) this._notify(t("Die Idee konnte nicht gespeichert werden."));
            }
          }
        });
      };
      const load = async () => {
        render("loading");
        try {
          const data = { idea_id: item.id };
          if (this._hass.language) data.language = this._hass.language;
          const result = plan
            ? (await this._hass.callWS({
                type: "call_service",
                domain: "brainstorm",
                service: "make_plan",
                service_data: data,
                return_response: true,
              })).response
            : await this._hass.callWS({ type: "brainstorm/suggest_subtasks", ...data });
          start = result?.start;
          const suggestions = (result && result.suggestions) || [];
          if (!suggestions.length) render("error", emptyMessage);
          else render("list", suggestions);
        } catch (err) {
          const code = err?.translation_key || err?.code;
          render(
            "error",
            code === "ai_not_configured"
              ? t("Wähle zuerst eine KI-Aufgaben-Entität unter Brainstorm Hub ➔ Konfigurieren ➔ KI.")
              : code === "ai_unavailable"
                ? t("Die KI ist gerade nicht erreichbar. Versuch es gleich nochmal.")
                : code === "unauthorized" || code === "no_access_idea"
                ? t("Du darfst diese Notiz nicht ändern.")
                : emptyMessage
          );
        }
      };
      load();
    });
  }

  _openDialog(title, renderFn) {
    const dialog = this.shadowRoot.getElementById("cardDialog");
    const titleEl = this.shadowRoot.getElementById("cardDialogTitle");
    const bodyEl = this.shadowRoot.getElementById("cardDialogBody");
    if (!dialog || !titleEl || !bodyEl) return;

    this._endDialogMics();
    this._isDialogOpen = true;
    titleEl.innerHTML = title;
    if (bodyEl._bsAttachments) bodyEl._bsAttachments.abort();
    bodyEl._bsAttachments = null;
    bodyEl.innerHTML = "";
    renderFn(bodyEl);
    dialog.style.display = "flex";
  }

  _showAttachments(id) {
    const item = (this._ideasById && this._ideasById[id]) || null;
    if (!item) return;
    const canEdit = this._config.allow_edit === true && item.access !== "view";
    this._openDialog(t("📎 Anhänge: {title}", { title: this._escapeHtml(item.text || "") }), (body) => {
      body.innerHTML = `
        <div id="attachmentsView"></div>
        <div style="display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px;">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="closeAttachmentsBtn">${t("Schließen")}</button>
        </div>
      `;
      renderAttachments(body.querySelector("#attachmentsView"), {
        hass: this._hass,
        idea: item,
        canEdit,
        dropTarget: body,
      });
      body.querySelector("#closeAttachmentsBtn").addEventListener("click", () => this._closeDialog());
    });
  }

  // Statistics of the open category, or of all of them
  _openStatistics() {
    const selected = this._selectedCategory;
    const category = selected && selected !== "all" && selected !== "__completed__" ? selected : null;
    this._openDialog(t("📊 Statistik"), (body) => renderStatistics(body, { hass: this._hass, close: () => this._closeDialog(), category, prefix: "action-dialog" }));
  }

  // Ends a recording that a dialog started, so the microphone is free again
  _endDialogMics() {
    if (!this._dialogMics) return;
    const end = this._dialogMics;
    this._dialogMics = null;
    end();
  }

  _closeDialog() {
    this._endDialogMics();
    const dialog = this.shadowRoot.getElementById("cardDialog");
    if (dialog) dialog.style.display = "none";
    this._isDialogOpen = false;
  }

  _editIdea(id, currentText, currentCategory, currentPriority = "medium", parentHint = null) {
    const sensor = this._getSensorEntity();
    const categories = sensor ? (sensor.attributes.categories || ["Inbox"]) : ["Inbox"];
    const activeIdeas = sensor ? (sensor.attributes.ideas || []) : [];
    let selectedCat = currentCategory || "Inbox";
    let selectedPrio = (currentPriority || "medium").toLowerCase();
    const idea = activeIdeas.find((i) => i.id === id) || {};
    const currentParentId = idea.parent_id || parentHint || null;
    const currentShape = NODE_SHAPES.includes(idea.shape) ? idea.shape : "";
    let selectedShape = currentShape;
    const shapeChoices = [["", t("Automatisch")], ...NODE_SHAPES.map((shape) => [shape, shapeLabel(shape)])];
    const currentNumbering = NUMBERING.includes(idea.numbering) ? idea.numbering : "";
    let selectedNumbering = currentNumbering;
    const frameNames = [...new Set(activeIdeas.filter((i) => i.category === (idea.category || currentCategory)).map((i) => i.frame).filter(Boolean))];
    const rawText = idea.raw_text;
    const dueValues = dueInputValues(idea.due);
    const calendarOn = Boolean(sensor && sensor.attributes.calendar);
    const echos = alexaEchos(this._hass);
    const currentEchos = idea.echos || [];
    let selectedEchos = [...currentEchos];
    const currentMarkers = ideaMarkers(idea);
    const selectedMarkers = new Set(currentMarkers);
    const hasSubtasks = Boolean(idea.subtasks && idea.subtasks.total);
    const currentProgress = Number(idea.progress) || 0;
    let selectedProgress = currentProgress;

    this._openDialog(t("✏️ Notiz bearbeiten"), (body) => {
      body.innerHTML = `
        <div class="action-dialog-top-actions">
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveEditTopBtn">${t("Speichern")}</button>
        </div>
        <div class="action-dialog-label">${t("Titel:")}</div>
        <textarea class="action-dialog-textarea" id="editTextarea" rows="2">${this._escapeHtml(currentText)}</textarea>
        <div class="action-dialog-error" id="editTextError" style="display: none;"></div>
        <div class="action-dialog-label">${t("Beschreibung:")}</div>
        ${micTextarea(`<textarea class="action-dialog-textarea" id="editDescription" rows="4" placeholder="${t("Optional: Details, Links, Notizen …")}">${this._escapeHtml(idea.description || "")}</textarea>`, "editDescription")}
        <div class="lvl" data-lvl="normal"><div class="action-dialog-label">${t("Anhänge:")}</div>
        <div id="editAttachments"></div></div>
        ${rawText && rawText !== currentText ? `<div class="lvl" data-lvl="pro">
          <div class="action-dialog-label">${t("Original gesprochen:")}</div>
          <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px;">
            <span id="editOriginalText" style="flex: 1 1 180px; color: var(--secondary-text-color);">${this._escapeHtml(rawText)}</span>
            <button class="action-dialog-btn action-dialog-btn-cancel" id="editUseOriginal" style="min-height: 44px;">${t("Übernehmen")}</button>
          </div></div>
        ` : ""}

        <div class="action-dialog-label">${t("Priorität:")}</div>
        <div class="action-dialog-prio-grid" id="editPrioGrid">
          <div class="action-dialog-prio-chip ${selectedPrio === "low" ? "selected" : ""}" data-prio="low" style="--chip-prio-color: #10b981;">${t("🟢 Niedrig")}</div>
          <div class="action-dialog-prio-chip ${selectedPrio === "medium" ? "selected" : ""}" data-prio="medium" style="--chip-prio-color: #eab308;">${t("🟡 Mittel")}</div>
          <div class="action-dialog-prio-chip ${selectedPrio === "high" ? "selected" : ""}" data-prio="high" style="--chip-prio-color: #f97316;">${t("🔴 Hoch")}</div>
          <div class="action-dialog-prio-chip ${selectedPrio === "urgent" ? "selected" : ""}" data-prio="urgent" style="--chip-prio-color: #ef4444;">${t("🔥 Dringend")}</div>
        </div>

        <div class="lvl" data-lvl="normal"><div class="action-dialog-label">${t("Marker:")}</div>
        <div class="action-dialog-prio-grid" id="editMarkerGrid">
          ${MARKERS.map((marker) => `<div class="action-dialog-prio-chip ${selectedMarkers.has(marker) ? "selected" : ""}" data-marker="${marker}" title="${this._escapeHtml(markerLabel(marker))}">${markerIcon(marker)} ${this._escapeHtml(markerLabel(marker))}</div>`).join("")}
        </div></div>

        <div class="lvl" data-lvl="pro"><div class="action-dialog-label">${t("Fortschritt:")}</div>
        ${hasSubtasks
          ? `<div class="action-dialog-hint">${t("Kommt aus den Unteraufgaben: {done} von {total} erledigt, {percent} %.", { done: idea.subtasks.done, total: idea.subtasks.total, percent: idea.subtasks.percent })}</div>`
          : `<div class="action-dialog-prio-grid" id="editProgressGrid">
          ${[0, 25, 50, 75, 100].map((step) => `<div class="action-dialog-prio-chip ${step === selectedProgress ? "selected" : ""}" data-progress="${step}">${step} %</div>`).join("")}
        </div>`}</div>

        <div class="action-dialog-label">${t("Kategorie:")}</div>
        <div class="action-dialog-categories-grid" id="editCatGrid">
          ${categories
            .map((cat) => {
              const isSel = cat === selectedCat;
              const color = this._getCategoryColor(cat);
              return `
                <div class="action-dialog-cat-chip ${isSel ? "selected" : ""}" data-cat="${this._escapeHtml(cat)}" style="--chip-color: ${color};">
                  <span class="action-dialog-cat-dot"></span>
                  <span class="action-dialog-cat-name">${this._escapeHtml(cat)}${linkedListMark(sensor, cat)}</span>
                </div>
              `;
            })
            .join("")}
        </div>

        <div class="action-dialog-label" style="margin-top: 6px;">${t("Termin:")}</div>
        <div class="action-dialog-due-row">
          <input type="date" class="action-dialog-input" id="editDueDate" value="${dueValues.date}">
          <input type="time" class="action-dialog-input" id="editDueTime" value="${dueValues.time}">
          <button class="action-dialog-btn action-dialog-btn-cancel action-dialog-due-clear" id="editDueClear" title="${t("Termin entfernen")}" aria-label="${t("Termin entfernen")}">✕</button>
        </div>
        <div class="action-dialog-hint">${t("Ohne Uhrzeit erinnert Brainstorm um 9:00.")}</div>
        ${this._placeField(idea.place)}
        ${calendarOn ? `<div class="action-dialog-label" style="margin-top: 6px;">${t("Kalender:")}</div>
        <select class="action-dialog-input" id="editCalendar">${calendarOptions(idea.calendar)}</select>` : ""}
        <div class="lvl" data-lvl="normal"><div class="action-dialog-label" style="margin-top: 6px;">${t("Wiederholen:")}</div>
        <select class="action-dialog-input" id="editRepeat" title="${t("Abgehakt kommt die Notiz mit ihren Unteraufgaben zum nächsten Termin wieder.")}">${repeatOptions(idea.repeat)}</select></div>
        ${rotationFields(this._hass, idea, "action-dialog")}
        <div class="action-dialog-label">${t("Mein Tag:")}</div>
        <select class="action-dialog-input" id="editMyDay" title="${t("Für heute vornehmen: morgens, tagsüber oder abends. Gilt nur heute und kommt ins Briefing.")}">${myDayOptions(idea.my_day)}</select>
        ${habitField(idea, "action-dialog")}
        ${snoozeField(idea, "action-dialog")}

        ${echos.length ? `
          <details class="action-dialog-echo-details" data-lvl="pro">
          <summary class="action-dialog-echo-summary">
            <span class="action-dialog-label">${t("Erinnern auf:")}</span>
            <span class="action-dialog-echo-chosen" id="editEchoChosen"></span>
          </summary>
          <div class="action-dialog-echo-grid" id="editEchoGrid">
            ${echos
              .map(
                (echo) => `
              <div class="action-dialog-cat-chip ${currentEchos.includes(echo.id) ? "selected" : ""}" data-echo="${this._escapeHtml(echo.id)}">
                <span class="action-dialog-cat-dot"></span>
                <span class="action-dialog-cat-name">${this._escapeHtml(echo.name)}</span>
              </div>
            `
              )
              .join("")}
          </div>
          <div class="action-dialog-hint">${t("Ohne Auswahl gelten die Einstellungen der Erinnerungen.")}</div>
          </details>
        ` : ""}

        <div class="lvl" data-lvl="normal"><div class="action-dialog-label" style="margin-top: 6px;">${t("Übergeordnete Aufgabe:")}</div>
        <select class="action-dialog-input" id="editParentSelect" style="cursor: pointer; width: 100%;">${parentOptions(activeIdeas, id, currentParentId, idea.category || currentCategory)}</select></div>

        ${hasSubtasks ? `<div class="lvl" data-lvl="pro">
        <div class="action-dialog-label">${t("Unterpunkte nummerieren:")}</div>
        <div class="action-dialog-prio-grid" id="editNumberingGrid">
          ${["", ...NUMBERING].map((style) => `<div class="action-dialog-prio-chip ${style === selectedNumbering ? "selected" : ""}" data-numbering="${style}">${numberingLabel(style)}</div>`).join("")}
        </div>
        <div class="action-dialog-label">${t("Unterpunkte sortieren:")}</div>
        <div class="action-dialog-prio-grid" id="editSortGrid">
          ${sortChoices().map(([by, reverse, label]) => `<div class="action-dialog-prio-chip" data-sort="${by}"${reverse ? " data-reverse" : ""}>${label}</div>`).join("")}
        </div>
        <div class="action-dialog-hint" id="editSortHint">${t("Sortiert sofort, ↶ macht es rückgängig.")}</div>
        <button class="action-dialog-btn action-dialog-btn-cancel" id="editSortUndo" style="display: none; min-height: 44px; margin-bottom: 12px;">${t("↶ Sortieren rückgängig")}</button>
        </div>` : ""}

        <div class="lvl" data-lvl="pro"><div class="action-dialog-label">${t("Callout:")}</div>
        <input class="action-dialog-input" id="editCallout" maxlength="200" style="width: 100%;" placeholder="${t("Optional: kurze Anmerkung in einer Sprechblase")}" value="${this._escapeHtml(idea.callout || "")}">
        <div class="action-dialog-label">${t("Rahmen:")}</div>
        <input class="action-dialog-input" id="editFrame" maxlength="40" style="width: 100%;" list="editFrameNames" placeholder="${t("Optional: Name eines Rahmens")}" value="${this._escapeHtml(idea.frame || "")}">
        <datalist id="editFrameNames">${frameNames.map((f) => `<option value="${this._escapeHtml(f)}"></option>`).join("")}</datalist>

        <div class="action-dialog-label">${t("Form auf der Mindmap:")}</div>
        <div class="action-dialog-prio-grid" id="editShapeGrid" style="grid-template-columns: repeat(3, 1fr); margin-bottom: 4px;">
          ${shapeChoices.map(([value, label]) => `<div class="action-dialog-prio-chip ${value === selectedShape ? "selected" : ""}" data-shape="${value}">${label}</div>`).join("")}
        </div>
        <div class="action-dialog-hint">${t("Automatisch: Sprachnotizen als Sprechblase, sonst die Form der Map.")}</div></div>

        <div class="action-dialog-footer">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelEditBtn">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveEditBtn">${t("Speichern")}</button>
        </div>
      `;

      addMoreFields(body, this._applyLevel(), "action-dialog-btn action-dialog-btn-cancel");
      const textarea = body.querySelector("#editTextarea");
      renderAttachments(body.querySelector("#editAttachments"), {
        hass: this._hass,
        idea: { ...idea, id },
        canEdit: true,
        dropTarget: body,
      });
      const useOriginal = body.querySelector("#editUseOriginal");
      if (useOriginal) {
        useOriginal.addEventListener("click", () => {
          textarea.value = rawText;
          textarea.focus();
        });
      }
      const textError = body.querySelector("#editTextError");
      const saveBtn = body.querySelector("#saveEditBtn");
      const cancelBtn = body.querySelector("#cancelEditBtn");
      const catChips = body.querySelectorAll("#editCatGrid .action-dialog-cat-chip");
      const prioChips = body.querySelectorAll("#editPrioGrid .action-dialog-prio-chip");
      body.querySelectorAll("#editMarkerGrid .action-dialog-prio-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          const marker = chip.getAttribute("data-marker");
          if (selectedMarkers.has(marker)) selectedMarkers.delete(marker);
          else selectedMarkers.add(marker);
          chip.classList.toggle("selected", selectedMarkers.has(marker));
        });
      });
      const progressChips = body.querySelectorAll("#editProgressGrid .action-dialog-prio-chip");
      progressChips.forEach((chip) => {
        chip.addEventListener("click", () => {
          progressChips.forEach((c) => c.classList.remove("selected"));
          chip.classList.add("selected");
          selectedProgress = Number(chip.getAttribute("data-progress")) || 0;
        });
      });
      const pickOne = (selector, attr, set) => {
        const chips = body.querySelectorAll(selector);
        chips.forEach((chip) => {
          chip.addEventListener("click", () => {
            chips.forEach((c) => c.classList.remove("selected"));
            chip.classList.add("selected");
            set(chip.getAttribute(attr) || "");
          });
        });
      };
      pickOne("#editShapeGrid .action-dialog-prio-chip", "data-shape", (v) => { selectedShape = v; });
      pickOne("#editNumberingGrid .action-dialog-prio-chip", "data-numbering", (v) => { selectedNumbering = v; });
      const sortHint = body.querySelector("#editSortHint");
      const sortUndo = body.querySelector("#editSortUndo");
      let sortBefore = null;
      body.querySelectorAll("#editSortGrid [data-sort]").forEach((chip) => {
        chip.addEventListener("click", async () => {
          const ideas = (this._getSensorEntity()?.attributes.ideas) || [];
          const order = ideas.filter((i) => i.parent_id === id).map((i) => i.id);
          try {
            await this._hass.callService("brainstorm", "sort_children", {
              parent_id: id,
              by: chip.getAttribute("data-sort"),
              reverse: chip.hasAttribute("data-reverse"),
            });
            if (!sortBefore) sortBefore = order;
            sortHint.textContent = t("Sortiert.");
            sortUndo.style.display = "";
          } catch (err) {
            console.error("Failed to sort subtasks", err);
            sortHint.textContent = t("Sortieren hat nicht geklappt.");
          }
        });
      });
      if (sortUndo) {
        sortUndo.addEventListener("click", async () => {
          if (!sortBefore) return;
          try {
            await this._hass.callService("brainstorm", "sort_children", { parent_id: id, ids: sortBefore });
            sortBefore = null;
            sortUndo.style.display = "none";
            sortHint.textContent = t("Sortiert sofort, ↶ macht es rückgängig.");
          } catch (err) {
            console.error("Failed to undo sorting", err);
            sortHint.textContent = t("Rückgängig ging nicht");
          }
        });
      }
      const dueDate = body.querySelector("#editDueDate");
      const dueTime = body.querySelector("#editDueTime");

      wireRotation(body);
      body.querySelector("#editDueClear").addEventListener("click", () => {
        dueDate.value = "";
        dueTime.value = "";
      });
      const echoChosen = body.querySelector("#editEchoChosen");
      const showChosenEchos = () => {
        if (!echoChosen) return;
        const names = echos.filter((echo) => selectedEchos.includes(echo.id)).map((echo) => echo.name);
        echoChosen.textContent = names.length ? names.join(", ") : t("Wie in den Einstellungen");
      };
      showChosenEchos();
      body.querySelectorAll("#editEchoGrid .action-dialog-cat-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          const echo = chip.getAttribute("data-echo");
          chip.classList.toggle("selected");
          selectedEchos = chip.classList.contains("selected")
            ? [...selectedEchos, echo]
            : selectedEchos.filter((e) => e !== echo);
          showChosenEchos();
        });
      });

      setTimeout(() => {
        if (textarea) {
          textarea.focus();
          textarea.setSelectionRange(textarea.value.length, textarea.value.length);
        }
      }, 50);

      const showTextError = (msg) => {
        if (!textError || !textarea) return;
        textError.textContent = msg;
        textError.style.display = "flex";
        textarea.classList.remove("input-error");
        void textarea.offsetWidth;
        textarea.classList.add("input-error");
        textarea.focus();
      };

      const clearTextError = () => {
        if (textError) {
          textError.textContent = "";
          textError.style.display = "none";
        }
        if (textarea) textarea.classList.remove("input-error");
      };

      textarea.addEventListener("input", clearTextError);

      prioChips.forEach((chip) => {
        chip.addEventListener("click", () => {
          prioChips.forEach((c) => c.classList.remove("selected"));
          chip.classList.add("selected");
          selectedPrio = chip.getAttribute("data-prio");
        });
      });

      catChips.forEach((chip) => {
        chip.addEventListener("click", () => {
          catChips.forEach((c) => c.classList.remove("selected"));
          chip.classList.add("selected");
          selectedCat = chip.getAttribute("data-cat");
        });
      });

      const handleSave = async () => {
        const newText = (textarea.value || "").trim();
        if (!newText) {
          showTextError(t("⚠️ Der Text darf nicht leer sein."));
          return;
        }
        if (rotationInvalid(body)) return;
        this._closeDialog();

        const payload = { id: id, text: newText, priority: selectedPrio };
        const newDescription = (body.querySelector("#editDescription").value || "").trim();
        if (newDescription !== (idea.description || "")) {
          payload.description = newDescription;
        }
        if (selectedCat && selectedCat !== currentCategory) {
          payload.category = selectedCat;
        }
        const newDue = dueFromInputValues(dueDate.value, dueTime.value);
        const oldDue = idea.due ? new Date(idea.due).getTime() : null;
        if ((newDue ? new Date(newDue).getTime() : null) !== oldDue) {
          payload.due = newDue;
        }
        if ([...selectedEchos].sort().join() !== [...currentEchos].sort().join()) {
          payload.echos = selectedEchos.length ? selectedEchos : null;
        }
        const calendarSelect = body.querySelector("#editCalendar");
        if (calendarSelect) {
          const newCalendar = readCalendar(calendarSelect.value, idea.calendar);
          if (newCalendar !== undefined) payload.calendar = newCalendar;
        }
        const place = body.querySelector("#editPlace");
        if (place && place.value !== (idea.place || "")) payload.place = place.value || null;
        const newRepeat = body.querySelector("#editRepeat").value || "";
        if (newRepeat !== (idea.repeat || "")) {
          payload.repeat = newRepeat;
        }
        const newRotation = readRotation(body, idea);
        if (newRotation !== undefined) payload.rotation = newRotation;
        const newMyDay = body.querySelector("#editMyDay").value || "";
        if (newMyDay !== (idea.my_day || "")) payload.my_day = newMyDay || null;
        const newHabit = readHabit(body, idea);
        if (newHabit !== undefined) payload.habit = newHabit;
        const newSnooze = readSnooze(body, idea);
        if (newSnooze !== undefined) payload.snoozed_until = newSnooze;
        const newMarkers = MARKERS.filter((marker) => selectedMarkers.has(marker));
        if (newMarkers.join() !== currentMarkers.join()) {
          payload.markers = newMarkers;
        }
        if (!hasSubtasks && selectedProgress !== currentProgress) {
          payload.progress = selectedProgress;
        }
        if (selectedShape !== currentShape) payload.shape = selectedShape || null;
        if (hasSubtasks && selectedNumbering !== currentNumbering) payload.numbering = selectedNumbering || null;
        const newCallout = (body.querySelector("#editCallout").value || "").trim();
        if (newCallout !== (idea.callout || "")) payload.callout = newCallout || null;
        const newFrame = (body.querySelector("#editFrame").value || "").trim();
        if (newFrame !== (idea.frame || "")) payload.frame = newFrame || null;
        const parentSelect = body.querySelector("#editParentSelect");
        if (parentSelect) {
          const selectedPid = parentSelect.value || "";
          if (selectedPid !== (currentParentId || "")) {
            payload.parent_id = selectedPid;
          }
        }

        try {
          await this._hass.callService("brainstorm", "update_idea", payload);
        } catch (err) {
          console.error("Failed to update idea", err);
        }
      };

      saveBtn.addEventListener("click", handleSave);
      body.querySelector("#saveEditTopBtn").addEventListener("click", handleSave);
      cancelBtn.addEventListener("click", () => this._closeDialog());
      if (this._config.show_mic !== false) this._dialogMics = wireMics(body, () => this._hass);
      textarea.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
          e.preventDefault();
          handleSave();
        }
      });
    });
  }

  _changeCategory(id, currentCategory, noteText) {
    const sensor = this._getSensorEntity();
    const categories = sensor ? (sensor.attributes.categories || ["Inbox"]) : ["Inbox"];
    const counts = sensor ? (sensor.attributes.category_counts || {}) : {};

    this._openDialog(t("🏷️ Kategorie auswählen"), (body) => {
      let previewHtml = "";
      if (noteText) {
        previewHtml = `<div class="action-dialog-note-preview">"${this._escapeHtml(noteText)}"</div>`;
      }

      body.innerHTML = `
        ${previewHtml}
        <div class="action-dialog-label">${t("Kategorie wählen:")}</div>
        <div class="action-dialog-categories-grid">
          ${categories
            .map((cat) => {
              const isSel = cat === currentCategory;
              const color = this._getCategoryColor(cat);
              const count = counts[cat] || 0;
              return `
                <div class="action-dialog-cat-chip ${isSel ? "selected" : ""}" data-cat="${this._escapeHtml(cat)}" style="--chip-color: ${color};">
                  <span class="action-dialog-cat-dot"></span>
                  <span class="action-dialog-cat-name">${this._escapeHtml(cat)}${linkedListMark(sensor, cat)}</span>
                  <span class="action-dialog-cat-count">${isSel ? "✓" : count}</span>
                </div>
              `;
            })
            .join("")}
        </div>
        <div class="action-dialog-label" style="margin-top: 6px;">${t("Oder neue Kategorie anlegen:")}</div>
        <div class="action-dialog-new-cat-row">
          <input type="text" class="action-dialog-input" id="newCatInput" placeholder="${t("Kategoriename...")}" />
          <button class="action-dialog-btn action-dialog-btn-primary" id="addNewCatBtn">${t("➕ Erstellen")}</button>
        </div>
        <div class="action-dialog-error" id="newCatError" style="display: none;"></div>
      `;

      body.querySelectorAll(".action-dialog-cat-chip").forEach((chip) => {
        chip.addEventListener("click", async () => {
          const newCat = chip.getAttribute("data-cat");
          this._closeDialog();
          if (newCat && newCat !== currentCategory) {
            try {
              await this._hass.callService("brainstorm", "update_idea", {
                id: id,
                category: newCat,
              });
            } catch (err) {
              console.error("Failed to update category", err);
            }
          }
        });
      });

      const newCatInput = body.querySelector("#newCatInput");
      const newCatError = body.querySelector("#newCatError");
      const addNewCatBtn = body.querySelector("#addNewCatBtn");

      const showCatError = (msg) => {
        if (!newCatError || !newCatInput) return;
        newCatError.textContent = msg;
        newCatError.style.display = "flex";
        newCatInput.classList.remove("input-error");
        void newCatInput.offsetWidth;
        newCatInput.classList.add("input-error");
        newCatInput.focus();
      };

      const clearCatError = () => {
        if (newCatError) {
          newCatError.textContent = "";
          newCatError.style.display = "none";
        }
        if (newCatInput) newCatInput.classList.remove("input-error");
      };

      newCatInput.addEventListener("input", clearCatError);

      const handleCreateCat = async () => {
        const val = (newCatInput.value || "").trim();
        if (!val) {
          showCatError(t("⚠️ Bitte gib einen Kategorienamen ein."));
          return;
        }
        if (categories.some((c) => c.toLowerCase() === val.toLowerCase())) {
          showCatError(t('⚠️ Die Kategorie "{name}" existiert bereits.', { name: val }));
          return;
        }
        this._closeDialog();
        try {
          await this._hass.callService("brainstorm", "add_category", { name: val });
          await this._hass.callService("brainstorm", "update_idea", { id: id, category: val });
        } catch (err) {
          console.error("Failed to add category", err);
        }
      };

      addNewCatBtn.addEventListener("click", handleCreateCat);
      newCatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") handleCreateCat();
      });
      setTimeout(() => newCatInput && newCatInput.focus(), 60);
    });
  }

  _addCategory() {
    const sensor = this._getSensorEntity();
    const existingCats = (sensor && sensor.attributes && sensor.attributes.categories) || [];

    this._openDialog(t("➕ Neue Kategorie"), (body) => {
      body.innerHTML = `
        <div class="action-dialog-label">${t("Name der neuen Kategorie:")}</div>
        <div style="width: 100%; display: flex; flex-direction: column;">
          <input type="text" class="action-dialog-input" id="createCatInput" placeholder="${t("z. B. Smart Home, Finanzen, Einkaufen...")}" style="width: 100%;" />
          <div class="action-dialog-error" id="createCatError" style="display: none;"></div>
        </div>
        <div class="action-dialog-footer">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelAddCatBtn">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="saveAddCatBtn">${t("Kategorie erstellen")}</button>
        </div>
      `;

      const input = body.querySelector("#createCatInput");
      const errDiv = body.querySelector("#createCatError");
      const saveBtn = body.querySelector("#saveAddCatBtn");
      const cancelBtn = body.querySelector("#cancelAddCatBtn");

      const showError = (msg) => {
        if (!errDiv || !input) return;
        errDiv.textContent = msg;
        errDiv.style.display = "flex";
        input.classList.remove("input-error");
        void input.offsetWidth;
        input.classList.add("input-error");
        input.focus();
      };

      const clearError = () => {
        if (errDiv) {
          errDiv.textContent = "";
          errDiv.style.display = "none";
        }
        if (input) input.classList.remove("input-error");
      };

      input.addEventListener("input", clearError);

      const handleAdd = async () => {
        const name = (input.value || "").trim();
        if (!name) {
          showError(t("⚠️ Bitte gib einen Kategorienamen ein."));
          return;
        }
        if (existingCats.some((c) => c.toLowerCase() === name.toLowerCase())) {
          showError(t('⚠️ Die Kategorie "{name}" existiert bereits.', { name }));
          return;
        }
        this._closeDialog();
        try {
          await this._hass.callService("brainstorm", "add_category", { name: name });
        } catch (err) {
          console.error("Failed to add category", err);
        }
      };

      saveBtn.addEventListener("click", handleAdd);
      cancelBtn.addEventListener("click", () => this._closeDialog());
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") handleAdd();
      });
      setTimeout(() => input && input.focus(), 60);
    });
  }

  _manageCategories() {
    const sensor = this._getSensorEntity();
    const categories = sensor?.attributes?.categories || ["Inbox"];
    if (!categories.length) return;
    this._openDialog(t("Kategorien verwalten"), (body) => {
      body.innerHTML = `
        <label class="action-dialog-label" for="manageCategorySelect">${t("Kategorie")}</label>
        <select class="action-dialog-input" id="manageCategorySelect">
          ${categories.map((category) => `<option value="${this._escapeHtml(category)}">${this._escapeHtml(category)}${linkedListSign(sensor, category)}</option>`).join("")}
        </select>
        <div class="action-dialog-footer">
          <button type="button" class="action-dialog-btn action-dialog-btn-cancel" id="manageCategoryDelete">${t("Löschen")}</button>
          <button type="button" class="action-dialog-btn action-dialog-btn-primary" id="manageCategoryEdit">${t("Bearbeiten")}</button>
        </div>`;
      const select = body.querySelector("#manageCategorySelect");
      if (categories.includes(this._selectedCategory)) select.value = this._selectedCategory;
      const remove = body.querySelector("#manageCategoryDelete");
      const update = () => { remove.disabled = select.value === "Inbox"; };
      select.addEventListener("change", update);
      update();
      remove.addEventListener("click", () => this._removeCategory(select.value));
      body.querySelector("#manageCategoryEdit").addEventListener("click", () => this._showStyleCategoryDialog(select.value));
    });
  }

  _removeCategory(categoryName) {
    if (categoryName === "Inbox") return;
    this._openDialog(t("🗑️ Kategorie löschen?"), (body) => {
      body.innerHTML = `
        <p style="margin: 8px 0; font-size: 0.9rem; line-height: 1.4; color: var(--primary-text-color, #212121);">
          ${t('Möchtest du die Kategorie <strong>"{name}"</strong> wirklich löschen?', { name: this._escapeHtml(categoryName) })}
        </p>
        <p style="margin: 0 0 12px 0; font-size: 0.8rem; color: var(--secondary-text-color, #64748b);">
          ${t("Enthaltene Notizen werden automatisch in die Kategorie <em>Inbox</em> verschoben.")}
        </p>
        <div class="action-dialog-footer">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelRemoveCatBtn">${t("Abbrechen")}</button>
          <button class="action-dialog-btn action-dialog-btn-primary" id="confirmRemoveCatBtn" style="background: var(--error-color, #db4437);">${t("Löschen")}</button>
        </div>
      `;

      body.querySelector("#cancelRemoveCatBtn").addEventListener("click", () => this._closeDialog());
      body.querySelector("#confirmRemoveCatBtn").addEventListener("click", async () => {
        this._closeDialog();
        try {
          await this._hass.callService("brainstorm", "remove_category", {
            name: categoryName,
          });
          if (String(this._selectedCategory).trim() === String(categoryName).trim()) {
            this._selectedCategory = "all";
            this._saveSelectedCategory();
          }
        } catch (e) {
          console.error("Failed to remove category", e);
        }
      });
    });
  }

  _showStyleCategoryDialog(category) {
    const currentColor = this._getCategoryColor(category);
    const currentIcon = this._getCategoryIcon(category);

    this._openDialog(t("🎨 Design für „{name}“", { name: this._escapeHtml(category) }), (body) => {
      const canRename = category !== "Inbox";
      body.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: 14px;">
          ${canRename ? `<div>
            <label class="action-dialog-label" for="styleNameInput" style="display: block; margin-bottom: 6px;">${t("Name:")}</label>
            <input type="text" class="action-dialog-input" id="styleNameInput" maxlength="100" value="${this._escapeHtml(category)}" style="width: 100%; box-sizing: border-box;" />
            <div style="margin-top: 4px; font-size: 0.75rem; color: var(--secondary-text-color, #64748b);">${t("Notizen, Freigaben und Einstellungen ziehen mit um.")}</div>
          </div>` : ""}
          <div>
            <label class="action-dialog-label" style="display: block; margin-bottom: 6px;">${t("Icon (Home Assistant / MDI):")}</label>
            <div style="display: flex; gap: 8px; align-items: center;">
              <span id="styleIconPreview" style="display: inline-flex; align-items: center; justify-content: center; width: 36px; height: 36px; border-radius: 8px; background: rgba(0,0,0,0.06); color: ${currentColor}; font-size: 20px;">
                <ha-icon icon="${this._escapeHtml(currentIcon)}" style="--mdc-icon-size: 22px; width: 22px; height: 22px;"></ha-icon>
              </span>
              <input type="text" class="action-dialog-input" id="styleIconInput" value="${this._escapeHtml(currentIcon)}" placeholder="${t("z. B. mdi:home-automation")}" style="flex: 1;" />
            </div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;">
              ${["mdi:inbox", "mdi:home-automation", "mdi:flower", "mdi:clipboard-check-outline", "mdi:calendar-check", "mdi:brain", "mdi:cart", "mdi:account-group", "mdi:briefcase", "mdi:cash-multiple", "mdi:car", "mdi:beach", "mdi:heart-pulse"]
                .map((ic) => `<button type="button" class="action-dialog-quick-icon" data-icon="${ic}" style="padding: 2px 6px; font-size: 0.75rem; border-radius: 4px; border: 1px solid var(--divider-color, rgba(0,0,0,0.12)); background: var(--secondary-background-color, transparent); cursor: pointer; color: var(--primary-text-color);"><ha-icon icon="${ic}" style="--mdc-icon-size: 14px; width: 14px; height: 14px;"></ha-icon></button>`)
                .join("")}
            </div>
          </div>
          <div>
            <label class="action-dialog-label" style="display: block; margin-bottom: 6px;">${t("Akzentfarbe:")}</label>
            <div style="display: flex; gap: 10px; align-items: center;">
              <input type="color" id="styleColorPicker" value="${currentColor.startsWith('#') && currentColor.length === 7 ? currentColor : '#2563eb'}" style="width: 44px; height: 38px; border: none; border-radius: 6px; cursor: pointer; background: transparent;" />
              <input type="text" class="action-dialog-input" id="styleColorInput" value="${currentColor}" placeholder="#2563eb" style="flex: 1;" />
            </div>
          </div>
        </div>
        <div class="action-dialog-footer" style="margin-top: 18px; display: flex; justify-content: space-between;">
          <button class="action-dialog-btn action-dialog-btn-cancel" id="resetCatStyleBtn" style="color: #ef4444;">${t("Zurücksetzen")}</button>
          <div style="display: flex; gap: 8px;">
            <button class="action-dialog-btn action-dialog-btn-cancel" id="cancelStyleCatBtn">${t("Abbrechen")}</button>
            <button class="action-dialog-btn action-dialog-btn-primary" id="saveStyleCatBtn">${t("Speichern")}</button>
          </div>
        </div>
      `;

      const iconInput = body.querySelector("#styleIconInput");
      const iconPreview = body.querySelector("#styleIconPreview");
      const colorPicker = body.querySelector("#styleColorPicker");
      const colorInput = body.querySelector("#styleColorInput");
      const saveBtn = body.querySelector("#saveStyleCatBtn");
      const resetBtn = body.querySelector("#resetCatStyleBtn");
      const cancelBtn = body.querySelector("#cancelStyleCatBtn");

      const updatePreview = () => {
        const ic = (iconInput.value || "mdi:tag-outline").trim();
        const col = (colorInput.value || colorPicker.value).trim();
        if (iconPreview) {
          iconPreview.innerHTML = `<ha-icon icon="${this._escapeHtml(ic)}" style="--mdc-icon-size: 22px; width: 22px; height: 22px;"></ha-icon>`;
          iconPreview.style.color = col;
        }
      };

      iconInput.addEventListener("input", updatePreview);
      colorPicker.addEventListener("input", (e) => {
        colorInput.value = e.target.value;
        updatePreview();
      });
      colorInput.addEventListener("input", (e) => {
        if (e.target.value.startsWith("#") && e.target.value.length === 7) {
          colorPicker.value = e.target.value;
        }
        updatePreview();
      });

      body.querySelectorAll(".action-dialog-quick-icon").forEach((btn) => {
        btn.addEventListener("click", () => {
          iconInput.value = btn.getAttribute("data-icon");
          updatePreview();
        });
      });

      saveBtn.addEventListener("click", async () => {
        const icon = (iconInput.value || "").trim();
        const color = (colorInput.value || colorPicker.value).trim();
        const nameInput = body.querySelector("#styleNameInput");
        const newName = nameInput ? nameInput.value.trim() : category;
        this._closeDialog();
        let target = category;
        if (newName && newName !== category) {
          try {
            await this._hass.callService("brainstorm", "rename_category", {
              category: category,
              name: newName,
            });
            target = newName;
            if (String(this._selectedCategory).trim() === category) {
              this._selectedCategory = newName;
              this._saveSelectedCategory();
            }
          } catch (err) {
            this._notify((err && err.message) || t("Das hat nicht geklappt."));
            return;
          }
        }
        try {
          await this._hass.callService("brainstorm", "set_category_style", {
            category: target,
            icon: icon,
            color: color,
          });
        } catch (err) {
          console.error("Failed to update category style", err);
        }
      });

      resetBtn.addEventListener("click", async () => {
        this._closeDialog();
        try {
          await this._hass.callService("brainstorm", "set_category_style", {
            category: category,
            reset: true,
          });
        } catch (err) {
          console.error("Failed to reset category style", err);
        }
      });

      cancelBtn.addEventListener("click", () => this._closeDialog());
    });
  }

  _openBringMenu(item) {
    const backdrop = this.shadowRoot.getElementById("appleContextMenu");
    const titleEl = this.shadowRoot.getElementById("appleMenuTitle");
    const actionsEl = this.shadowRoot.getElementById("appleMenuActions");
    if (!backdrop || !titleEl || !actionsEl) return;
    titleEl.textContent = `🛒 ${item.text}`;
    const messages = [
      ["going_shopping", "🚶", t("Ich gehe einkaufen")],
      ["shopping_done", "✅", t("Einkauf erledigt")],
      ["changed_list", "📝", t("Liste geändert")],
    ];
    actionsEl.innerHTML = messages
      .map(
        ([message, icon, label]) => `
        <button class="apple-menu-btn" data-message="${message}">
          <span class="btn-icon">${icon}</span>
          <div class="btn-content"><span>${label}</span></div>
        </button>`
      )
      .join("");
    actionsEl.querySelectorAll(".apple-menu-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        this._closeContextMenu();
        this._sendBringMessage(item, btn.getAttribute("data-message"));
      });
    });
    backdrop.style.display = "flex";
  }

  async _sendBringMessage(item, message) {
    let text;
    try {
      await this._hass.callService("brainstorm", "bring_message", { id: item.id, message });
      text = t("Bring-Nachricht gesendet");
    } catch (err) {
      console.error("Failed to send Bring message", err);
      text = t("Bring-Nachricht fehlgeschlagen: {error}", { error: (err && err.message) || err });
    }
    this.dispatchEvent(
      new CustomEvent("hass-notification", { detail: { message: text }, bubbles: true, composed: true })
    );
  }

  _currentUserId() {
    const sensor = this._getSensorEntity();
    return (sensor && sensor.attributes.current_user) || (this._hass && this._hass.user && this._hass.user.id) || "";
  }

  // The calendar of a habit: streak, best streak and the days to tick off
  _showHabit(idea) {
    if (!this._hass || !idea || !idea.habit) return;
    this._openDialog(t("🔥 Kalender"), (body) => renderHabit(body, { hass: this._hass, idea, close: () => this._closeDialog(), prefix: "action-dialog" }));
  }

  // The comments of a note: read, write, delete your own
  _showComments(idea) {
    if (!this._hass || !idea) return;
    this._openDialog(t("💬 Kommentare"), (body) => renderComments(body, { hass: this._hass, idea, close: () => this._closeDialog(), prefix: "action-dialog" }));
  }

  _showBringSend(idea) {
    if (!this._hass || !idea || !this._bring) return;
    const sensor = this._getSensorEntity();
    const children = ((sensor && sensor.attributes.ideas) || []).filter((item) => item.parent_id === idea.id);
    const done = (response) => this.dispatchEvent(
      new CustomEvent("hass-notification", { detail: { message: bringSentText(response, this._bring) }, bubbles: true, composed: true })
    );
    this._openDialog(t("🛒 An Bring! senden"), (body) => renderBringSend(body, { hass: this._hass, idea, bring: this._bring, children, close: () => this._closeDialog(), done, prefix: "action-dialog" }));
  }

  _showChoreHandover(idea) {
    if (!this._hass || !idea || !this._choreops) return;
    this._openDialog(t("🏅 An ChoreOps übergeben"), (body) => renderChoreHandover(body, { hass: this._hass, idea, users: this._choreops.users, points: this._choreops.points, close: () => this._closeDialog(), prefix: "action-dialog" }));
  }

  // Guided first start: welcome on an empty list, a bar while the examples are there
  _onboardingModule() {
    if (!this._onboardingLoad) {
      const url = new URL(`./brainstorm-onboarding.js${new URL(import.meta.url).search}`, import.meta.url);
      this._onboardingLoad = import(url.href).catch((err) => {
        this._onboardingLoad = null;
        throw err;
      });
    }
    return this._onboardingLoad;
  }

  async _showOnboarding(ideasList, kind, attributes) {
    if (kind === "welcome") {
      ideasList.innerHTML = `<div class="empty-state">${t("✨ Noch keine aktiven Ideen. Tippe oben eine Idee ein oder sprich mit Alexa!")}</div>`;
    }
    let mod;
    try {
      mod = await this._onboardingModule();
    } catch (err) {
      console.warn("Brainstorm: guided start not loaded", err);
      return;
    }
    if (!this.shadowRoot.getElementById("onboardingCss")) {
      const style = document.createElement("style");
      style.id = "onboardingCss";
      style.textContent = mod.ONBOARDING_CSS;
      this.shadowRoot.appendChild(style);
    }
    if (!ideasList.isConnected) return;
    if (kind === "welcome") {
      if (!ideasList.querySelector(".empty-state")) return;
      ideasList.innerHTML = mod.welcomeHtml(t);
    } else {
      if (ideasList.querySelector(".bs-sample-bar")) return;
      const count = (attributes.ideas || []).filter(mod.isSample).length;
      ideasList.insertAdjacentHTML("afterbegin", mod.sampleBarHtml(t, count));
    }
    ideasList.querySelectorAll("[data-onboarding]").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const action = btn.getAttribute("data-onboarding");
        if (action === "tour") {
          mod.startTour(this.shadowRoot, this.shadowRoot.querySelector("ha-card"), t);
          return;
        }
        btn.disabled = true;
        try {
          if (action === "samples") {
            await mod.addSamples(this._hass, t, attributes.categories || []);
            this._notify(t("Beispiele angelegt. Mit „Kurze Tour“ zeigt dir die Karte, wie es geht."));
          } else {
            const ideas = [...(attributes.ideas || []), ...(attributes.completed_ideas || [])];
            const removed = await mod.removeSamples(this._hass, ideas);
            this._notify(t("{count} Beispiele entfernt.", { count: removed }));
          }
        } catch (err) {
          this._notify((err && err.message) || t("Das hat nicht geklappt."));
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  _notify(message) {
    this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true }));
  }

  _showChoreProject(idea) {
    if (!this._hass || !idea || !this._choreops) return;
    const sensor = this._getSensorEntity();
    const ideas = (sensor && sensor.attributes.ideas) || [];
    const done = (count) => this._notify(t("🏅 {count} Aufgaben an ChoreOps übergeben", { count }));
    this._openDialog(t("🏅 Projekt an ChoreOps übergeben"), (body) => renderChoreProject(body, { hass: this._hass, idea, ideas, users: this._choreops.users, points: this._choreops.points, close: () => this._closeDialog(), done, prefix: "action-dialog" }));
  }

  _showChoreReward(idea) {
    if (!this._hass || !idea || !this._choreops) return;
    const done = (name, cost) => this._notify(t("🎁 „{name}“ ist jetzt eine Belohnung für {cost} Punkte", { name, cost }));
    this._openDialog(t("🎁 Als ChoreOps-Belohnung anlegen"), (body) => renderChoreReward(body, { hass: this._hass, idea, users: this._choreops.users, points: this._choreops.points, close: () => this._closeDialog(), done, prefix: "action-dialog" }));
  }

  async _react(id, reaction) {
    try {
      await this._hass.callService("brainstorm", "react", { id, reaction });
    } catch (err) {
      console.error("[Brainstorm] Reaction failed:", err);
      window.alert((err && err.message) || t("Das ging nicht."));
    }
  }

  async _vote(id, delta) {
    try {
      await this._hass.callService("brainstorm", "vote", { id, delta });
    } catch (err) {
      console.error("[Brainstorm] Vote failed:", err);
      window.alert((err && err.message) || t("Das ging nicht."));
    }
  }

  _openContextMenu(item, prevTopLevelItem, nextItem, prevItem, activeIdeas) {
    if (this._selectionMode) return;
    const backdrop = this.shadowRoot.getElementById("appleContextMenu");
    const titleEl = this.shadowRoot.getElementById("appleMenuTitle");
    const actionsEl = this.shadowRoot.getElementById("appleMenuActions");
    if (!backdrop || !titleEl || !actionsEl) return;

    titleEl.textContent = item.text;
    actionsEl.innerHTML = "";

    const isSub = item.isSubtask === true;
    let actionsHtml = "";

    // Subtask Action: Indent under previous item or outdent to main task
    if (isSub) {
      actionsHtml += `
        <button class="apple-menu-btn action-indent" data-act="outdent" data-lvl="normal">
          <span class="btn-icon">↰</span>
          <div class="btn-content">
            <span>${t("Ausrücken")}</span>
            <span class="btn-sublabel">${t("Wieder zur Hauptaufgabe machen")}</span>
          </div>
        </button>
      `;
    } else if (prevTopLevelItem) {
      const prevTitle = prevTopLevelItem.text.length > 30 ? prevTopLevelItem.text.slice(0, 30) + "..." : prevTopLevelItem.text;
      actionsHtml += `
        <button class="apple-menu-btn action-indent" data-act="indent" data-lvl="normal" data-target="${this._escapeHtml(prevTopLevelItem.id)}">
          <span class="btn-icon">↳</span>
          <div class="btn-content">
            <span>${t("Unteraufgabe einrücken")}</span>
            <span class="btn-sublabel">Unter: „${this._escapeHtml(prevTitle)}“</span>
          </div>
        </button>
      `;
    }

    // Move Up / Move Down
    if (prevItem) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="move-up">
          <span class="btn-icon">⬆️</span>
          <div class="btn-content"><span>${t("Nach oben verschieben")}</span></div>
        </button>
      `;
    }
    if (nextItem) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="move-down">
          <span class="btn-icon">⬇️</span>
          <div class="btn-content"><span>${t("Nach unten verschieben")}</span></div>
        </button>
      `;
    }

    actionsHtml += `<div class="apple-menu-separator"></div>`;

    // Share
    if (item.access === "owner") {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="share" data-lvl="normal">
          <span class="btn-icon">👥</span>
          <div class="btn-content"><span>${t("Freigeben")}</span></div>
        </button>
      `;
    }

    // Picked for today, or taken out again
    if (item.status !== "completed") {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="my-day">
          <span class="btn-icon">${item.my_day ? "🌑" : "☀️"}</span>
          <div class="btn-content"><span>${item.my_day ? t("Aus „Mein Tag“ nehmen") : t("Für heute vornehmen")}</span></div>
        </button>
      `;
    }

    // Keep it with its subtasks to create again and again
    actionsHtml += `
      <button class="apple-menu-btn" data-act="save-template" data-lvl="normal">
        <span class="btn-icon">📋</span>
        <div class="btn-content"><span>${t("📋 Als Vorlage speichern").replace("📋 ", "")}</span></div>
      </button>
    `;

    // Put off until a later day, or bring back now
    if (item.status !== "completed") {
      actionsHtml += item.snoozed_until ? `
        <button class="apple-menu-btn" data-act="snooze-clear">
          <span class="btn-icon">⏰</span>
          <div class="btn-content"><span>${t("Zurückholen")}</span></div>
        </button>` : SNOOZE_CHOICES.map((choice) => `
        <button class="apple-menu-btn" data-act="snooze-${choice}">
          <span class="btn-icon">💤</span>
          <div class="btn-content"><span>${t("Zurückstellen: {when}", { when: snoozeLabel(choice) })}</span></div>
        </button>`).join("") + `
        <button class="apple-menu-btn" data-act="snooze-custom">
          <span class="btn-icon">💤</span>
          <div class="btn-content"><span>${t("Zurückstellen: Tag wählen")}</span></div>
        </button>`;
    }

    // Someone is working on it, often a coding AI
    actionsHtml += `
      <button class="apple-menu-btn" data-act="in-progress" data-lvl="pro">
        <span class="btn-icon">🔧</span>
        <div class="btn-content"><span>${item.in_progress ? t("Markierung „In Arbeit“ entfernen") : t("Als „In Arbeit“ markieren")}</span></div>
      </button>
    `;

    // Stopwatch for the time spent on it
    if (item.status !== "completed" || item.timer) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="track-time" data-lvl="normal">
          <span class="btn-icon">${item.timer ? "⏹️" : "⏱️"}</span>
          <div class="btn-content"><span>${item.timer ? t("Stoppuhr anhalten") : t("Stoppuhr starten")}</span></div>
        </button>
      `;
    }

    // Reminder
    actionsHtml += `
      <button class="apple-menu-btn" data-act="due-evening">
        <span class="btn-icon">⏰</span>
        <div class="btn-content"><span>${t("Erinnern: heute Abend")}</span></div>
      </button>
      <button class="apple-menu-btn" data-act="due-morning">
        <span class="btn-icon">⏰</span>
        <div class="btn-content"><span>${t("Erinnern: morgen früh")}</span></div>
      </button>
      <button class="apple-menu-btn" data-act="due-week">
        <span class="btn-icon">⏰</span>
        <div class="btn-content"><span>${t("Erinnern: nächste Woche")}</span></div>
      </button>
      <button class="apple-menu-btn" data-act="due-custom">
        <span class="btn-icon">📅</span>
        <div class="btn-content"><span>${t("Erinnern: Zeitpunkt wählen")}</span></div>
      </button>
      ${item.due ? `
      <button class="apple-menu-btn" data-act="due-clear">
        <span class="btn-icon">🔕</span>
        <div class="btn-content"><span>${t("Erinnerung entfernen")}</span></div>
      </button>` : ""}
      <div class="apple-menu-separator"></div>
    `;

    // Bring: tell the others on the list
    const bringParent = isSub && item.parentTask && item.parentTask.bring_list;
    if (item.bring_list) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="bring" data-lvl="normal">
          <span class="btn-icon">🛒</span>
          <div class="btn-content"><span>${t("Bring-Nachricht senden")}</span></div>
        </button>
      `;
    } else if (bringParent) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="bring-urgent" data-lvl="normal">
          <span class="btn-icon">❗</span>
          <div class="btn-content">
            <span>${t("Dringend in Bring melden")}</span>
            <span class="btn-sublabel">${t("Alle auf der Liste bekommen eine Nachricht")}</span>
          </div>
        </button>
      `;
    }

    // A new subtask right under a main task
    if (!isSub) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="branch" data-lvl="normal">
          <span class="btn-icon">🌿</span>
          <div class="btn-content"><span>${t("Unteridee anlegen")}</span></div>
        </button>
      `;
    }

    // The AI suggests subtasks for a main task
    if (this._aiSubtasks && !isSub) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="suggest" data-lvl="normal">
          <span class="btn-icon">✨</span>
          <div class="btn-content"><span>${t("Unteraufgaben von der KI vorschlagen lassen")}</span></div>
        </button>
        <button class="apple-menu-btn" data-act="plan" data-lvl="normal">
          <span class="btn-icon">📅</span>
          <div class="btn-content"><span>${t("Plan erstellen")}</span></div>
        </button>
      `;
    }

    // Something to buy: the note or its subtasks as items on a Bring list
    if (canSendToBring(item, this._bring)) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="bring-send" data-lvl="normal">
          <span class="btn-icon">🛒</span>
          <div class="btn-content"><span>${t("An Bring! senden")}</span></div>
        </button>
      `;
    }

    // A task for the children, with points in ChoreOps
    if (canHandOver(item, this._choreops)) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="choreops" data-lvl="normal">
          <span class="btn-icon">🏅</span>
          <div class="btn-content"><span>${t("An ChoreOps übergeben")}</span></div>
        </button>
      `;
    }
    const allIdeas = (this._getSensorEntity() && this._getSensorEntity().attributes.ideas) || [];
    if (canHandOverProject(item, allIdeas, this._choreops)) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="choreops-project" data-lvl="normal">
          <span class="btn-icon">🏅</span>
          <div class="btn-content"><span>${t("Projekt an ChoreOps übergeben")}</span></div>
        </button>
      `;
    }
    // A wish, for example the winner of a vote, becomes a reward
    if (canMakeReward(item, this._choreops)) {
      actionsHtml += `
        <button class="apple-menu-btn" data-act="choreops-reward" data-lvl="normal">
          <span class="btn-icon">🎁</span>
          <div class="btn-content"><span>${t("Als ChoreOps-Belohnung anlegen")}</span></div>
        </button>
      `;
    }

    // Comments
    actionsHtml += `
      <button class="apple-menu-btn" data-act="comments" data-lvl="normal">
        <span class="btn-icon">💬</span>
        <div class="btn-content"><span>${t("Kommentare")}${item.comment_count ? ` (${item.comment_count})` : ""}</span></div>
      </button>
    `;

    const linked = ((this._sessionLinks || {})[item.category] || [])[0];
    if (item.status !== "completed") {
      this._refreshSessionLinks();
      actionsHtml += `
        <button class="apple-menu-btn${linked ? "" : " is-off"}" data-act="session-send" data-lvl="normal"${linked ? "" : " disabled"}>
          <span class="btn-icon">🤖</span>
          <div class="btn-content">
            <span>${t("An Session senden")}</span>
            <span class="btn-sublabel">${linked ? this._escapeHtml(linked.name) : t("Keine Session verknüpft")}</span>
          </div>
        </button>
      `;
    }

    // Edit
    actionsHtml += `
      <button class="apple-menu-btn" data-act="edit">
        <span class="btn-icon">✏️</span>
        <div class="btn-content"><span>${t("Notiz bearbeiten")}</span></div>
      </button>
    `;

    // Delete
    actionsHtml += `
      <button class="apple-menu-btn action-danger" data-act="delete">
        <span class="btn-icon">🗑️</span>
        <div class="btn-content"><span>${t("Notiz löschen")}</span></div>
      </button>
    `;

    actionsEl.innerHTML = `<div class="apple-menu-reactions">${reactionBadges(item, this._currentUserId(), true)}</div>${actionsHtml}`;
    actionsEl.querySelectorAll("[data-react]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        this._closeContextMenu();
        this._react(item.id, btn.getAttribute("data-react"));
      });
    });

    // Attach listeners
    actionsEl.querySelectorAll(".apple-menu-btn").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        this._closeContextMenu();
        const act = btn.getAttribute("data-act");

        if (act === "share") {
          this._showShareDialog([item.id], null, item.shares || {});
          return;
        }

        if (act === "comments") {
          this._showComments(item);
          return;
        }

        if (act === "choreops") {
          this._showChoreHandover(item);
          return;
        }

        if (act === "choreops-project") {
          this._showChoreProject(item);
          return;
        }

        if (act === "choreops-reward") {
          this._showChoreReward(item);
          return;
        }

        if (act === "bring-send") {
          this._showBringSend(item);
          return;
        }

        if (act === "my-day") {
          try {
            await this._hass.callService("brainstorm", "update_idea", { id: item.id, my_day: item.my_day ? null : "day" });
          } catch (err) {
            console.error("Failed to change My day", err);
          }
          return;
        }

        if (act === "track-time") {
          try {
            await this._hass.callService("brainstorm", "track_time", { id: item.id, action: item.timer ? "stop" : "start" });
          } catch (err) {
            console.error("Failed to switch the stopwatch", err);
            this._notify((err && err.message) || t("Das hat nicht geklappt."));
          }
          return;
        }

        if (act === "in-progress") {
          try {
            await this._hass.callService("brainstorm", "update_idea", { id: item.id, in_progress: !item.in_progress });
          } catch (err) {
            console.error("Failed to change the in progress mark", err);
          }
          return;
        }

        if (act === "suggest" || act === "plan") {
          this._showSubtaskSuggestions(item, act === "plan");
          return;
        }

        if (act === "bring") {
          this._openBringMenu(item);
          return;
        }

        if (act === "session-send") {
          const session = linked;
          if (!session) return;
          try {
            await sendToSession(this._hass, this._ideasById?.[item.id] || item, session);
            this._notify(t("Gesendet an die Session „{name}“.", { name: session.name }));
          } catch (err) {
            console.error("Failed to send the entry to the session", err);
            this._notify((err && err.message) || t("Das hat nicht geklappt."));
          }
          return;
        }

        if (act === "bring-urgent") {
          this._sendBringMessage(item, "urgent_message");
          return;
        }

        if (act === "branch") {
          this._showAddSubtaskDialog(item);
          return;
        }

        if (act === "save-template") {
          await saveAsTemplate(this._hass, item, (message) => this._notify(message));
          return;
        }

        if (act && act.startsWith("snooze-")) {
          await this._setItemSnooze(item, act.slice(7));
          return;
        }

        if (act && act.startsWith("due-")) {
          await this._setItemDue(item.id, act);
          return;
        }

        if (act === "outdent") {
          try {
            await this._hass.callService("brainstorm", "update_idea", {
              id: item.id,
              parent_id: "",
            });
          } catch (err) {
            console.error("Failed to outdent", err);
          }
        } else if (act === "indent") {
          const targetId = btn.getAttribute("data-target");
          try {
            await this._hass.callService("brainstorm", "update_idea", {
              id: item.id,
              parent_id: targetId,
            });
          } catch (err) {
            console.error("Failed to indent", err);
          }
        } else if (act === "move-up" && prevItem) {
          await this._swapIdeasOrder(item.id, prevItem.id);
        } else if (act === "move-down" && nextItem) {
          await this._swapIdeasOrder(item.id, nextItem.id);
        } else if (act === "edit") {
          this._editIdea(item.id, item.text, item.category, item.priority, item.parent_id);
        } else if (act === "delete") {
          await this._deleteIdea(item.id);
        }
      });
    });

    backdrop.style.display = "flex";
  }

  _closeContextMenu() {
    const backdrop = this.shadowRoot.getElementById("appleContextMenu");
    if (backdrop) backdrop.style.display = "none";
  }

  async _swapIdeasOrder(idA, idB) {
    const sensor = this._getSensorEntity();
    if (!sensor || !this._hass) return;
    const activeIdeas = (sensor.attributes && sensor.attributes.ideas) || [];
    const ids = activeIdeas.filter((idea) => idea.access !== "view").map((idea) => idea.id);
    const idxA = ids.indexOf(idA);
    const idxB = ids.indexOf(idB);
    if (idxA === -1 || idxB === -1) return;

    ids[idxA] = idB;
    ids[idxB] = idA;

    try {
      await this._hass.callService("brainstorm", "reorder_ideas", {
        idea_ids: ids,
      });
    } catch (err) {
      console.error("Failed to swap ideas order", err);
    }
  }

  async _dropIdea(draggedId, targetId, mode) {
    if (!draggedId || !targetId || draggedId === targetId) return;
    try {
      if (mode === "subtask") {
        await this._hass.callService("brainstorm", "update_idea", { id: draggedId, parent_id: targetId });
        return;
      }

      // Reorder against the sensor order, which also includes tasks outside the
      // current column, search results and collapsed parent.
      const ideas = this._getSensorEntity()?.attributes?.ideas || [];
      const ids = ideas.filter((idea) => idea.access !== "view").map((idea) => idea.id);
      if (!ids.includes(draggedId) || !ids.includes(targetId)) return;
      ids.splice(ids.indexOf(draggedId), 1);
      ids.splice(ids.indexOf(targetId) + (mode === "below" ? 1 : 0), 0, draggedId);
      await this._hass.callService("brainstorm", "reorder_ideas", { idea_ids: ids });
    } catch (err) {
      console.error("Failed to drop idea", err);
    }
  }

  _renderLogoSvg(uniqueId = "card") {
    return `
      <svg viewBox="136 58 240 261" class="brand-logo" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="bsCyan_${uniqueId}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#00f5ff"/>
            <stop offset="100%" stop-color="#0284c7"/>
          </linearGradient>
          <linearGradient id="bsPurple_${uniqueId}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#ff2a8d"/>
            <stop offset="50%" stop-color="#a855f7"/>
            <stop offset="100%" stop-color="#6366f1"/>
          </linearGradient>
          <linearGradient id="bsAmber_${uniqueId}" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#fef08a"/>
            <stop offset="50%" stop-color="#fbbf24"/>
            <stop offset="100%" stop-color="#f97316"/>
          </linearGradient>
          <linearGradient id="bsMetal_${uniqueId}" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#64748b"/>
            <stop offset="50%" stop-color="#cbd5e1"/>
            <stop offset="100%" stop-color="#475569"/>
          </linearGradient>
          <filter id="bsGlow_${uniqueId}" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="3" result="blur"/>
            <feMerge>
              <feMergeNode in="blur"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
        </defs>
        <!-- Soft Ambient Light Halo (Transparent Background) -->
        <circle cx="256" cy="178" r="85" fill="#00f5ff" opacity="0.16" filter="url(#bsGlow_${uniqueId})"/>
        <!-- Outer Bulb Glass Contour (Fuller, bolder, fills 100% of space) -->
        <path d="M 144 178 C 144 116, 194 66, 256 66 C 318 66, 368 116, 368 178 C 368 222, 326 248, 306 272 L 206 272 C 186 248, 144 222, 144 178 Z" fill="none" stroke="url(#bsCyan_${uniqueId})" stroke-width="12" stroke-linejoin="round" opacity="0.95"/>
        <!-- Glass Highlight Reflection -->
        <path d="M 166 150 C 166 112, 196 86, 238 78" fill="none" stroke="#ffffff" stroke-width="6" stroke-linecap="round" opacity="0.8"/>
        <!-- Digital Circuit Brain Synapses (Left Hemisphere) -->
        <g filter="url(#bsGlow_${uniqueId})">
          <path d="M 240 110 C 206 106, 180 134, 182 165 C 183 186, 202 192, 206 208 C 210 224, 196 236, 206 254 C 214 266, 228 268, 238 270" fill="none" stroke="url(#bsCyan_${uniqueId})" stroke-width="11" stroke-linecap="round"/>
          <path d="M 195 170 Q 220 178 238 178" fill="none" stroke="url(#bsCyan_${uniqueId})" stroke-width="7" stroke-linecap="round"/>
          <path d="M 206 215 Q 225 218 238 224" fill="none" stroke="url(#bsCyan_${uniqueId})" stroke-width="7" stroke-linecap="round"/>
          <circle cx="182" cy="165" r="6" fill="#00f5ff"/>
          <circle cx="206" cy="208" r="6" fill="#00f5ff"/>
          <circle cx="206" cy="254" r="6" fill="#00f5ff"/>
        </g>
        <!-- Creative Folds Brain (Right Hemisphere) -->
        <g filter="url(#bsGlow_${uniqueId})">
          <path d="M 272 110 C 306 106, 332 134, 330 165 C 329 186, 310 192, 306 208 C 302 224, 316 236, 306 254 C 298 266, 284 268, 274 270" fill="none" stroke="url(#bsPurple_${uniqueId})" stroke-width="11" stroke-linecap="round"/>
          <path d="M 317 170 Q 292 178 274 178" fill="none" stroke="url(#bsPurple_${uniqueId})" stroke-width="7" stroke-linecap="round"/>
          <path d="M 306 215 Q 287 218 274 224" fill="none" stroke="url(#bsPurple_${uniqueId})" stroke-width="7" stroke-linecap="round"/>
          <circle cx="330" cy="165" r="6" fill="#ff2a8d"/>
          <circle cx="306" cy="208" r="6" fill="#ff2a8d"/>
          <circle cx="306" cy="254" r="6" fill="#ff2a8d"/>
        </g>
        <!-- Central Idea Lightning Bolt / Spark -->
        <g filter="url(#bsGlow_${uniqueId})">
          <path d="M 258 100 L 244 158 L 268 158 L 246 226 L 274 168 L 252 168 Z" fill="url(#bsAmber_${uniqueId})"/>
        </g>
        <circle cx="256" cy="162" r="8" fill="#ffffff"/>
        <!-- Compact Metallic Base Fitting -->
        <rect x="202" y="275" width="108" height="13" rx="6.5" fill="url(#bsMetal_${uniqueId})" stroke="rgba(0,0,0,0.18)" stroke-width="1.5"/>
        <rect x="212" y="290" width="88" height="12" rx="6" fill="url(#bsMetal_${uniqueId})" stroke="rgba(0,0,0,0.18)" stroke-width="1.5"/>
        <path d="M 230 304 C 230 304, 238 316, 256 316 C 274 316, 282 304, 282 304 Z" fill="#334155"/>
        <circle cx="256" cy="310" r="4" fill="#00f5ff"/>
      </svg>
    `;
  }

  _initDom() {
    if (!this._hass || !this._config) return;
    this._initialized = true;

    this.shadowRoot.innerHTML = `
      <style>
        ${LEVEL_CSS}
        ${SOCIAL_CSS}
        ${BRING_SEND_CSS}
        * {
          box-sizing: border-box;
        }
        :host {
          display: block;
          container-type: inline-size;
          container-name: brainstorm-card;
          width: 100%;
          box-sizing: border-box;
          font-family: var(--ha-font-family, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
        }
        ha-card {
          display: block;
          container-type: inline-size;
          container-name: brainstorm-ha-card;
          width: 100%;
          padding: 20px;
          border-radius: var(--ha-card-border-radius, 16px);
          background: var(--ha-card-background, var(--card-background-color, #ffffff));
          box-shadow: var(--ha-card-box-shadow, 0 4px 20px rgba(0,0,0,0.06));
          border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, rgba(0,0,0,0.08)));
          color: var(--primary-text-color, #212121);
          box-sizing: border-box;
          overflow: hidden;
        }
        .header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          flex-wrap: wrap;
          margin-bottom: 12px;
        }
        .header-main {
          display: flex;
          align-items: center;
          gap: 10px;
          min-width: 0;
          flex: 1 1 auto;
        }
        .logo-wrap {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 36px;
          height: 36px;
          border-radius: 10px;
          overflow: hidden;
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, var(--card-background-color, #ffffff));
          border: 1px solid color-mix(in srgb, var(--primary-color, #03a9f4) 25%, var(--divider-color, rgba(127, 127, 127, 0.15)));
          box-shadow: 0 2px 8px color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent);
          padding: 1px;
          box-sizing: border-box;
          flex-shrink: 0;
          transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .logo-wrap:hover {
          transform: scale(1.06);
          border-color: var(--primary-color, #03a9f4);
          box-shadow: 0 4px 12px color-mix(in srgb, var(--primary-color, #03a9f4) 30%, transparent);
        }
        .brand-logo {
          width: 100%;
          height: 100%;
          object-fit: contain;
          display: block;
        }
        .header-titles {
          display: flex;
          align-items: center;
          gap: 8px;
          min-width: 0;
          flex-wrap: wrap;
        }
        .card-title {
          font-size: 1.4rem;
          font-weight: 700;
          color: var(--primary-text-color, #212121);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          line-height: 1.25;
        }
        .badge {
          color: var(--secondary-text-color);
          font-size: 0.8rem;
          font-weight: 600;
          white-space: nowrap;
          line-height: 1.35;
          flex-shrink: 0;
        }
        .last-alexa-wrap {
          display: inline-flex;
          align-items: center;
        }
        .last-alexa-badge {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 14%, var(--card-background-color, #1e1e24));
          border: 1px solid color-mix(in srgb, var(--primary-color, #03a9f4) 28%, var(--divider-color, rgba(127, 127, 127, 0.2)));
          border-radius: 10px;
          padding: 2px 7px;
          font-family: inherit;
          font-size: 0.72rem;
          font-weight: 500;
          color: var(--primary-text-color, #ffffff);
          cursor: pointer;
          user-select: none;
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
          max-width: 220px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          line-height: 1.35;
          flex-shrink: 0;
        }
        .last-alexa-badge:hover {
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 22%, var(--card-background-color, #1e1e24));
          border-color: var(--primary-color, #03a9f4);
          transform: translateY(-1px);
          box-shadow: 0 2px 6px color-mix(in srgb, var(--primary-color, #03a9f4) 25%, transparent);
        }
        .alexa-badge-icon {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          color: var(--primary-color, #03a9f4);
          flex-shrink: 0;
        }
        .alexa-badge-icon svg {
          display: block;
        }
        .alexa-badge-name {
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .header-actions {
          display: flex;
          align-items: center;
          gap: 8px;
          flex-shrink: 0;
        }
        .color-mode-btn {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.15)));
          color: var(--primary-text-color, #212121);
          border-radius: 50%;
          width: 32px;
          height: 32px;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          font-size: 0.95rem;
          box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
          padding: 0;
          line-height: 1;
        }
        .color-mode-btn:hover {
          background: var(--primary-color, #03a9f4);
          color: var(--text-primary-color, #ffffff);
          border-color: var(--primary-color, #03a9f4);
          transform: scale(1.08);
        }
        .color-mode-btn:active {
          transform: scale(0.94);
        }
        .view-toggle-btn {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.15)));
          color: var(--primary-text-color, #212121);
          font-size: 0.76rem;
          font-weight: 600;
          padding: 6px 12px;
          border-radius: 12px;
          cursor: pointer;
          display: flex;
          align-items: center;
          gap: 5px;
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
          white-space: nowrap;
          line-height: 1;
        }
        .view-toggle-btn:hover {
          background: var(--primary-color, #03a9f4);
          color: var(--text-primary-color, #ffffff);
          border-color: var(--primary-color, #03a9f4);
        }
        .view-toggle-btn:active {
          transform: scale(0.96);
        }
        /* Mindmap Modal Layer (3/4 Screen Popup) */
        .mindmap-modal-backdrop {
          position: fixed;
          top: 0;
          left: 0;
          width: 100vw;
          height: 100vh;
          height: 100dvh;
          background: rgba(0, 0, 0, 0.65);
          backdrop-filter: blur(8px);
          -webkit-backdrop-filter: blur(8px);
          z-index: 99999;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 24px;
          box-sizing: border-box;
          animation: modalFadeIn 0.2s ease-out;
        }
        @keyframes modalFadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        .mindmap-modal-content {
          position: relative;
          width: 75vw;
          height: 75vh;
          height: 75dvh;
          min-width: 320px;
          max-width: 1400px;
          background: var(--ha-card-background, var(--card-background-color, #ffffff));
          border-radius: var(--ha-card-border-radius, 20px);
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.15)));
          box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
          overflow: hidden;
          display: flex;
          flex-direction: column;
          animation: modalScaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        }
        @keyframes modalScaleIn {
          from { transform: scale(0.95); opacity: 0; }
          to { transform: scale(1); opacity: 1; }
        }
        .mindmap-modal-close {
          position: absolute;
          top: 14px;
          right: 14px;
          z-index: 100;
          width: 36px;
          height: 36px;
          border-radius: 50%;
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.15)));
          background: var(--ha-card-background, var(--card-background-color, #ffffff));
          color: var(--primary-text-color, #212121);
          font-size: 1.1rem;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
          transition: all 0.2s ease;
        }
        .mindmap-modal-close:hover {
          background: var(--error-color, #db4437);
          color: #ffffff;
          border-color: var(--error-color, #db4437);
          transform: scale(1.08);
        }
        /* Action Dialog Modal (Mushroom / Minimalist UI) */
        .action-dialog-backdrop {
          position: fixed;
          top: 0;
          left: 0;
          width: 100vw;
          height: 100vh;
          height: 100dvh;
          background: rgba(0, 0, 0, 0.55);
          backdrop-filter: blur(6px);
          -webkit-backdrop-filter: blur(6px);
          z-index: 999999;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 16px;
          box-sizing: border-box;
          animation: modalFadeIn 0.18s ease-out;
        }
        .action-dialog-box {
          background: var(--ha-card-background, var(--card-background-color, #ffffff));
          color: var(--primary-text-color, #212121);
          width: 100%;
          max-width: 440px;
          border-radius: 20px;
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.2)));
          box-shadow: 0 16px 40px rgba(0, 0, 0, 0.28);
          overflow: hidden;
          display: flex;
          flex-direction: column;
          animation: modalScaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .action-dialog-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 14px 18px;
          border-bottom: 1px solid var(--divider-color, rgba(127, 127, 127, 0.15));
        }
        .action-dialog-title {
          font-size: 1rem;
          font-weight: 700;
          color: var(--primary-text-color, #212121);
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .action-dialog-close {
          width: 28px;
          height: 28px;
          border-radius: 50%;
          border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.2));
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
          color: var(--secondary-text-color, #64748b);
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 14px;
          transition: all 0.15s ease;
        }
        .action-dialog-close:hover {
          color: var(--primary-text-color, #212121);
          background: var(--divider-color, rgba(127, 127, 127, 0.2));
        }
        .action-dialog-body {
          padding: 18px;
          display: flex;
          flex-direction: column;
          gap: 14px;
          max-height: 70vh;
          overflow-y: auto;
          overscroll-behavior: contain;
          box-sizing: border-box;
        }
        .action-dialog-body > * {
          flex-shrink: 0;
        }
        .action-dialog-note-preview {
          font-size: 0.82rem;
          color: var(--secondary-text-color, #64748b);
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.07));
          padding: 8px 12px;
          border-radius: 10px;
          border-left: 3px solid var(--primary-color, #03a9f4);
          line-height: 1.35;
          max-height: 60px;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .action-dialog-label {
          font-size: 0.75rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.6px;
          color: var(--secondary-text-color, #64748b);
        }
        .action-dialog-categories-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(95px, 1fr));
          gap: 6px;
        }
        .action-dialog-echo-details[open] .action-dialog-echo-summary {
          margin-bottom: 10px;
        }
        .action-dialog-echo-summary {
          display: flex;
          align-items: center;
          gap: 8px;
          min-height: 44px;
          cursor: pointer;
          list-style: none;
        }
        .action-dialog-echo-summary::-webkit-details-marker {
          display: none;
        }
        .action-dialog-echo-summary::after {
          content: "▾";
          margin-left: auto;
          color: var(--secondary-text-color, #64748b);
          transition: transform 0.15s ease;
        }
        .action-dialog-echo-details[open] .action-dialog-echo-summary::after {
          transform: rotate(180deg);
        }
        .action-dialog-echo-chosen {
          min-width: 0;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          font-size: 0.85rem;
          color: var(--primary-text-color, #212121);
        }
        .action-dialog-echo-details .action-dialog-hint {
          margin-top: 6px;
        }
        .action-dialog-echo-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
          gap: 6px;
        }
        .action-dialog-due-row {
          display: grid;
          grid-template-columns: minmax(0, 1fr) minmax(0, 7rem) 44px;
          gap: 8px;
          align-items: center;
        }
        .action-dialog-due-row input::-webkit-date-and-time-value {
          text-align: left;
        }
        .action-dialog-btn.action-dialog-due-clear {
          width: 44px;
          height: 44px;
          padding: 0;
        }
        .action-dialog-hint {
          margin-top: -8px;
          font-size: 0.78rem;
          color: var(--secondary-text-color, #64748b);
        }
        .action-dialog-cat-chip {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 9px 12px;
          border-radius: 14px;
          border: 1.5px solid var(--divider-color, rgba(127, 127, 127, 0.18));
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.05));
          color: var(--primary-text-color, #212121);
          font-size: 0.85rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.15s ease;
          text-align: left;
        }
        .action-dialog-cat-chip:hover {
          border-color: var(--chip-color, var(--primary-color, #03a9f4));
          background: color-mix(in srgb, var(--chip-color, var(--primary-color, #03a9f4)) 12%, transparent);
          transform: translateY(-1px);
        }
        .action-dialog-cat-chip.selected {
          border-color: var(--chip-color, var(--primary-color, #03a9f4));
          background: color-mix(in srgb, var(--chip-color, var(--primary-color, #03a9f4)) 18%, transparent);
          font-weight: 700;
        }
        .action-dialog-cat-dot {
          width: 10px;
          height: 10px;
          border-radius: 50%;
          background: var(--chip-color, var(--primary-color, #03a9f4));
          flex-shrink: 0;
        }
        .action-dialog-cat-name {
          flex: 1;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .action-dialog-cat-count {
          font-size: 0.72rem;
          opacity: 0.65;
          font-weight: 600;
        }
        .action-dialog-prio-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(75px, 1fr));
          gap: 6px;
          margin-bottom: 14px;
        }
        .action-dialog-prio-chip {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 4px;
          padding: 8px 6px;
          border-radius: 10px;
          font-size: 0.82rem;
          font-weight: 600;
          cursor: pointer;
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.2)));
          background: var(--card-background-color, var(--ha-card-background, #ffffff));
          color: var(--primary-text-color, #222);
          transition: all 0.15s ease;
          user-select: none;
        }
        .action-dialog-prio-chip:hover {
          border-color: var(--chip-prio-color, var(--primary-color, #03a9f4));
          background: color-mix(in srgb, var(--chip-prio-color, var(--primary-color, #03a9f4)) 10%, transparent);
        }
        .action-dialog-prio-chip.selected {
          border-color: var(--chip-prio-color, var(--primary-color, #03a9f4));
          background: color-mix(in srgb, var(--chip-prio-color, var(--primary-color, #03a9f4)) 18%, transparent);
          color: var(--chip-prio-color, var(--primary-color, #03a9f4));
          font-weight: 700;
          box-shadow: 0 0 0 1px var(--chip-prio-color, var(--primary-color, #03a9f4));
        }
        .action-dialog-new-cat-row {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-top: 4px;
          width: 100%;
        }
        .action-dialog-input {
          width: 100%;
          box-sizing: border-box;
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.2)));
          background: var(--card-background-color, var(--ha-card-background, #ffffff));
          color: var(--primary-text-color, #212121);
          padding: 10px 14px;
          border-radius: 12px;
          font-size: 0.92rem;
          font-family: inherit;
          outline: none;
          min-height: 42px;
          display: block;
        }
        input[type="date"].action-dialog-input,
        input[type="time"].action-dialog-input,
        select.action-dialog-input {
          flex-shrink: 0;
          height: 44px;
          min-height: 44px;
          padding-top: 0;
          padding-bottom: 0;
          line-height: normal;
        }
        .action-dialog-new-cat-row .action-dialog-input {
          flex: 1;
          width: auto;
        }
        .action-dialog-input:focus {
          border-color: var(--primary-color, #03a9f4);
          box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary-color, #03a9f4) 20%, transparent);
        }
        .action-dialog-textarea {
          width: 100%;
          box-sizing: border-box;
          min-height: 80px;
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.2)));
          background: var(--card-background-color, var(--ha-card-background, #ffffff));
          color: var(--primary-text-color, #212121);
          padding: 10px 12px;
          border-radius: 12px;
          font-size: 0.9rem;
          font-family: inherit;
          resize: vertical;
          outline: none;
          line-height: 1.4;
        }
        .action-dialog-textarea:focus {
          border-color: var(--primary-color, #03a9f4);
          box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary-color, #03a9f4) 20%, transparent);
        }
        .action-dialog-top-actions {
          position: sticky;
          top: -1px;
          z-index: 2;
          display: flex;
          justify-content: flex-end;
          margin: -4px 0 2px;
          padding: 4px 0;
          background: var(--card-background-color, var(--ha-card-background, #ffffff));
        }
        ${MIC_CSS}
        .action-dialog-footer {
          display: flex;
          align-items: center;
          justify-content: flex-end;
          gap: 8px;
          margin-top: 6px;
        }
        .action-dialog-btn {
          padding: 8px 16px;
          border-radius: 12px;
          font-size: 0.85rem;
          font-weight: 600;
          cursor: pointer;
          border: 1px solid transparent;
          transition: all 0.15s ease;
        }
        .action-dialog-btn-cancel {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
          color: var(--secondary-text-color, #64748b);
          border-color: var(--divider-color, rgba(127, 127, 127, 0.2));
        }
        .action-dialog-btn-cancel:hover {
          background: var(--divider-color, rgba(127, 127, 127, 0.2));
          color: var(--primary-text-color, #212121);
        }
        .action-dialog-btn-primary {
          background: var(--primary-color, #03a9f4);
          color: var(--text-primary-color, #ffffff);
        }
        .action-dialog-btn-primary:hover {
          filter: brightness(1.08);
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
        }
        .action-dialog-error {
          color: var(--error-color, #db4437);
          font-size: 0.8rem;
          margin-top: 6px;
          line-height: 1.3;
          font-weight: 500;
          display: flex;
          align-items: center;
          gap: 4px;
        }
        .action-dialog-input.input-error,
        .action-dialog-textarea.input-error {
          border-color: var(--error-color, #db4437) !important;
          box-shadow: 0 0 0 2px color-mix(in srgb, var(--error-color, #db4437) 25%, transparent) !important;
          animation: dialog-shake 0.3s cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
        }
        @keyframes dialog-shake {
          10%, 90% { transform: translate3d(-1px, 0, 0); }
          20%, 80% { transform: translate3d(2px, 0, 0); }
          30%, 50%, 70% { transform: translate3d(-3px, 0, 0); }
          40%, 60% { transform: translate3d(3px, 0, 0); }
        }
        /* Input & Category Section */
        .input-section {
          margin-bottom: 12px;
        }
        .quick-capture-card {
          background: color-mix(in srgb, var(--primary-color) 7%, var(--ha-card-background, var(--card-background-color)));
          border: 1px solid var(--ha-card-border-color, var(--divider-color));
          border-radius: 14px;
          padding: 6px 8px 6px 10px;
          display: flex;
          flex-direction: column;
          gap: 6px;
          box-sizing: border-box;
          transition: border-color 0.2s, box-shadow 0.2s;
        }
        .quick-capture-card:focus-within {
          border-color: var(--primary-color, #03a9f4);
          box-shadow: 0 0 0 2px var(--primary-color-alpha, rgba(3, 169, 244, 0.15));
        }
        .input-container {
          display: flex;
          align-items: center;
          gap: 8px;
          width: 100%;
          box-sizing: border-box;
        }
        input[type="text"] {
          flex: 1 1 0;
          min-width: 0;
          width: 0;
          border: none;
          background: transparent;
          font-size: 0.95rem;
          color: var(--primary-text-color, #212121);
          outline: none;
          padding: 6px 2px;
          box-sizing: border-box;
        }
        input[type="text"]::placeholder {
          color: var(--secondary-text-color, #757575);
          opacity: 0.85;
        }
        button.mic-btn {
          flex: 0 0 auto;
          display: inline-flex;
          align-items: center;
          gap: 5px;
          height: 36px;
          padding: 0 10px;
          border: 1px solid var(--primary-color);
          border-radius: 10px;
          background: var(--primary-color);
          color: var(--text-primary-color);
          font: inherit;
          font-size: 0.83rem;
          font-weight: 600;
          white-space: nowrap;
          cursor: pointer;
        }
        .mic-btn ha-icon,
        .send-btn ha-icon {
          --mdc-icon-size: 18px;
        }
        button.mic-btn.recording {
          background: var(--error-color);
          border-color: var(--error-color);
          animation: mic-pulse 1.2s ease-in-out infinite;
        }
        button.mic-btn.busy {
          opacity: 0.55;
          cursor: progress;
        }
        @keyframes mic-pulse {
          50% {
            opacity: 0.6;
          }
        }
        .mic-status {
          margin-top: 6px;
          font-size: 0.8rem;
          color: var(--secondary-text-color);
        }
        button.send-btn {
          flex: 0 0 auto;
          background: var(--ha-card-background, var(--card-background-color));
          color: var(--primary-color);
          border: 1px solid var(--divider-color);
          border-radius: 10px;
          padding: 0 14px;
          height: 36px;
          cursor: pointer;
          font-weight: 600;
          font-size: 0.86rem;
          display: inline-flex;
          align-items: center;
          gap: 5px;
          justify-content: center;
          white-space: nowrap;
          box-sizing: border-box;
          transition: opacity 0.2s, transform 0.1s;
        }
        button.send-btn:hover {
          opacity: 0.92;
        }
        button.send-btn:active {
          transform: scale(0.96);
        }
        .quick-meta-bar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 6px;
          padding-top: 4px;
          border-top: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.08)));
        }
        .speech-btn {
          flex: 0 0 auto;
          min-height: 32px;
          padding: 4px 10px;
          border-radius: 16px;
          border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.3));
          background: transparent;
          color: var(--primary-text-color);
          font: inherit;
          font-size: 0.85rem;
          cursor: pointer;
          white-space: nowrap;
        }
        .speech-btn:hover { border-color: var(--primary-color); color: var(--primary-color); }
        .quick-meta-left {
          display: flex;
          align-items: center;
          gap: 6px;
          flex-wrap: wrap;
          flex: 1 1 auto;
          min-width: 0;
        }
        .quick-select-wrap {
          display: inline-flex;
          align-items: center;
          background: var(--card-background-color, rgba(255, 255, 255, 0.6));
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.15)));
          border-radius: 8px;
          padding: 2px 6px;
          gap: 4px;
          transition: border-color 0.2s;
        }
        .quick-select-wrap:focus-within {
          border-color: var(--primary-color, #03a9f4);
        }
        .quick-select-icon {
          font-size: 0.82rem;
          line-height: 1;
        }
        select.cat-select {
          border: none;
          background: transparent;
          font-size: 0.82rem;
          font-weight: 500;
          color: var(--primary-text-color, #212121);
          outline: none;
          cursor: pointer;
          padding: 3px 2px;
          max-width: 170px;
          box-sizing: border-box;
        }
        select.prio-select {
          border: none;
          background: transparent;
          font-size: 0.82rem;
          font-weight: 500;
          color: var(--primary-text-color, #212121);
          outline: none;
          cursor: pointer;
          padding: 3px 2px;
          box-sizing: border-box;
        }
        /* Compact controls in narrow dashboard columns */
        @container brainstorm-card (max-width: 600px) {
          ha-card {
            padding: 10px 10px 12px 10px;
          }
          .header {
            gap: 8px;
            margin-bottom: 8px;
          }
          .card-title {
            font-size: 1rem;
          }
          .last-alexa-badge {
            font-size: 0.65rem;
            padding: 1px 6px;
            max-width: 140px;
          }
          .quick-capture-card {
            padding: 5px 7px;
            gap: 4px;
          }
          button.send-btn {
            padding: 0 8px;
            height: 32px;
            font-size: 0.8rem;
          }
          select.cat-select {
            max-width: 120px;
            font-size: 0.75rem;
          }
          select.prio-select {
            font-size: 0.75rem;
          }
          /* Optimized compact task rows for smartphones and narrow columns */
          .ideas-list {
            gap: 4px !important;
            max-height: clamp(300px, 60vh, 520px);
          }
          .idea-item {
            padding: 6px 8px !important;
            gap: 8px !important;
            border-radius: 7px !important;
            border-left-width: 3px !important;
          }
          .idea-content {
            min-width: 0;
          }
          .idea-text {
            font-size: 0.87rem !important;
            line-height: 1.25 !important;
          }
          .idea-meta {
            margin-top: 2px !important;
            gap: 4px !important;
            font-size: 0.68rem !important;
            flex-wrap: wrap;
          }
          .category-tag {
            padding: 1px 5px !important;
            font-size: 0.65rem !important;
            border-radius: 4px !important;
          }
          .prio-tag {
            padding: 1px 5px !important;
            font-size: 0.65rem !important;
            border-radius: 4px !important;
          }
          .check-btn {
            width: 20px !important;
            height: 20px !important;
            min-width: 20px !important;
            min-height: 20px !important;
            margin-top: 1px !important;
          }
          .drag-handle {
            opacity: 0.55 !important;
            padding: 2px !important;
            font-size: 1.05rem !important;
          }
          .item-actions {
            gap: 1px !important;
            margin-left: 2px !important;
          }
          .indent-btn,
          .branch-btn,
          .bring-btn,
          .suggest-btn,
          .edit-btn,
          .delete-btn {
            opacity: 0.75 !important;
            min-width: 26px !important;
            min-height: 26px !important;
            font-size: 0.85rem !important;
            padding: 2px !important;
          }
          .subtask-badge {
            display: none !important;
          }
        }
        @container brainstorm-card (max-width: 440px) {
          .card-title {
            font-size: 0.95rem;
          }
          .quick-select-wrap {
            min-width: 0;
          }
          .quick-select-icon {
            display: none;
          }
          select.cat-select {
            max-width: none;
            width: 100%;
            font-size: 0.75rem;
          }
          select.prio-select {
            font-size: 0.75rem;
          }
          .action-dialog-prio-grid {
            grid-template-columns: repeat(2, 1fr) !important;
            gap: 6px;
          }
        }
        @container brainstorm-card (max-width: 360px) {
          .mic-btn:not(.recording):not(.busy) .mic-label {
            display: none;
          }
          .idea-item {
            padding: 4px 6px !important;
            gap: 6px !important;
          }
          .idea-text {
            font-size: 0.82rem !important;
          }
          .idea-meta {
            font-size: 0.64rem !important;
          }
        }
        @media (hover: none) {
          .indent-btn,
          .edit-btn,
          .delete-btn {
            opacity: 0.75 !important;
          }
        }
        @media (max-width: 768px), (max-height: 600px) {
          .mindmap-modal-backdrop {
            padding: 0 !important;
          }
          .mindmap-modal-content {
            width: 100vw !important;
            height: 100vh !important;
            height: 100dvh !important;
            min-width: 0 !important;
            max-width: 100vw !important;
            border-radius: 0 !important;
            border: none !important;
          }
          .mindmap-modal-close {
            top: 10px !important;
            right: 10px !important;
            width: 34px !important;
            height: 34px !important;
          }
        }
        @media (max-width: 480px) {
          .action-dialog-backdrop {
            padding: 8px !important;
          }
          .action-dialog-box {
            max-width: 100% !important;
            border-radius: 16px !important;
            max-height: calc(100dvh - 16px) !important;
          }
          .action-dialog-header {
            padding: 12px 14px !important;
          }
          .action-dialog-body {
            padding: 12px 14px !important;
            gap: 10px !important;
            max-height: calc(80dvh - 60px) !important;
          }
          .action-dialog-prio-grid {
            grid-template-columns: repeat(2, 1fr) !important;
            gap: 6px !important;
          }
          .action-dialog-categories-grid {
            grid-template-columns: repeat(auto-fill, minmax(90px, 1fr)) !important;
            gap: 6px !important;
          }
          .action-dialog-input,
          .action-dialog-textarea {
            font-size: 16px !important;
          }
        }
        .category-nav {
          display: flex;
          align-items: flex-start;
          gap: 8px;
          border-bottom: 1px solid var(--divider-color);
          margin-bottom: 12px;
        }
        .category-nav[hidden] { display: none; }
        .category-tabs {
          display: flex;
          flex: 1;
          min-width: 0;
          gap: 12px;
          overflow-x: auto;
          scrollbar-width: thin;
          overscroll-behavior-x: contain;
        }
        .category-tab,
        .category-control {
          display: inline-flex;
          flex: none;
          align-items: center;
          justify-content: center;
          gap: 5px;
          min-height: 44px;
          padding: 0 8px;
          background: transparent;
          color: var(--secondary-text-color);
          font: inherit;
          font-size: 0.83rem;
          font-weight: 600;
          white-space: nowrap;
          cursor: pointer;
        }
        .category-tab {
          max-width: min(100%, 22rem);
          border: 0;
          border-bottom: 2px solid transparent;
        }
        .category-tab-label {
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .category-tab[aria-selected="true"] {
          border-bottom-color: var(--primary-color);
          color: var(--primary-color);
        }
        .category-tab:hover, .category-control:hover { color: var(--primary-color); }
        .category-tab:focus-visible,
        .category-control:focus-visible,
        [role="tabpanel"]:focus-visible {
          outline: 2px solid var(--primary-color);
          outline-offset: -2px;
        }
        .category-count {
          font-size: 0.75rem;
          font-variant-numeric: tabular-nums;
        }
        .category-controls {
          display: flex;
          flex: none;
          gap: 4px;
        }
        .category-control {
          border: 1px solid var(--divider-color);
          border-radius: 9px;
        }
        .category-controls .category-control {
          min-height: 36px;
          min-width: 36px;
          margin-top: 3px;
        }
        .category-tab ha-icon,
        .category-control ha-icon,
        .category-heading ha-icon {
          --mdc-icon-size: 16px;
          flex: none;
        }
        #foldCategoriesBtn { display: none; }
        .category-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(min(100%, max(210px, (100% - 24px) / 3)), 1fr));
          align-items: start;
          gap: 12px;
        }
        .category-list {
          min-width: 0;
          border: 1px solid var(--ha-card-border-color, var(--divider-color));
          border-radius: 12px;
          background: var(--ha-card-background, var(--card-background-color));
        }
        .category-heading {
          display: flex;
          align-items: center;
          gap: 8px;
          min-height: 42px;
          padding: 7px 10px;
          border-bottom: 1px solid var(--divider-color);
          border-radius: 11px 11px 0 0;
          background: color-mix(in srgb, var(--primary-color) 9%, var(--ha-card-background, var(--card-background-color)));
        }
        .category-heading ha-icon { color: var(--primary-color); }
        .category-heading h2 {
          flex: 1;
          min-width: 0;
          margin: 0;
          font-size: 0.95rem;
          overflow-wrap: anywhere;
        }
        .category-heading .category-count {
          padding: 2px 6px;
          border-radius: 8px;
          background: var(--ha-card-background, var(--card-background-color));
        }
        .category-list-title {
          margin: 0;
          font-size: 0.95rem;
        }
        .category-list-toggle {
          width: 100%;
          border: 0;
          border-bottom: 1px solid var(--divider-color);
          background: color-mix(in srgb, var(--category-accent) 9%, var(--ha-card-background, var(--card-background-color)));
          color: inherit;
          font: inherit;
          text-align: start;
          cursor: pointer;
        }
        .category-list-toggle[aria-expanded="false"] {
          border-bottom-color: transparent;
          border-radius: 11px;
        }
        .category-list-toggle .category-name {
          flex: 1;
          min-width: 0;
          overflow-wrap: anywhere;
        }
        .category-list-toggle .category-icon { color: var(--category-accent); }
        .category-list-toggle:focus-visible {
          outline: 2px solid var(--primary-color);
          outline-offset: -2px;
        }
        .category-list-toggle[aria-expanded="false"] .category-chevron { transform: rotate(-90deg); }
        .category-rows {
          display: flex;
          flex-direction: column;
          padding: 0 9px 5px;
        }
        .category-rows[hidden] { display: none; }
        .category-rows .idea-text { font-weight: 600; }
        .category-rows .subtask-badge { display: none; }
        .category-rows .idea-meta > * {
          max-width: 100%;
          overflow-wrap: anywhere;
        }
        .ideas-list.has-category-grid {
          max-height: none;
          overflow: visible;
        }
        .completed-summary { margin-top: 12px; }
        .completed-summary .category-heading button {
          min-width: 32px;
          min-height: 32px;
        }
        .completed-preview {
          display: grid;
          gap: 6px 16px;
          grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
          margin: 0;
          padding: 8px 10px;
          list-style: none;
          color: var(--secondary-text-color);
          font-size: 0.83rem;
        }
        .completed-preview li {
          display: flex;
          gap: 8px;
          align-items: baseline;
          min-width: 0;
        }
        .completed-preview li > span:last-child {
          min-width: 0;
          overflow-wrap: anywhere;
          text-decoration: line-through;
        }
        .completed-preview li > span:first-child { color: var(--success-color, var(--primary-color)); }
        .idea-item.completed {
          opacity: 0.55;
          background: var(--secondary-background-color, rgba(0, 0, 0, 0.03));
        }
        .idea-item.completed .idea-text {
          text-decoration: line-through;
        }
        .check-btn.checked {
          background: var(--success-color, #4caf50);
          border-color: var(--success-color, #4caf50);
          color: white;
          font-size: 11px;
          font-weight: 700;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        /* Ideas List */
        .ideas-list {
          display: flex;
          flex-direction: column;
          gap: 5px;
          max-height: 480px;
          overflow-y: auto;
        }
        .snoozed-toggle {
          display: block;
          width: 100%;
          min-height: 40px;
          margin-top: 8px;
          padding: 8px 12px;
          border: 1px dashed var(--divider-color, rgba(127, 127, 127, 0.4));
          border-radius: 10px;
          background: transparent;
          color: var(--secondary-text-color);
          font: inherit;
          cursor: pointer;
        }
        .snoozed-toggle:hover { color: var(--primary-text-color); }
        .idea-item.is-snoozed { opacity: 0.6; }
        .empty-state {
          text-align: center;
          padding: 24px 12px;
          color: var(--secondary-text-color, #888);
          font-size: 0.88rem;
        }
        .idea-item {
          display: flex;
          align-items: flex-start;
          gap: 10px;
          background: var(--card-background-color, #ffffff);
          border: 1px solid var(--divider-color, rgba(0,0,0,0.06));
          border-left: 3.5px solid var(--item-cat-color, var(--divider-color));
          border-radius: 8px;
          padding: 8px 11px;
          transition: background 0.15s, border-color 0.15s;
        }
        .repeat-badge {
          display: inline-flex;
          align-items: center;
          font-size: 0.75rem;
        }
        .idea-item.rule-hit {
          border-left-width: 5px;
          background: color-mix(in srgb, var(--item-cat-color) 10%, var(--card-background-color, #ffffff));
        }
        .idea-item:hover {
          border-color: var(--divider-color, rgba(0,0,0,0.15));
          background: var(--secondary-background-color, rgba(0,0,0,0.02));
        }
        .category-rows .idea-item {
          gap: 7px;
          padding: 9px 2px;
          border: 0;
          border-bottom: 1px solid var(--divider-color);
          border-radius: 0;
        }
        .category-rows .idea-item:last-child {
          border-bottom: 0;
        }
        .category-rows .idea-item:not(.rule-hit):not(:hover) {
          background: transparent;
        }
        .category-rows .idea-item.nested-subtask {
          padding-block: 6px;
        }
        ha-card.row-actions-inline .category-rows .idea-item {
          flex-wrap: wrap;
        }
        ha-card.row-actions-inline .category-rows .item-actions {
          flex: 1 0 100%;
          justify-content: flex-end;
          flex-wrap: wrap;
          margin-inline-start: 0;
        }
        .check-btn {
          background: transparent;
          border: 2px solid var(--divider-color, #bdbdbd);
          width: 19px;
          height: 19px;
          border-radius: 50%;
          cursor: pointer;
          margin-top: 1px;
          flex-shrink: 0;
          transition: all 0.2s ease;
        }
        .check-btn:hover {
          border-color: var(--success-color, #4caf50);
          background: rgba(76, 175, 80, 0.15);
        }
        .idea-content {
          flex: 1;
          min-width: 0;
        }
        .idea-text {
          font-size: 0.91rem;
          line-height: 1.32;
          word-break: break-word;
          color: var(--primary-text-color, #212121);
        }
        .bs-link {
          color: var(--primary-color, #03a9f4);
          text-decoration: underline;
          overflow-wrap: anywhere;
        }
        .bs-tag {
          display: inline-block;
          padding: 0 6px;
          border-radius: 9px;
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 14%, transparent);
          color: var(--primary-color, #03a9f4);
          font-size: 0.88em;
          font-weight: 600;
          line-height: 1.5;
          cursor: pointer;
          white-space: nowrap;
        }
        .bs-tag:hover {
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 26%, transparent);
        }
        .idea-text code, .idea-result code, .cloud-text code, .cloud-result code {
          font-family: var(--code-font-family, monospace);
          font-size: 0.9em;
          padding: 0 3px;
          border-radius: 4px;
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.15));
        }
        .idea-description {
          margin-top: 2px;
          font-size: 0.82rem;
          line-height: 1.35;
          color: var(--secondary-text-color, #727272);
          white-space: pre-line;
          word-break: break-word;
          cursor: pointer;
          display: -webkit-box;
          -webkit-line-clamp: 3;
          line-clamp: 3;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }
        .idea-description.expanded {
          display: block;
          -webkit-line-clamp: unset;
          line-clamp: unset;
          overflow: visible;
        }
        .idea-result {
          margin-top: 3px;
          padding-left: 8px;
          border-left: 2px solid var(--success-color, #4caf50);
          font-size: 0.8rem;
          line-height: 1.3;
          color: var(--secondary-text-color, #727272);
          white-space: pre-line;
          word-break: break-word;
        }
        .idea-number {
          font-weight: 700;
          color: var(--primary-color, #03a9f4);
          font-variant-numeric: tabular-nums;
        }
        .idea-callout {
          display: inline-block;
          margin-top: 3px;
          padding: 2px 8px;
          border-radius: 8px;
          font-size: 0.75rem;
          line-height: 1.3;
          color: var(--primary-text-color, #212121);
          background: color-mix(in srgb, var(--warning-color, #ffa600) 14%, transparent);
          word-break: break-word;
        }
        .blocked-badge {
          display: inline-flex;
          align-items: center;
          padding: 1px 5px;
          border-radius: 6px;
          font-weight: 600;
          color: var(--error-color, #db4437);
          background: color-mix(in srgb, var(--error-color, #db4437) 12%, transparent);
        }
        .frame-chip {
          display: inline-flex;
          align-items: center;
          padding: 1px 6px;
          border-radius: 6px;
          border: 1px dashed var(--divider-color, rgba(127, 127, 127, 0.4));
          color: var(--secondary-text-color, #757575);
        }
        .idea-meta {
          display: flex;
          align-items: center;
          gap: 6px;
          margin-top: 3px;
          font-size: 0.72rem;
          color: var(--secondary-text-color, #757575);
          flex-wrap: wrap;
        }
        /* Explicit Compact Mode (Density Setting) */
        ha-card.compact-mode .ideas-list,
        ha-card.compact-mode .category-rows {
          gap: 3px;
        }
        ha-card.compact-mode .idea-item {
          padding: 4px 7px;
          gap: 6px;
          border-radius: 6px;
        }
        ha-card.compact-mode .idea-text {
          font-size: 0.85rem;
          line-height: 1.2;
        }
        ha-card.compact-mode .idea-meta {
          margin-top: 1px;
          gap: 4px;
          font-size: 0.65rem;
        }
        ha-card.compact-mode .check-btn {
          width: 16px;
          height: 16px;
          margin-top: 1px;
        }
        ha-card.compact-mode .category-tag,
        ha-card.compact-mode .prio-tag {
          padding: 1px 4px;
          font-size: 0.62rem;
        }
        ha-card.compact-mode .drag-handle {
          font-size: 0.95rem;
          padding: 1px;
        }
        ha-card.compact-mode .indent-btn,
        ha-card.compact-mode .edit-btn,
        ha-card.compact-mode .delete-btn {
          min-width: 22px;
          min-height: 22px;
          font-size: 0.8rem;
          padding: 1px 3px;
        }
        .category-tag {
          background: var(--secondary-background-color, rgba(0,0,0,0.06));
          padding: 2px 7px;
          border-radius: 6px;
          font-weight: 500;
          color: var(--primary-color, #03a9f4);
        }
        .category-tag.clickable {
          cursor: pointer;
          transition: background 0.15s, color 0.15s;
        }
        .category-tag.clickable:hover {
          background: var(--primary-color-alpha, rgba(3, 169, 244, 0.15));
        }
        .prio-tag {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          font-size: 0.72rem;
          font-weight: 600;
          padding: 2px 7px;
          border-radius: 6px;
          cursor: pointer;
          user-select: none;
          transition: transform 0.1s, opacity 0.15s, box-shadow 0.15s;
        }
        .prio-tag:hover {
          opacity: 0.85;
          transform: scale(1.04);
        }
        .prio-tag.urgent {
          color: #ef4444;
          background: color-mix(in srgb, #ef4444 14%, var(--card-background-color, #ffffff));
          border: 1px solid color-mix(in srgb, #ef4444 35%, transparent);
          box-shadow: 0 0 8px rgba(239, 68, 68, 0.2);
        }
        .prio-tag.high {
          color: #f97316;
          background: color-mix(in srgb, #f97316 14%, var(--card-background-color, #ffffff));
          border: 1px solid color-mix(in srgb, #f97316 35%, transparent);
        }
        .prio-tag.medium {
          color: #eab308;
          background: color-mix(in srgb, #eab308 12%, var(--card-background-color, #ffffff));
          border: 1px solid color-mix(in srgb, #eab308 25%, transparent);
        }
        .prio-tag.low {
          color: #10b981;
          background: color-mix(in srgb, #10b981 12%, var(--card-background-color, #ffffff));
          border: 1px solid color-mix(in srgb, #10b981 25%, transparent);
        }
        .linked-list-hint {
          font-size: 12px;
          color: var(--secondary-text-color);
          padding: 2px 4px 6px;
          overflow-wrap: anywhere;
        }
        .selection-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 6px;
          margin-bottom: 10px;
          padding: 8px;
          border-radius: 10px;
          background: var(--secondary-background-color);
        }
        .selection-count {
          font-size: 0.85rem;
          font-weight: 500;
          color: var(--primary-text-color);
          margin-right: 4px;
        }
        .share-filter-btn:disabled {
          opacity: 0.45;
          cursor: default;
        }
        .ideas-list.selection-mode .drag-handle,
        .ideas-list.selection-mode .item-actions {
          display: none;
        }
        .ideas-list.selection-mode .idea-item {
          cursor: pointer;
        }
        .ideas-list.selection-mode .idea-item.selected {
          outline: 2px solid var(--primary-color);
        }
        .ideas-list.selection-mode .idea-item.not-selectable {
          opacity: 0.5;
          pointer-events: none;
        }
        .idea-list-sort {
          display: flex;
          align-items: center;
          justify-content: flex-end;
          gap: 8px;
          color: var(--secondary-text-color);
          font-size: 0.85rem;
        }
        .idea-list-sort select {
          min-height: 44px;
          max-width: 100%;
          font: inherit;
          color: var(--primary-text-color);
          background: var(--card-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 8px;
          padding: 0 8px;
        }
        .list-search {
          align-items: center;
          gap: 6px;
          margin-bottom: 10px;
          padding: 0 10px;
          min-height: 40px;
          border: 1px solid var(--divider-color);
          border-radius: 20px;
          background: var(--secondary-background-color, transparent);
        }
        .list-search:focus-within {
          border-color: var(--primary-color);
        }
        .list-search-icon {
          font-size: 0.9rem;
          opacity: 0.7;
        }
        .list-search input {
          flex: 1;
          min-width: 0;
          border: none;
          outline: none;
          background: transparent;
          color: var(--primary-text-color);
          font: inherit;
          font-size: 0.9rem;
          padding: 8px 0;
        }
        .list-search input::-webkit-search-cancel-button {
          display: none;
        }
        .list-search-clear {
          min-width: 32px;
          min-height: 32px;
          border: none;
          border-radius: 50%;
          background: transparent;
          color: var(--secondary-text-color);
          font-size: 0.9rem;
          cursor: pointer;
        }
        .idea-item.search-context {
          opacity: 0.55;
        }
        .share-filter {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin-bottom: 10px;
        }
        .share-filter-btn {
          min-height: 32px;
          padding: 4px 10px;
          border: 1px solid var(--divider-color);
          border-radius: 16px;
          background: transparent;
          color: var(--primary-text-color);
          font: inherit;
          font-size: 0.8rem;
          cursor: pointer;
        }
        .share-filter-btn.active {
          background: var(--primary-color);
          border-color: var(--primary-color);
          color: var(--text-primary-color, #fff);
        }
        #listSearchToggle,
        .mobile-filter-icon {
          display: none;
        }
        @container brainstorm-card (max-width: 700px) {
          ha-card { padding: 12px; }
          .header {
            flex-wrap: nowrap;
            gap: 6px;
            margin-bottom: 6px;
          }
          .header-main,
          .header-titles {
            gap: 2px 6px;
          }
          .logo-wrap {
            width: 30px;
            height: 30px;
          }
          .header-actions,
          .category-controls {
            gap: 3px;
          }
          .header-actions > button,
          .category-controls .category-control,
          #listSearchToggle {
            width: 40px;
            height: 40px;
            min-width: 40px;
            min-height: 40px;
            justify-content: center;
            margin: 0;
            padding: 0;
          }
          .header-stats-label,
          .view-toggle-btn .btn-text {
            display: none;
          }
          .last-alexa-badge {
            min-width: 40px;
            min-height: 40px;
          }
          .input-section { margin-bottom: 6px; }
          .quick-capture-card {
            gap: 2px;
            padding: 4px 6px;
          }
          .quick-meta-bar {
            flex-wrap: nowrap;
            padding-top: 2px;
          }
          .quick-meta-left {
            flex: 1 1 0;
            flex-wrap: nowrap;
            width: auto;
          }
          .quick-select-wrap.cat-wrap {
            flex: 1 1 0;
            min-width: 0;
          }
          select.cat-select {
            width: 100%;
            max-width: none;
          }
          #ideaInput,
          #listSearchInput {
            min-height: 40px;
            font-size: 16px;
          }
          .quick-capture-card :is(button, select),
          .category-tab,
          .share-filter-btn,
          .list-search-clear {
            min-width: 40px;
            min-height: 40px;
          }
          .category-nav {
            align-items: flex-start;
            gap: 4px;
            margin-bottom: 6px;
          }
          .category-tabs { gap: 6px; }
          #foldCategoriesBtn { display: inline-flex; }
          .category-nav.folded .category-tab[aria-selected="false"] { display: none; }
          .list-toolbar {
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            column-gap: 6px;
          }
          .share-filter {
            grid-area: 1 / 1;
            min-width: 0;
            flex-wrap: nowrap;
            gap: 4px;
            margin-bottom: 6px;
            overflow-x: auto;
            scrollbar-width: thin;
            overscroll-behavior-x: contain;
          }
          .share-filter-btn {
            flex: none;
            white-space: nowrap;
          }
          .share-filter-btn:focus-visible {
            outline: 2px solid var(--primary-color);
            outline-offset: -2px;
          }
          .compact-filter {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            padding: 0;
          }
          .compact-filter .filter-label { display: none; }
          .mobile-filter-icon {
            display: inline-flex;
            --mdc-icon-size: 18px;
          }
          #listSearchToggle:not([hidden]) {
            display: inline-flex;
            grid-area: 1 / 2;
            margin-bottom: 6px;
          }
          #listSearchToggle[aria-expanded="true"] {
            border-color: var(--primary-color);
            color: var(--primary-color);
          }
          .list-search {
            grid-area: 2 / 1 / auto / -1;
            margin-bottom: 6px;
          }
          .list-search:not(.expanded):not(:focus-within) { display: none !important; }
          .category-grid, .completed-preview { grid-template-columns: minmax(0, 1fr); }
          .category-grid { gap: 9px; }
        }
        @container brainstorm-card (max-width: 440px) {
          .header {
            display: grid;
            grid-template-columns: auto minmax(0, 1fr) auto auto;
            gap: 0;
          }
          .header-main,
          .header-titles {
            display: contents;
          }
          .logo-wrap {
            grid-area: 1 / 1;
            margin-inline-end: 6px;
          }
          .card-title { grid-area: 1 / 2; }
          .badge { grid-area: 2 / 2 / auto / -1; }
          .last-alexa-wrap {
            grid-area: 1 / 3;
            min-width: 0;
            max-width: clamp(40px, 26cqi, 110px);
            margin-inline: 4px;
          }
          .last-alexa-badge { max-width: 100%; }
          .header-actions { grid-area: 1 / 4; }
        }
        .author-picture {
          width: 14px;
          height: 14px;
          border-radius: 50%;
          object-fit: cover;
        }
        .due-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          color: var(--primary-color);
          font-weight: 500;
        }
        .due-badge.overdue {
          color: var(--error-color);
        }
        .time-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          padding: 2px 6px;
          border-radius: 6px;
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent);
        }
        .time-badge.running {
          font-weight: 600;
          color: var(--warning-color, #ff9800);
          background: color-mix(in srgb, var(--warning-color, #ff9800) 14%, transparent);
        }
        .in-progress-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          padding: 2px 6px;
          border-radius: 6px;
          font-weight: 600;
          color: var(--warning-color, #ff9800);
          background: color-mix(in srgb, var(--warning-color, #ff9800) 14%, transparent);
        }
        .marker-badges {
          display: inline-flex;
          gap: 1px;
          font-size: 0.85rem;
          line-height: 1;
        }
        .progress-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          padding: 1px 6px 1px 3px;
          border-radius: 10px;
          font-weight: 600;
          cursor: pointer;
          font-variant-numeric: tabular-nums;
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.12));
        }
        .progress-badge.progress-auto {
          cursor: default;
        }
        .progress-track {
          fill: none;
          stroke: color-mix(in srgb, var(--secondary-text-color, #727272) 25%, transparent);
          stroke-width: 2.5;
        }
        .progress-fill {
          fill: none;
          stroke: var(--primary-color, #03a9f4);
          stroke-width: 2.5;
          stroke-linecap: round;
        }
        .progress-badge.progress-full {
          color: var(--success-color, #4caf50);
        }
        .progress-full .progress-fill {
          stroke: var(--success-color, #4caf50);
        }
        .attachment-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          padding: 2px 6px;
          border-radius: 6px;
          cursor: pointer;
          color: var(--primary-text-color);
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.12));
        }
        .source-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
        }
        .source-device {
          opacity: 0.85;
          font-weight: 500;
          display: inline-block;
          max-width: 11em;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          vertical-align: bottom;
        }
        .source-badge {
          white-space: nowrap;
          max-width: 100%;
        }
        /* Subtasks fold with the progress badge in the meta row */
        .collapse-btn.collapse-chip {
          min-width: 0;
          min-height: 26px;
          padding: 0 6px 0 4px;
          border-radius: 12px;
          gap: 2px;
          font-size: inherit;
        }
        .collapse-chip .progress-badge {
          background: transparent;
          padding: 0;
          cursor: inherit;
        }
        .collapse-chip .collapse-arrow {
          font-size: 0.8rem;
        }
        /* Row actions: ⋯ opens the long-press menu, so the text keeps the width */
        .more-btn {
          display: none;
          align-items: center;
          justify-content: center;
          background: transparent;
          border: none;
          color: var(--secondary-text-color, #9e9e9e);
          min-width: 44px;
          min-height: 44px;
          margin: -8px -8px -8px 0;
          font-size: 1.35rem;
          line-height: 1;
          border-radius: 50%;
          cursor: pointer;
        }
        .more-btn:hover,
        .more-btn:focus-visible {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.12));
          color: var(--primary-text-color, #212121);
        }
        ha-card.row-actions-menu .item-actions.has-more > :not(.more-btn) {
          display: none !important;
        }
        ha-card.row-actions-menu .more-btn {
          display: inline-flex;
        }
        ha-card.row-actions-auto .category-rows .item-actions.has-more > :not(.more-btn) {
          display: none !important;
        }
        ha-card.row-actions-auto .category-rows .more-btn {
          display: inline-flex;
        }
        @media (hover: none) {
          ha-card.row-actions-auto .item-actions.has-more > :not(.more-btn) {
            display: none !important;
          }
          ha-card.row-actions-auto .more-btn {
            display: inline-flex;
          }
        }
        @container brainstorm-ha-card (max-width: 520px) {
          ha-card.row-actions-auto .item-actions.has-more > :not(.more-btn) {
            display: none !important;
          }
          ha-card.row-actions-auto .more-btn {
            display: inline-flex;
          }
        }
        /* With a mouse on a wide card the tools float over the row on hover */
        @media (hover: hover) {
          @container brainstorm-ha-card (min-width: 521px) {
            ha-card.row-actions-auto .idea-item {
              position: relative;
            }
            ha-card.row-actions-auto .ideas-list:not(.has-category-grid) .item-actions.has-more {
              position: absolute;
              right: 6px;
              top: 4px;
              margin: 0;
              padding: 2px 4px;
              border-radius: 10px;
              background: var(--card-background-color, #ffffff);
              box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
              opacity: 0;
              pointer-events: none;
              transition: opacity 0.15s;
              z-index: 2;
            }
            ha-card.row-actions-auto .ideas-list:not(.has-category-grid) .idea-item:hover .item-actions.has-more,
            ha-card.row-actions-auto .ideas-list:not(.has-category-grid) .idea-item:focus-within .item-actions.has-more {
              opacity: 1;
              pointer-events: auto;
            }
            ha-card.row-actions-auto .item-actions.has-more > button {
              opacity: 0.85 !important;
            }
          }
        }
        .item-actions {
          display: flex;
          align-items: center;
          gap: 2px;
          margin-left: 4px;
        }
        .collapse-btn {
          background: transparent;
          border: 1px solid var(--divider-color, rgba(0,0,0,0.12));
          color: var(--secondary-text-color, #9e9e9e);
          cursor: pointer;
          font-size: 0.85rem;
          min-width: 36px;
          min-height: 28px;
          padding: 2px 6px;
          border-radius: 14px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 3px;
          line-height: 1;
          opacity: 0.85;
          transition: color 0.2s, background 0.2s, border-color 0.2s;
        }
        .collapse-btn .collapse-count {
          font-size: 0.72rem;
          font-weight: 600;
        }
        .collapse-btn:hover,
        .collapse-btn.is-collapsed {
          color: var(--primary-color, #03a9f4);
          border-color: color-mix(in srgb, var(--primary-color, #03a9f4) 40%, transparent);
          opacity: 1;
        }
        .indent-btn,
        .branch-btn,
        .bring-btn,
        .suggest-btn,
        .edit-btn,
        .delete-btn {
          background: transparent;
          border: none;
          color: var(--secondary-text-color, #9e9e9e);
          cursor: pointer;
          font-size: 1rem;
          padding: 2px 5px;
          border-radius: 4px;
          opacity: 0.35;
          transition: opacity 0.2s, color 0.2s, background 0.2s;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          line-height: 1;
        }
        .idea-item:hover .indent-btn,
        .idea-item:hover .branch-btn,
        .idea-item:hover .bring-btn,
        .idea-item:hover .suggest-btn,
        .idea-item:hover .edit-btn,
        .idea-item:hover .delete-btn {
          opacity: 0.85;
        }
        .indent-btn:hover {
          color: var(--primary-color, #03a9f4) !important;
          opacity: 1 !important;
          background: var(--secondary-background-color, rgba(0,0,0,0.05));
        }
        .branch-btn:hover,
        .bring-btn:hover,
        .suggest-btn:hover {
          opacity: 1 !important;
          background: var(--secondary-background-color, rgba(0,0,0,0.05));
        }
        .suggest-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
          margin: 8px 0 4px;
        }
        .suggest-row {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .suggest-check {
          width: 22px;
          height: 22px;
          flex: 0 0 auto;
          accent-color: var(--primary-color, #03a9f4);
          cursor: pointer;
        }
        .suggest-row .suggest-text {
          flex: 1 1 auto;
          min-width: 0;
          margin: 0;
        }
        .suggest-status {
          text-align: center;
          padding: 16px 0;
        }
        .action-dialog-btn-primary:disabled {
          opacity: 0.5;
          cursor: default;
        }
        .edit-btn:hover {
          color: var(--primary-color, #03a9f4) !important;
          opacity: 1 !important;
          background: var(--secondary-background-color, rgba(0,0,0,0.05));
        }
        .delete-btn:hover {
          color: var(--error-color, #f44336) !important;
          opacity: 1 !important;
          background: rgba(244, 67, 54, 0.1);
        }
        /* Subtasks styling */
        .idea-item.is-subtask {
          background: color-mix(in srgb, var(--item-cat-color, var(--primary-color)) 4%, var(--card-background-color, #ffffff));
          position: relative;
        }
        .idea-item.nested-subtask {
          --subtask-indent: clamp(10px, 3cqi, 20px);
          margin-inline-start: var(--subtask-indent);
        }
        .idea-item.nested-subtask::before {
          content: "";
          position: absolute;
          inset-block: -6px 0;
          inset-inline-start: calc(-1 * var(--subtask-indent) + 2px);
          border-inline-start: 2px solid var(--divider-color);
        }
        .subtask-indicator {
          display: inline-flex;
          align-items: center;
          font-weight: 700;
          color: var(--secondary-text-color, #757575);
          margin-right: 5px;
          font-size: 0.95rem;
          user-select: none;
        }
        .subtask-badge {
          display: inline-flex;
          align-items: center;
          font-size: 0.72rem;
          padding: 1px 6px;
          border-radius: 6px;
          background: var(--secondary-background-color, rgba(0, 0, 0, 0.06));
          color: var(--secondary-text-color, #666);
          font-weight: 500;
        }
        /* Drag & Drop styling */
        .drag-handle {
          color: var(--secondary-text-color, #9e9e9e);
          cursor: grab;
          font-size: 1.15rem;
          line-height: 1;
          padding: 2px 4px;
          margin-right: -4px;
          margin-top: 1px;
          opacity: 0.28;
          user-select: none;
          -webkit-user-select: none;
          touch-action: none;
          transition: opacity 0.15s, color 0.15s, transform 0.15s;
          flex-shrink: 0;
        }
        .idea-item:hover .drag-handle {
          opacity: 0.85;
          color: var(--primary-color, #03a9f4);
        }
        .drag-handle:active {
          cursor: grabbing;
          transform: scale(1.18);
        }
        .idea-item.is-dragging {
          opacity: 0.42 !important;
          border-style: dashed !important;
          background: var(--secondary-background-color, rgba(0, 0, 0, 0.05)) !important;
          transform: scale(0.99);
        }
        .idea-item.drop-target-above {
          border-top: 3.5px solid var(--primary-color, #03a9f4) !important;
          transform: translateY(2px);
        }
        .idea-item.drop-target-below {
          border-bottom: 3.5px solid var(--primary-color, #03a9f4) !important;
          transform: translateY(-2px);
        }
        .idea-item.drop-target-subtask {
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 15%, var(--card-background-color, #ffffff)) !important;
          border-color: var(--primary-color, #03a9f4) !important;
          box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary-color, #03a9f4) 30%, transparent) !important;
          transform: translateX(10px);
        }
        .idea-item.drop-target-subtask::after {
          content: "↳ " attr(data-drop-label);
          position: absolute;
          right: 12px;
          top: 10px;
          font-size: 0.72rem;
          font-weight: 700;
          color: var(--primary-color, #03a9f4);
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, var(--card-background-color, #ffffff));
          padding: 2px 8px;
          border-radius: 8px;
          pointer-events: none;
        }
        .touch-drag-ghost {
          position: fixed;
          z-index: 99999999;
          pointer-events: none;
          background: var(--card-background-color, #ffffff);
          border: 1.5px solid var(--primary-color, #03a9f4);
          color: var(--primary-text-color, #212121);
          padding: 8px 14px;
          border-radius: 12px;
          box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
          font-size: 0.88rem;
          font-weight: 600;
          white-space: nowrap;
          max-width: 250px;
          overflow: hidden;
          text-overflow: ellipsis;
          opacity: 0.95;
          transform: rotate(2deg);
        }
        /* Apple Reminders Style Context Menu */
        .apple-menu-backdrop {
          position: fixed;
          top: 0;
          left: 0;
          width: 100vw;
          height: 100vh;
          height: 100dvh;
          background: rgba(0, 0, 0, 0.45);
          backdrop-filter: blur(5px);
          -webkit-backdrop-filter: blur(5px);
          z-index: 9999999;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 16px;
          box-sizing: border-box;
          animation: modalFadeIn 0.15s ease-out;
        }
        .apple-menu-card {
          background: var(--ha-card-background, var(--card-background-color, #ffffff));
          color: var(--primary-text-color, #212121);
          width: 100%;
          max-width: 360px;
          border-radius: 20px;
          border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127, 127, 127, 0.2)));
          box-shadow: 0 20px 48px rgba(0, 0, 0, 0.32);
          max-height: 100%;
          overflow: hidden;
          display: flex;
          flex-direction: column;
          animation: appleMenuScale 0.18s cubic-bezier(0.16, 1, 0.3, 1);
        }
        @keyframes appleMenuScale {
          from { transform: scale(0.92); opacity: 0; }
          to { transform: scale(1); opacity: 1; }
        }
        .apple-menu-header {
          padding: 12px 16px;
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.06));
          border-bottom: 1px solid var(--divider-color, rgba(127, 127, 127, 0.15));
          display: flex;
          flex-direction: column;
          gap: 3px;
        }
        .apple-menu-headline {
          font-size: 0.72rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.6px;
          color: var(--secondary-text-color, #64748b);
        }
        .apple-menu-item-text {
          font-size: 0.88rem;
          font-weight: 600;
          color: var(--primary-text-color, #212121);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .apple-menu-actions {
          display: flex;
          flex-direction: column;
          padding: 6px;
          flex: 1 1 auto;
          min-height: 0;
          overflow-y: auto;
          overscroll-behavior: contain;
          -webkit-overflow-scrolling: touch;
        }
        .apple-menu-header,
        .apple-menu-reactions {
          flex-shrink: 0;
        }
        .apple-menu-btn {
          display: flex;
          align-items: center;
          gap: 12px;
          width: 100%;
          padding: 10px 14px;
          border: none;
          background: transparent;
          color: var(--primary-text-color, #212121);
          font-size: 0.92rem;
          font-family: inherit;
          font-weight: 500;
          border-radius: 12px;
          cursor: pointer;
          transition: background 0.12s, transform 0.1s;
          text-align: left;
          box-sizing: border-box;
        }
        .apple-menu-btn:hover {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
        }
        .apple-menu-btn:active {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.18));
          transform: scale(0.98);
        }
        .apple-menu-btn.action-indent {
          color: var(--primary-color, #03a9f4);
          font-weight: 600;
        }
        .apple-menu-btn.is-off,
        .apple-menu-btn:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }
        .apple-menu-btn.action-danger {
          color: var(--error-color, #ef4444);
        }
        .apple-menu-btn .btn-icon {
          font-size: 1.15rem;
          width: 22px;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .apple-menu-btn .btn-content {
          display: flex;
          flex-direction: column;
          flex: 1;
          min-width: 0;
        }
        .apple-menu-btn .btn-sublabel {
          font-size: 0.72rem;
          color: var(--secondary-text-color, #64748b);
          font-weight: 400;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .apple-menu-reactions {
          display: flex;
          justify-content: space-around;
          gap: 6px;
          padding: 6px 4px 10px;
        }
        .apple-menu-separator {
          height: 1px;
          background: var(--divider-color, rgba(127, 127, 127, 0.15));
          margin: 4px 8px;
        }
      </style>

      <ha-card>
        <div class="header">
          <div class="header-main">
            <div class="logo-wrap" id="logoWrap" title="Brainstorm Hub" style="display: ${this._config.show_logo !== false ? 'flex' : 'none'};">
              ${this._renderLogoSvg("card")}
            </div>
            <div class="header-titles">
            <span class="card-title" id="cardTitle">${this._escapeHtml(this._config.title !== undefined ? this._config.title : "Brainstorm Hub")}</span>
              <div class="badge" id="badgeCount" style="display: ${this._config.show_badge === true ? "inline-flex" : "none"};">${t("0 Ideen")}</div>
              <div id="lastAlexaWrap" class="last-alexa-wrap" style="display: none;"></div>
            </div>
          </div>
          <div class="header-actions">
            <button class="header-stats category-control" type="button" id="headerStatsBtn" data-lvl="normal" title="${t("Erledigt pro Woche, Durchlaufzeit und wer was abgehakt hat")}" aria-label="${t("Statistik")}" aria-haspopup="dialog">
              <ha-icon icon="mdi:chart-bar" aria-hidden="true"></ha-icon><span class="header-stats-label">${t("Statistik")}</span>
            </button>
            <button class="color-mode-btn" id="cardColorModeBtn" style="display: ${this._config.show_color_toggle === true ? "flex" : "none"};" title="${this._colorMode === 'theme' ? t("Farbmodus: Theme-Farben aktiv (Klicken für Bunt)") : t("Farbmodus: Bunt aktiv (Klicken für Theme-Farben)")}">${this._colorMode === 'theme' ? '🎨' : '🌈'}</button>
            <button class="view-toggle-btn" id="viewToggleBtn" style="display: ${this._config.show_mindmap_button === true ? "flex" : "none"};" title="${t("Mindmap als Layer öffnen")}" aria-label="${t("Mindmap als Layer öffnen")}">
              <span class="btn-icon" aria-hidden="true">🧠</span>
              <span class="btn-text">Mindmap</span>
            </button>
          </div>
        </div>

        <div id="listViewWrap">
          <div class="input-section" style="display: ${this._config.show_quick_input === true ? "block" : "none"};">
            <div class="quick-capture-card">
              <div class="input-container">
                <button class="mic-btn" id="micBtn" type="button" title="${t("Idee sprechen")}" aria-label="${t("Idee sprechen")}" style="display: none;">
                  <ha-icon icon="mdi:microphone-outline" aria-hidden="true"></ha-icon><span class="mic-label">${t("Sprechen")}</span>
                </button>
                <input
                  type="text"
                  id="ideaInput"
                  placeholder="${t("Neue Idee …")}"
                  title="${t("Blitz-Idee tippen... (z.B. 'Garten: Baum schneiden')")}"
                  aria-label="${t("Notiz")}"
                  autocomplete="off"
                />
                <button class="send-btn" id="sendBtn" type="button" title="${t("Idee erfassen")}" aria-label="${t("Idee erfassen")}">
                  <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>
                </button>
              </div>
              <div class="mic-status" id="micStatus" role="status" style="display: none;"></div>
              <div class="quick-meta-bar">
                <div class="quick-meta-left">
                  <div class="quick-select-wrap cat-wrap">
                    <span class="quick-select-icon">🏷️</span>
                    <select class="cat-select" id="catSelect" title="${t("Ziel-Kategorie auswählen")}">
                      <option value="auto">${t("Auto (Erkennen)")}</option>
                    </select>
                  </div>
                  <div class="quick-select-wrap prio-wrap">
                    <select class="prio-select" id="prioSelect" title="${t("Priorität festlegen")}">
                      <option value="medium" selected>${t("🟡 Mittel")}</option>
                      <option value="high">${t("🔴 Hoch")}</option>
                      <option value="urgent">${t("🔥 Dringend")}</option>
                      <option value="low">${t("🟢 Niedrig")}</option>
                    </select>
                  </div>
                </div>
                <button class="speech-btn" id="speechBtn" type="button" title="${t("Frei reden: mehrere Aufgaben auf einmal sagen oder tippen, die KI zerlegt sie")}"><ha-icon icon="mdi:account-voice" style="--mdc-icon-size: 18px; display: inline-flex; vertical-align: middle; margin-right: 4px;"></ha-icon>${t("Frei reden")}</button>
              </div>
            </div>
          </div>

          <div class="category-nav" id="pillsContainer" ${this._config.show_categories === true ? "" : "hidden"}>
            <div class="category-tabs" id="categoryTabs" role="tablist" aria-label="${t("Kategorien")}"></div>
            <div class="category-controls">
              <button type="button" class="category-control" id="foldCategoriesBtn" aria-controls="categoryTabs" title="${t("Kategorien ein- oder ausklappen")}"><ha-icon aria-hidden="true"></ha-icon></button>
              <button type="button" class="category-control" id="manageCategoriesBtn" title="${t("Kategorien verwalten")}" aria-label="${t("Kategorien verwalten")}" aria-haspopup="dialog"><ha-icon icon="mdi:tag-multiple-outline" aria-hidden="true"></ha-icon></button>
              <button type="button" class="category-control" id="addCatBtn" title="${t("Neue Kategorie erstellen")}" aria-label="${t("+ Kategorie")}" aria-haspopup="dialog"><ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon></button>
            </div>
          </div>

          <div class="list-toolbar">
            <div class="list-search" id="listSearch" style="display: ${this._config.show_search === false ? "none" : "flex"};">
              <span class="list-search-icon" aria-hidden="true">🔍</span>
              <input type="search" id="listSearchInput" enterkeyhint="search" autocomplete="off" placeholder="${t("Suchen … (#tag möglich)")}" aria-label="${t("Notizen durchsuchen")}" />
              <button type="button" class="list-search-clear" id="listSearchClear" title="${t("Suche leeren")}" aria-label="${t("Suche leeren")}" style="display: none;">✕</button>
            </div>
            <div class="share-filter" id="shareFilter" style="display: none;"></div>
            <button type="button" class="category-control" id="listSearchToggle" aria-controls="listSearch" aria-expanded="false"
              title="${t("Notizen durchsuchen")}" aria-label="${t("Notizen durchsuchen")}" ${this._config.show_search === false ? "hidden" : ""}>
              <ha-icon icon="mdi:magnify" aria-hidden="true"></ha-icon>
            </button>
          </div>
          <div class="selection-bar" id="selectionBar" style="display: none;"></div>
          <div class="linked-list-hint" id="linkedListHint" style="display: none;"></div>
          <label class="idea-list-sort">
            ${t("Liste sortieren")}
            <select id="ideaListSort">
              ${Object.keys(IDEA_LIST_SORTS).map((value) =>
                `<option value="${value}" ${value === this._ideaListSort ? "selected" : ""}>${{
                  manual: t("Manuell"), priority: t("Priorität"),
                  oldest: t("Älteste zuerst"), newest: t("Neueste zuerst"),
                }[value]}</option>`
              ).join("")}
            </select>
          </label>
          <div id="categoryPanels"></div>
        </div>

        <!-- Mindmap Modal Layer (3/4 Screen Popup) -->
        <div class="mindmap-modal-backdrop" id="mindmapModal" style="display: none;">
          <div class="mindmap-modal-content">
            <button class="mindmap-modal-close" id="closeMindmapModalBtn" title="${t("Mindmap schließen (ESC)")}">✕</button>
            <brainstorm-mindmap-card id="popupMindmap" style="width: 100%; height: 100%; display: flex; flex: 1; min-height: 0;"></brainstorm-mindmap-card>
          </div>
        </div>

        <!-- Action Dialog Modal (Mushroom Style) -->
        <div class="action-dialog-backdrop" id="cardDialog" style="display: none;">
          <div class="action-dialog-box" id="cardDialogBox" role="dialog" aria-labelledby="cardDialogTitle">
            <div class="action-dialog-header">
              <div class="action-dialog-title" id="cardDialogTitle">${t("Titel")}</div>
              <button class="action-dialog-close" id="cardDialogCloseBtn" title="${t("Schließen (ESC)")}">✕</button>
            </div>
            <div class="action-dialog-body" id="cardDialogBody"></div>
          </div>
        </div>

        <!-- Apple Reminders Style Context Menu Modal -->
        <div class="apple-menu-backdrop" id="appleContextMenu" style="display: none;">
          <div class="apple-menu-card" id="appleMenuCard">
            <div class="apple-menu-header">
              <span class="apple-menu-headline">${t("Aktionen für Notiz")}</span>
              <span class="apple-menu-item-text" id="appleMenuTitle"></span>
            </div>
            <div class="apple-menu-actions" id="appleMenuActions"></div>
          </div>
        </div>
      </ha-card>
    `;

    // Static event listeners attached ONCE
    const inputEl = this.shadowRoot.getElementById("ideaInput");
    const sendBtn = this.shadowRoot.getElementById("sendBtn");
    const viewToggleBtn = this.shadowRoot.getElementById("viewToggleBtn");
    const mindmapModal = this.shadowRoot.getElementById("mindmapModal");
    const closeMindmapModalBtn = this.shadowRoot.getElementById("closeMindmapModalBtn");
    const popupMindmap = this.shadowRoot.getElementById("popupMindmap");
    const cardDialog = this.shadowRoot.getElementById("cardDialog");
    const cardDialogCloseBtn = this.shadowRoot.getElementById("cardDialogCloseBtn");
    const appleContextMenu = this.shadowRoot.getElementById("appleContextMenu");

    if (cardDialogCloseBtn) {
      cardDialogCloseBtn.addEventListener("click", () => this._closeDialog());
    }
    const speechBtn = this.shadowRoot.getElementById("speechBtn");
    if (speechBtn) speechBtn.addEventListener("click", () => this._openSpeech());
    if (cardDialog) {
      cardDialog.addEventListener("click", (e) => {
        if (e.target === cardDialog) this._closeDialog();
      });
    }
    if (appleContextMenu) {
      appleContextMenu.addEventListener("click", (e) => {
        if (e.target === appleContextMenu) this._closeContextMenu();
      });
    }

    const ideaListSort = this.shadowRoot.getElementById("ideaListSort");
    ideaListSort.addEventListener("change", () => {
      this._ideaListSort = ideaListSort.value;
      try {
        localStorage.setItem(this._ideaListSortStorageKey, this._ideaListSort);
      } catch {
        // Keep the selected order for the current card.
      }
      this._lastUpdated = null;
      this._updateContent();
    });

    const headerStatsBtn = this.shadowRoot.getElementById("headerStatsBtn");
    if (headerStatsBtn) {
      headerStatsBtn.addEventListener("click", () => this._openStatistics());
    }

    const cardColorModeBtn = this.shadowRoot.getElementById("cardColorModeBtn");
    if (cardColorModeBtn) {
      cardColorModeBtn.addEventListener("click", () => {
        this._colorMode = this._colorMode === "theme" ? "multicolor" : "theme";
        try {
          localStorage.setItem("brainstorm_color_mode", this._colorMode);
        } catch {}
        cardColorModeBtn.innerHTML = this._colorMode === "theme" ? "🎨" : "🌈";
        cardColorModeBtn.title = this._colorMode === "theme"
          ? t("Farbmodus: Theme-Farben aktiv (Klicken für Bunt)")
          : t("Farbmodus: Bunt aktiv (Klicken für Theme-Farben)");
        cardColorModeBtn.setAttribute("aria-label", cardColorModeBtn.title);
        this._lastColorMode = null; // Force re-render
        this._lastUpdated = null;
        this._updateContent();
      });
    }

    const openMindmapModal = () => {
      if (!mindmapModal) return;
      mindmapModal.style.display = "flex";
      if (popupMindmap && this._hass) {
        if (typeof popupMindmap.setConfig === "function") {
          popupMindmap.setConfig({ height: "100%", is_popup: true, color_mode: this._colorMode, level: this._config.level });
        }
        popupMindmap.hass = this._hass;
        setTimeout(() => {
          if (typeof popupMindmap._centerLayout === "function") {
            popupMindmap._centerLayout(true);
          }
        }, 80);
      }
    };

    const closeMindmapModal = () => {
      if (mindmapModal) {
        mindmapModal.style.display = "none";
      }
    };

    if (viewToggleBtn) {
      viewToggleBtn.addEventListener("click", openMindmapModal);
    }

    if (closeMindmapModalBtn) {
      closeMindmapModalBtn.addEventListener("click", closeMindmapModal);
    }

    if (mindmapModal) {
      mindmapModal.addEventListener("click", (e) => {
        if (e.target === mindmapModal) {
          closeMindmapModal();
        }
      });
    }

    this._setupCategoryTabs();

    if (sendBtn && inputEl) {
      sendBtn.addEventListener("click", () => this._submitIdea());
      inputEl.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          this._submitIdea();
        }
      });
    }

    this._updateContent();
  }

  // Beginners and normal users see fewer controls; CSS hides them by data-lvl
  _applyLevel(sensor = this._getSensorEntity()) {
    this._level = uiLevel(this._config, sensor);
    if (this.getAttribute("data-level") !== this._level) this.setAttribute("data-level", this._level);
    return this._level;
  }

  _orderIdeaGroup(ideas, knownIdeas, collapsedIds, listCategory) {
    const ids = new Set(ideas.map((idea) => idea.id));
    const childrenByParent = new Map();
    const roots = [];
    for (const idea of ideas) {
      if (ids.has(idea.parent_id)) {
        if (!childrenByParent.has(idea.parent_id)) childrenByParent.set(idea.parent_id, []);
        childrenByParent.get(idea.parent_id).push(idea);
      } else {
        roots.push(idea);
      }
    }

    const rows = [];
    const append = (idea, nested, candidateParentId = null) => {
      const parentTask = knownIdeas.get(idea.parent_id);
      const children = childrenByParent.get(idea.id) || [];
      const collapsed = children.length > 0 && collapsedIds.has(idea.id);
      rows.push({
        ...idea, parentTask, nested, listCategory,
        isSubtask: Boolean(parentTask),
        candidateParentId,
        childCount: children.length,
        collapsed,
      });
      if (!collapsed) children.forEach((child) => append(child, true));
    };
    let previousRoot = null;
    for (const root of roots) {
      append(root, false, previousRoot);
      if (!knownIdeas.has(root.parent_id)) previousRoot = root.id;
    }
    return rows;
  }

  _renderCompletedSummary(ideasList, completedIdeas, completedCount) {
    ideasList.insertAdjacentHTML("afterend", `
      <section class="category-list completed-summary" aria-labelledby="completedHeading">
        <header class="category-heading">
          <h2 id="completedHeading">${t("Erledigt")}</h2>
          <span class="category-count">${completedCount}</span>
          <button type="button" class="category-control" id="showCompletedBtn" aria-label="${t("Erledigte Ideen anzeigen")}" title="${t("Erledigte Ideen anzeigen")}"><ha-icon icon="mdi:arrow-right" aria-hidden="true"></ha-icon></button>
        </header>
        <ul class="completed-preview">
          ${completedIdeas.slice(0, 3).map((idea) => `<li><span aria-hidden="true">✓</span><span>${formatText(idea.text)}</span></li>`).join("")}
        </ul>
      </section>`);
    this.shadowRoot.getElementById("showCompletedBtn").addEventListener("click", () => this._selectCategory("__completed__"));
  }

  _updateContent() {
    try {
      if (!this._shadowRootReady()) return;

      const card = this.shadowRoot.querySelector("ha-card");
      const rowActions = ["inline", "menu"].includes(this._config.row_actions) ? this._config.row_actions : "auto";
      card.classList.toggle("compact-mode", this._config.compact_mode === true);
      for (const mode of ["auto", "inline", "menu"]) card.classList.toggle(`row-actions-${mode}`, mode === rowActions);

      const sensorEntity = this._getSensorEntity();
      if (!sensorEntity) return;
      this._applyLevel(sensorEntity);

      const attributes = sensorEntity.attributes || {};
      // The public privacy sensor arrives before the signed-in user's tasks.
      if (attributes.privacy && !Array.isArray(attributes.ideas)) return;
      const currentSensorUpdated = sensorEntity.last_updated;
      const catSelectEl = this.shadowRoot.getElementById("catSelect");
      const isSelectActive = catSelectEl && (this.shadowRoot.activeElement === catSelectEl || document.activeElement === catSelectEl);

      const alexaInfo = this._getLastAlexaInfo();
      const currentAlexaKey = alexaInfo ? `${alexaInfo.entityId}_${alexaInfo.name}_${alexaInfo.state}` : "";

      // If neither the sensor nor the selected category nor color mode nor alexa changed, skip DOM re-render entirely
      if (
        this._lastUpdated === currentSensorUpdated &&
        this._lastCategory === this._selectedCategory &&
        this._lastColorMode === this._colorMode &&
        this._lastAlexaKey === currentAlexaKey
      ) {
        return;
      }

      // If user is currently picking a category from the dropdown, don't interrupt them
      if (isSelectActive && this._lastUpdated !== null && this._lastAlexaKey === currentAlexaKey) {
        return;
      }

      const previousCategory = this._lastCategory;
      const categories = attributes.categories || ["Inbox"];
      this._privacyAttributes = attributes.privacy ? attributes : null;
      const allActiveIdeas = attributes.ideas || [];
      const activeIdeas = this._applyShareFilter(allActiveIdeas);
      const completedIdeas = this._applyShareFilter(attributes.completed_ideas || []);
      const completedCount = attributes.completed_count || completedIdeas.length || 0;
      const countOpenByCategory = (ideas) => {
        const counts = new Map();
        for (const idea of ideas) {
          if (idea.snoozed_until) continue;
          counts.set(idea.category, (counts.get(idea.category) || 0) + 1);
        }
        return counts;
      };
      const counts = countOpenByCategory(activeIdeas);
      const allCounts = activeIdeas === allActiveIdeas ? counts : countOpenByCategory(allActiveIdeas);
      const hideEmptyCategories = this._rawConfig?.hide_empty_categories !== undefined
        ? this._config.hide_empty_categories
        : attributes.hide_empty_categories === undefined || attributes.hide_empty_categories === true;
      const visibleCategories = hideEmptyCategories
        ? categories.filter((category) => (attributes.category_counts?.[category] ?? allCounts.get(category) ?? 0) > 0)
        : categories;
      this._checkSavedCategory(visibleCategories, completedCount > 0, attributes.category_renames || {});
      const isCompletedView = this._selectedCategory === "__completed__";
      const allCategoriesView = this._selectedCategory === "all";
      const activeCount = activeIdeas.reduce((total, idea) => total + Number(!idea.snoozed_until), 0);
      this._lastUpdated = currentSensorUpdated;
      this._lastCategory = this._selectedCategory;
      this._lastColorMode = this._colorMode;
      this._lastAlexaKey = currentAlexaKey;

    // 1. Update Title, Badge, Last Alexa and Controls
    const titleEl = this.shadowRoot.getElementById("cardTitle");
    if (titleEl) {
      titleEl.textContent = this._config.title !== undefined ? this._config.title : "Brainstorm Hub";
      titleEl.title = titleEl.textContent;
    }

    this.shadowRoot.getElementById("logoWrap").style.display = this._config.show_logo !== false ? "flex" : "none";

    const badgeEl = this.shadowRoot.getElementById("badgeCount");
    if (badgeEl) {
      badgeEl.style.display = this._config.show_badge === true ? "inline-flex" : "none";
      if (completedCount > 0) {
        badgeEl.textContent = t("{active} aktiv • {done} erledigt", { active: activeCount, done: completedCount });
      } else {
        badgeEl.textContent = t("{count} Ideen", { count: activeCount });
      }
    }

    const lastAlexaWrap = this.shadowRoot.getElementById("lastAlexaWrap");
    if (lastAlexaWrap) {
      if (this._config.show_last_alexa === true && alexaInfo && alexaInfo.name) {
        lastAlexaWrap.style.display = "inline-flex";
        const label = this._escapeHtml(t("Zuletzt aktive Alexa: {name} (Klicken für Details)", { name: alexaInfo.name }));
        lastAlexaWrap.innerHTML = `
          <button type="button" class="last-alexa-badge" title="${label}" aria-label="${label}">
            <span class="alexa-badge-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor">
                <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5-3c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
              </svg>
            </span>
            <span class="alexa-badge-name">${this._escapeHtml(alexaInfo.name)}</span>
          </button>
        `;
        const badgeInner = lastAlexaWrap.querySelector(".last-alexa-badge");
        if (badgeInner) {
          badgeInner.addEventListener("click", (e) => {
            e.stopPropagation();
            this._openEntityMoreInfo(alexaInfo.entityId);
          });
        }
      } else {
        lastAlexaWrap.style.display = "none";
        lastAlexaWrap.innerHTML = "";
      }
    }

    const cardColorModeBtn = this.shadowRoot.getElementById("cardColorModeBtn");
    if (cardColorModeBtn) {
      cardColorModeBtn.style.display = this._config.show_color_toggle === true ? "flex" : "none";
      cardColorModeBtn.innerHTML = this._colorMode === "theme" ? "🎨" : "🌈";
      cardColorModeBtn.title = this._colorMode === "theme"
        ? t("Farbmodus: Theme-Farben aktiv (Klicken für Bunt)")
        : t("Farbmodus: Bunt aktiv (Klicken für Theme-Farben)");
      cardColorModeBtn.setAttribute("aria-label", cardColorModeBtn.title);
    }

    const viewToggleBtn = this.shadowRoot.getElementById("viewToggleBtn");
    if (viewToggleBtn) {
      viewToggleBtn.style.display = this._config.show_mindmap_button === true ? "flex" : "none";
    }

    const inputSection = this.shadowRoot.querySelector(".input-section");
    if (inputSection) {
      inputSection.style.display = this._config.show_quick_input === true ? "block" : "none";
    }

    const listSearch = this.shadowRoot.getElementById("listSearch");
    if (listSearch) {
      listSearch.style.display = this._config.show_search === false ? "none" : "flex";
    }
    this.shadowRoot.getElementById("listSearchToggle").hidden = this._config.show_search === false;

    // 2. Update Select Dropdown and Input Placeholder
    this._setupMicButton();
    this._setupSearch();
    const ideaInput = this.shadowRoot.getElementById("ideaInput");
    if (ideaInput && this.shadowRoot.activeElement !== ideaInput) {
      if (this._selectedCategory && this._selectedCategory !== "all" && this._selectedCategory !== "__completed__") {
        ideaInput.placeholder = t('Notiz in "{category}" verfassen...', { category: this._selectedCategory });
      } else {
        ideaInput.placeholder = t("Neue Idee …");
      }
    }

    if (catSelectEl) {
      if (!isSelectActive) {
        const currentVal = catSelectEl.value;
        const options = [t("Auto (Erkennen)"), ...categories.map((category) => category + linkedListSign(sensorEntity, category))];
        if (catSelectEl.options.length !== options.length ||
            options.some((label, index) => catSelectEl.options[index].textContent !== label)) {
          catSelectEl.innerHTML = options.map((label, index) => {
            const value = index === 0 ? "auto" : categories[index - 1];
            return `<option value="${this._escapeHtml(value)}">${this._escapeHtml(label)}</option>`;
          }).join("");
          catSelectEl.value = categories.includes(currentVal) ? currentVal : "auto";
        }
      }
      if (previousCategory !== this._selectedCategory) {
        catSelectEl.value = allCategoriesView || isCompletedView ? "auto" : this._selectedCategory;
      }
    }

    const scrollTop = previousCategory === this._selectedCategory
      ? this.shadowRoot.getElementById("ideasList")?.scrollTop || 0 : 0;
    const outerScroll = previousCategory === this._selectedCategory ? this._scrollParents() : [];
    const focusedList = this.shadowRoot.activeElement?.closest(".category-list-toggle")?.dataset.category;
    this.shadowRoot.querySelector(".touch-drag-ghost")?.remove();
    const ideasList = this._renderCategoryTabs(sensorEntity, visibleCategories, counts, activeCount, completedCount);

    // 4. Update Filtered Ideas List with Subtask Hierarchy
    let filteredIdeas = isCompletedView
      ? completedIdeas
      : allCategoriesView
      ? activeIdeas
      : activeIdeas.filter((idea) => idea.category === this._selectedCategory);

    const searching = this._searchActive();
    // Notes put off until a later day wait folded at the end, a search still finds them
    const snoozedIds = new Set(isCompletedView ? [] : filteredIdeas.filter((i) => i.snoozed_until).map((i) => i.id));
    const snoozedCount = snoozedIds.size;
    if (snoozedCount && !searching && !this._showSnoozed) {
      filteredIdeas = filteredIdeas.filter((i) => !snoozedIds.has(i.id) && !snoozedIds.has(i.parent_id));
    }
    if (searching) filteredIdeas = this._applySearch(filteredIdeas);
    const sortedView = this._ideaListSort !== "manual" && !isCompletedView;
    const sortLabel = this.shadowRoot.querySelector(".idea-list-sort");
    if (sortLabel) sortLabel.style.display = isCompletedView ? "none" : "";
    if (sortedView && this._ideaListSort === "priority") {
      const rank = (idea) => IDEA_PRIORITY_RANK.get(String(idea.priority || "").toLowerCase()) ?? 2;
      filteredIdeas = [...filteredIdeas].sort((a, b) => rank(a) - rank(b));
    } else if (sortedView) {
      const direction = this._ideaListSort === "newest" ? -1 : 1;
      const dateKey = (idea) => {
        const timestamp = Date.parse(idea.created_at);
        return Number.isFinite(timestamp) ? timestamp * direction : Infinity;
      };
      filteredIdeas = [...filteredIdeas].sort((a, b) => dateKey(a) - dateKey(b) || 0);
    }
    if (this._myDayOnly && !isCompletedView) {
      // Picked notes with their parents for context, morning first, evening last
      const hits = this._searchHits;
      filteredIdeas = this._applySearch(filteredIdeas, true)
        .map((idea, index) => [idea, index])
        .sort((a, b) => myDayRank(a[0]) - myDayRank(b[0]) || a[1] - b[1])
        .map(([idea]) => idea);
      if (searching && hits) this._searchHits = new Set([...this._searchHits].filter((id) => hits.has(id)));
    }

    const limit = this._config.max_items;
    if (limit > 0) {
      filteredIdeas = filteredIdeas.slice(0, limit);
    }

    const knownIdeas = new Map((isCompletedView ? completedIdeas : activeIdeas).map((idea) => [idea.id, idea]));
    // Mein Tag keeps its morning-to-evening order across categories.
    const showGrid = allCategoriesView && !this._myDayOnly;
    const groups = showGrid ? new Map(categories.map((category) => [category, []])) : new Map([[null, filteredIdeas]]);
    if (showGrid) {
      for (const idea of filteredIdeas) {
        const category = idea.category || "Inbox";
        if (!groups.has(category)) groups.set(category, []);
        groups.get(category).push(idea);
      }
    }
    const collapsedLists = this._collapsedCategoryLists(searching);
    const collapsedSubtasks = searching ? new Set() : this._collapsedIds();
    const lists = [...groups].filter(([, ideas]) => ideas.length).map(([category, ideas]) => {
      const folded = showGrid && collapsedLists.has(category);
      return {
        category,
        count: ideas.length,
        folded,
        rows: folded ? [] : this._orderIdeaGroup(ideas, knownIdeas, collapsedSubtasks, category),
      };
    });
    const orderedIdeas = lists.flatMap(({ rows }) => rows);
    const empty = showGrid ? lists.length === 0 : orderedIdeas.length === 0;
    this._renderShareFilter(attributes, showGrid ? lists : [], searching);
    this._ideasById = Object.fromEntries(orderedIdeas.map((item) => [item.id, item]));
    ideasList.classList.toggle("has-category-grid", showGrid);
    this._renderLinkedListHint();
    if (showGrid && !searching && this._config.show_categories === true && completedIdeas.length) {
      this._renderCompletedSummary(ideasList, completedIdeas, completedCount);
    }
    if (ideasList) {
      const welcome = empty && !searching && !isCompletedView
        && this._selectedCategory === "all" && activeIdeas.length === 0 && completedIdeas.length === 0;
      if (welcome) {
        this._showOnboarding(ideasList, "welcome", attributes);
      } else if (empty) {
        ideasList.innerHTML = `
          <div class="empty-state">
            ${
              searching
                ? t("Nichts gefunden für „{query}“.", { query: this._escapeHtml(this._searchQuery.trim()) })
                : isCompletedView
                ? t("Keine erledigten Ideen vorhanden.")
                : this._selectedCategory === "all"
                ? t("✨ Noch keine aktiven Ideen. Tippe oben eine Idee ein oder sprich mit Alexa!")
                : t('Keine Ideen in der Kategorie "{category}".', { category: this._escapeHtml(this._selectedCategory) })
            }
          </div>
        `;
        this._renderSnoozedToggle(ideasList, snoozedCount, searching);
      } else {
        const canEdit = this._config.allow_edit === true && !isCompletedView;
        const canDelete = this._config.allow_delete === true;
        const showSource = this._config.show_source_icons === true;
        const showTime = this._config.show_timestamps === true;
        const aiSensor = this._getSensorEntity();
        const aiSubtasks = Boolean(aiSensor && aiSensor.attributes && aiSensor.attributes.ai_subtasks);
        this._aiSubtasks = aiSubtasks;
        this._choreops = (aiSensor && aiSensor.attributes && aiSensor.attributes.choreops) || null;
        this._bring = (aiSensor && aiSensor.attributes && aiSensor.attributes.bring) || null;

        const voting = (aiSensor && aiSensor.attributes && aiSensor.attributes.voting) || {};
        const me = this._currentUserId();
        const numbers = isCompletedView ? new Map() : numberLabels(activeIdeas);
        const ruleNow = new Date();
        let rowIndex = 0;
        const renderRow = (item) => {
            const idx = rowIndex++;

            const isSub = item.isSubtask === true;
            // Without privacy, every idea has full access as before
            const itemEdit = canEdit && item.access !== "view";
            const itemDelete = canDelete && (!item.access || item.access === "owner");
            const rule = !isCompletedView && this._rules.length ? ruleFor(item, this._rules, ruleNow) : null;
            const itemColor = rule && rule.color ? rule.color : this._getCategoryColor(item.category);
            return `
            <div class="idea-item ${isSub ? "is-subtask" : ""} ${item.nested ? "nested-subtask" : ""} ${isCompletedView ? "completed" : ""} ${item.snoozed_until ? "is-snoozed" : ""} ${(searching || (this._myDayOnly && !isCompletedView)) && !this._searchHits.has(item.id) ? "search-context" : ""}${rule && rule.color ? " rule-hit" : ""}" data-id="${this._escapeHtml(item.id)}" data-idx="${idx}" data-drop-label="${t("Unteraufgabe")}" style="--item-cat-color: ${itemColor};">
              ${!isCompletedView && itemEdit && !sortedView ? `<span class="drag-handle" title="${t("Halten & Ziehen zum Sortieren oder Unteraufgabe zuordnen")}" data-id="${this._escapeHtml(item.id)}">⠿</span>` : ""}
              <button 
                class="check-btn ${isCompletedView || (item.habit && item.habit.today) ? "checked" : ""}" 
                title="${isCompletedView ? t("Wieder als aktiv markieren") : item.habit ? (item.habit.today ? t("Heute erledigt – nochmal tippen nimmt es zurück") : t("Für heute abhaken, die Gewohnheit bleibt")) : t("Als erledigt markieren")}" 
                data-id="${this._escapeHtml(item.id)}"
                data-completed="${isCompletedView ? "true" : "false"}"
                ${!isCompletedView && item.habit ? `data-habit-today="${item.habit.today ? "true" : "false"}"` : ""}
                ${item.access === "view" ? "disabled" : ""}
              >${isCompletedView || (item.habit && item.habit.today) ? "✓" : ""}</button>
              <div class="idea-content">
                <div class="idea-text" title="${itemEdit ? t("Klicken zum Bearbeiten (Lange drücken für Kontextmenü)") : ""}" data-id="${this._escapeHtml(item.id)}" style="${itemEdit ? "" : "cursor: default;"}">
                  ${isSub ? `<span class="subtask-indicator" title="${t("Unteraufgabe")}">↳</span>` : ""}${numbers.has(item.id) ? `<span class="idea-number">${numbers.get(item.id)}</span> ` : ""}${rule && rule.icon ? `<span class="rule-icon" title="${this._escapeHtml(rule.name)}">${this._escapeHtml(rule.icon)}</span> ` : ""}${formatText(item.text)}
                </div>
                ${item.description ? `<div class="idea-description" title="${t("Antippen zum Auf- und Zuklappen")}" data-id="${this._escapeHtml(item.id)}">${formatText(item.description)}</div>` : ""}
                ${item.result ? `<div class="idea-result" title="${t("Ergebnis")}">${formatText(item.result)}</div>` : ""}
                ${item.callout ? `<div class="idea-callout" title="${t("Callout")}">💬 ${formatText(item.callout)}</div>` : ""}
                <div class="idea-meta">
                  ${isSub ? `<span class="subtask-badge" title="${t("Unteraufgabe")}">${t("Unteraufgabe")}</span>` : ""}
                  <span class="category-tag ${itemEdit ? "clickable" : ""}" title="${itemEdit ? t("Kategorie ändern") : t("Kategorie")}" data-id="${this._escapeHtml(item.id)}" data-cat="${this._escapeHtml(item.category)}" style="color: ${this._getCategoryColor(item.category)}; background: color-mix(in srgb, ${this._getCategoryColor(item.category)} 12%, var(--secondary-background-color, rgba(0,0,0,0.06))); border: 1px solid color-mix(in srgb, ${this._getCategoryColor(item.category)} 25%, transparent);"><ha-icon icon="${this._getCategoryIcon(item.category)}" style="--mdc-icon-size: 11px; width: 11px; height: 11px; margin-right: 3px; display: inline-flex; align-items: center; vertical-align: middle;"></ha-icon>${this._escapeHtml(item.category)}${linkedListMark(sensorEntity, item.category)}</span>
                  ${this._getPriorityBadge(item.priority, item.id)}
                  ${item.due ? this._formatDueBadge(item.due) : ""}${calendarBadge(item)}${repeatBadge(item)}${myDayBadge(item)}${snoozeBadge(item)}${isCompletedView ? "" : habitBadge(item)}${choreopsBadge(item)}${choreopsRewardBadge(item)}${bringBadge(item)}
                  ${this._formatTargetBadges(item)}
                  ${this._formatShareBadge(item)}
                  ${this._formatAuthorBadge(item)}
                  ${item.childCount
                    ? `<button class="collapse-btn collapse-chip ${item.collapsed ? "is-collapsed" : ""}" title="${item.collapsed ? t("Unteraufgaben ausklappen") : t("Unteraufgaben einklappen")}" aria-expanded="${item.collapsed ? "false" : "true"}" data-id="${this._escapeHtml(item.id)}"><span class="collapse-arrow">${item.collapsed ? "▸" : "▾"}</span>${progressBadge(item) || `<span class="collapse-count">${item.childCount}</span>`}</button>`
                    : progressBadge(item)}
                  ${markerBadges(item)}
                  ${isCompletedView ? "" : voteBadge(item, voting, me)}${reactionBadges(item, me)}${commentBadge(item)}
                  ${blockedBadge(item)}
                  ${item.frame ? `<span class="frame-chip" title="${t("Rahmen")}">▢ ${this._escapeHtml(item.frame)}</span>` : ""}
                  ${attachmentBadge(item)}
                  ${inProgressBadge(item)}
                  ${timeBadge(item)}
                  ${showSource ? `${this._getSourceBadge(item.source, item.device)}` : ""}
                  ${showSource && showTime ? `<span>•</span>` : ""}
                  ${showTime ? `<span>${this._formatTime(item.created_at)}</span>` : ""}
                </div>
              </div>
              <div class="item-actions${itemEdit && !isCompletedView ? " has-more" : ""}">
                ${
                  itemEdit
                    ? isSub
                      ? `<button class="indent-btn outdent-btn" title="${t("Ausrücken (zu Hauptaufgabe)")}" data-id="${this._escapeHtml(item.id)}" data-action="outdent">↰</button>`
                      : item.candidateParentId
                      ? `<button class="indent-btn do-indent-btn" title="${t("Unter vorherige Aufgabe einrücken")}" data-id="${this._escapeHtml(item.id)}" data-parent-id="${this._escapeHtml(item.candidateParentId)}" data-action="indent">↳</button>`
                      : ""
                    : ""
                }
                ${item.bring_list && !isCompletedView ? `<button class="bring-btn" title="${t("Bring-Nachricht senden")}" data-id="${this._escapeHtml(item.id)}">🛒</button>` : ""}
                ${itemEdit && !isSub && !isCompletedView ? `<button class="branch-btn" title="${t("Unteridee anlegen")}" data-id="${this._escapeHtml(item.id)}">🌿</button>` : ""}
                ${itemEdit && aiSubtasks && !isSub && !isCompletedView ? `<button class="suggest-btn" title="${t("Unteraufgaben von der KI vorschlagen lassen")}" data-id="${this._escapeHtml(item.id)}">✨</button>` : ""}
                ${itemEdit ? `<button class="edit-btn" title="${t("Bearbeiten")}" data-id="${this._escapeHtml(item.id)}">✎</button>` : ""}
                ${itemDelete ? `<button class="delete-btn" title="${t("Löschen")}" data-id="${this._escapeHtml(item.id)}">✕</button>` : ""}
                ${itemEdit && !isCompletedView ? `<button class="more-btn" title="${t("Aktionen")}" aria-label="${t("Aktionen")}" aria-haspopup="menu" data-id="${this._escapeHtml(item.id)}">⋯</button>` : ""}
              </div>
            </div>
          `;
        };
        ideasList.innerHTML = showGrid ? `<div class="category-grid" id="categoryGrid">${lists.map(({ category, count, folded, rows }, index) => `
          <section class="category-list" aria-labelledby="category-heading-${index}">
            <h2 class="category-list-title" id="category-heading-${index}">
              <button type="button" class="category-heading category-list-toggle" data-category="${this._escapeHtml(category)}"
                aria-expanded="${!folded}" aria-controls="category-rows-${index}"
                style="--category-accent: ${this._escapeHtml(this._getCategoryColor(category))};">
                <ha-icon class="category-icon" icon="${this._escapeHtml(this._getCategoryIcon(category))}" aria-hidden="true"></ha-icon>
                <span class="category-name">${this._escapeHtml(category)}${linkedListMark(sensorEntity, category)}</span>
                <span class="category-count">${count}</span>
                <ha-icon class="category-chevron" icon="mdi:chevron-down" aria-hidden="true"></ha-icon>
              </button>
            </h2>
            <div class="category-rows" id="category-rows-${index}" ${folded ? "hidden" : ""}>${rows.map(renderRow).join("")}</div>
          </section>`).join("")}</div>` : orderedIdeas.map(renderRow).join("");
        ideasList.querySelectorAll(".category-list-toggle").forEach((button) => {
          button.addEventListener("click", () => {
            this._setCategoryListsFolded([button.dataset.category], button.getAttribute("aria-expanded") === "true", searching);
          });
          if (button.dataset.category === focusedList) button.focus({ preventScroll: true });
        });
        if (!isCompletedView && activeIdeas.some(hasSampleTag)) this._showOnboarding(ideasList, "samples", attributes);
        this._renderSnoozedToggle(ideasList, snoozedCount, searching);

        // Reactions switch your own, − and + change your points
        ideasList.querySelectorAll("[data-react]").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            this._react(btn.getAttribute("data-id"), btn.getAttribute("data-react"));
          });
        });
        ideasList.querySelectorAll("[data-vote]").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            this._vote(btn.getAttribute("data-id"), Number(btn.getAttribute("data-vote")));
          });
        });
        ideasList.querySelectorAll("[data-habit]").forEach((btn) => {
          const open = (e) => {
            e.stopPropagation();
            const sensorNow = this._getSensorEntity();
            const idea = sensorNow && (sensorNow.attributes.ideas || []).find((i) => i.id === btn.getAttribute("data-habit"));
            if (idea) this._showHabit(idea);
          };
          btn.addEventListener("click", open);
          btn.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(e); } });
        });
        ideasList.querySelectorAll("[data-comment]").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const sensorNow = this._getSensorEntity();
            const all = sensorNow ? [...(sensorNow.attributes.ideas || []), ...(sensorNow.attributes.completed_ideas || [])] : [];
            const idea = all.find((i) => i.id === btn.getAttribute("data-comment"));
            if (idea) this._showComments(idea);
          });
        });

        // Attach item button listeners
        ideasList.querySelectorAll(".check-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            const id = btn.getAttribute("data-id");
            const wasCompleted = btn.getAttribute("data-completed") === "true";
            const habitToday = btn.getAttribute("data-habit-today");
            if (habitToday !== null) {
              // A habit is ticked off for today only and stays in the list
              this._hass.callService("brainstorm", "update_idea", { id, habit_done: habitToday !== "true" })
                .catch((err) => console.error("Failed to tick off habit", err));
            } else if (wasCompleted) {
              this._uncompleteIdea(id);
            } else {
              this._completeIdea(id);
            }
          });
        });

        ideasList.querySelectorAll(".indent-btn").forEach((btn) => {
          btn.addEventListener("click", async (e) => {
            e.stopPropagation();
            if (!canEdit) return;
            const id = btn.getAttribute("data-id");
            const action = btn.getAttribute("data-action");
            const parentId = btn.getAttribute("data-parent-id") || "";
            try {
              await this._hass.callService("brainstorm", "update_idea", {
                id: id,
                parent_id: action === "indent" ? parentId : "",
              });
            } catch (err) {
              console.error("Failed to indent/outdent idea", err);
            }
          });
        });

        ideasList.querySelectorAll(".edit-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            if (!canEdit) return;
            const id = btn.getAttribute("data-id");
            const item = activeIdeas.find((i) => i.id === id);
            if (item) this._editIdea(id, item.text, item.category, item.priority, item.parent_id);
          });
        });

        ideasList.querySelectorAll(".idea-text").forEach((el) => {
          el.addEventListener("click", (e) => {
            if (e.target.closest("a")) return;
            if (!canEdit) return;
            const id = el.getAttribute("data-id");
            if (isCompletedView) return;
            const item = activeIdeas.find((i) => i.id === id);
            if (item) this._editIdea(id, item.text, item.category, item.priority, item.parent_id);
          });
        });

        ideasList.querySelectorAll(".prio-tag").forEach((el) => {
          el.addEventListener("click", (e) => {
            e.stopPropagation();
            const id = el.getAttribute("data-id");
            const currentPrio = el.getAttribute("data-prio") || "medium";
            if (id && canEdit) this._toggleItemPriority(id, currentPrio);
          });
        });

        ideasList.querySelectorAll(".category-tag.clickable").forEach((el) => {
          el.addEventListener("click", () => {
            if (!canEdit) return;
            const id = el.getAttribute("data-id");
            const currentCat = el.getAttribute("data-cat");
            const item = activeIdeas.find((i) => i.id === id);
            this._changeCategory(id, currentCat, item ? item.text : "");
          });
        });

        ideasList.querySelectorAll(".branch-btn").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const item = activeIdeas.find((i) => i.id === btn.getAttribute("data-id"));
            if (item) this._showAddSubtaskDialog(item);
          });
        });

        ideasList.querySelectorAll(".suggest-btn").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const item = activeIdeas.find((i) => i.id === btn.getAttribute("data-id"));
            if (item) this._showSubtaskSuggestions(item);
          });
        });

        // The ring of a note without subtasks moves on by a quarter
        ideasList.querySelectorAll(".progress-badge:not(.progress-auto)").forEach((el) => {
          el.addEventListener("click", async (e) => {
            e.stopPropagation();
            const item = activeIdeas.find((i) => i.id === el.dataset.id);
            if (!item || item.access === "view" || this._config.allow_edit === false) return;
            try {
              await this._hass.callService("brainstorm", "update_idea", { id: item.id, progress: nextProgress(item.progress) });
            } catch (err) {
              console.error("Failed to set the progress", err);
            }
          });
        });

        ideasList.querySelectorAll(".attachment-badge").forEach((el) => {
          el.addEventListener("click", (e) => {
            e.stopPropagation();
            this._showAttachments(el.dataset.id);
          });
        });

        ideasList.querySelectorAll(".idea-description").forEach((el) => {
          el.addEventListener("click", (e) => {
            if (e.target.closest("a")) return;
            e.stopPropagation();
            el.classList.toggle("expanded");
          });
        });

        ideasList.querySelectorAll(".collapse-btn").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            this._toggleCollapsed(btn.getAttribute("data-id"));
          });
        });

        ideasList.querySelectorAll(".bring-btn").forEach((btn) => {
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const item = this._ideasById[btn.getAttribute("data-id")];
            if (item) this._openBringMenu(item);
          });
        });

        ideasList.querySelectorAll(".delete-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            const id = btn.getAttribute("data-id");
            this._deleteIdea(id);
          });
        });

        // 5. Context Menu (Long-press on Touch / Right-click on Desktop)
        if (canEdit && !isCompletedView) {
          ideasList.querySelectorAll(".idea-item").forEach((el) => {
            const id = el.getAttribute("data-id");
            const idx = parseInt(el.getAttribute("data-idx"), 10);
            const item = orderedIdeas[idx];
            if (!item || item.access === "view") return;

            let prevTop = null;
            if (item.candidateParentId) {
              prevTop = orderedIdeas.find((i) => i.id === item.candidateParentId);
            } else if (item.isSubtask && item.parentTask) {
              prevTop = item.parentTask;
            }
            const prev = orderedIdeas[idx - 1];
            const next = orderedIdeas[idx + 1];
            const prevItem = prev?.listCategory === item.listCategory ? prev : null;
            const nextItem = next?.listCategory === item.listCategory ? next : null;

            // The ⋯ button holds the row's actions on phones and narrow cards
            const moreBtn = el.querySelector(".more-btn");
            if (moreBtn) {
              moreBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                this._openContextMenu(item, prevTop, nextItem, prevItem, activeIdeas);
              });
            }

            // Desktop Right-Click
            el.addEventListener("contextmenu", (e) => {
              e.preventDefault();
              this._openContextMenu(item, prevTop, nextItem, prevItem, activeIdeas);
            });

            // Mobile Long-Press (~420ms)
            let longPressTimer = null;
            let touchStartX = 0;
            let touchStartY = 0;
            let touchMoved = false;

            el.addEventListener(
              "touchstart",
              (e) => {
                if (e.target.closest("button") || e.target.closest("a") || e.target.closest(".drag-handle") || e.target.closest(".category-tag") || e.target.closest(".prio-tag")) return;
                touchMoved = false;
                touchStartX = e.touches[0].clientX;
                touchStartY = e.touches[0].clientY;
                longPressTimer = setTimeout(() => {
                  if (!touchMoved) {
                    if (navigator.vibrate) navigator.vibrate(35);
                    this._openContextMenu(item, prevTop, nextItem, prevItem, activeIdeas);
                  }
                }, 420);
              },
              { passive: true }
            );

            el.addEventListener(
              "touchmove",
              (e) => {
                if (!longPressTimer) return;
                const dx = Math.abs(e.touches[0].clientX - touchStartX);
                const dy = Math.abs(e.touches[0].clientY - touchStartY);
                if (dx > 8 || dy > 8) {
                  touchMoved = true;
                  clearTimeout(longPressTimer);
                }
              },
              { passive: true }
            );

            el.addEventListener("touchend", () => {
              if (longPressTimer) clearTimeout(longPressTimer);
            });
            el.addEventListener("touchcancel", () => {
              if (longPressTimer) clearTimeout(longPressTimer);
            });
          });

          // 6. Desktop HTML5 Drag & Drop
          ideasList.querySelectorAll(".drag-handle").forEach((handle) => {
            const itemEl = handle.closest(".idea-item");
            if (!itemEl) return;
            handle.addEventListener("mousedown", () => {
              itemEl.setAttribute("draggable", "true");
            });
            handle.addEventListener("mouseup", () => {
              itemEl.removeAttribute("draggable");
            });
          });

          ideasList.querySelectorAll(".idea-item").forEach((itemEl) => {
            itemEl.addEventListener("dragstart", (e) => {
              const id = itemEl.getAttribute("data-id");
              itemEl.classList.add("is-dragging");
              e.dataTransfer.effectAllowed = "move";
              e.dataTransfer.setData("text/plain", id);
            });

            itemEl.addEventListener("dragend", () => {
              itemEl.removeAttribute("draggable");
              itemEl.classList.remove("is-dragging");
              ideasList.querySelectorAll(".idea-item").forEach((el) => {
                el.classList.remove("drop-target-above", "drop-target-below", "drop-target-subtask");
              });
            });

            itemEl.addEventListener("dragover", (e) => {
              e.preventDefault();
              const draggingEl = ideasList.querySelector(".idea-item.is-dragging");
              if (!draggingEl || draggingEl === itemEl) return;

              const rect = itemEl.getBoundingClientRect();
              const offsetY = e.clientY - rect.top;
              const offsetX = e.clientX - rect.left;

              itemEl.classList.remove("drop-target-above", "drop-target-below", "drop-target-subtask");

              // Subtask drag: dragged towards the right on a top-level item
              if (offsetX > rect.width * 0.35 && !itemEl.classList.contains("is-subtask")) {
                itemEl.classList.add("drop-target-subtask");
              } else if (offsetY < rect.height / 2) {
                itemEl.classList.add("drop-target-above");
              } else {
                itemEl.classList.add("drop-target-below");
              }
              e.dataTransfer.dropEffect = "move";
            });

            itemEl.addEventListener("dragleave", () => {
              itemEl.classList.remove("drop-target-above", "drop-target-below", "drop-target-subtask");
            });

            itemEl.addEventListener("drop", (e) => {
              e.preventDefault();
              const mode = itemEl.classList.contains("drop-target-subtask") ? "subtask"
                : itemEl.classList.contains("drop-target-above") ? "above"
                : itemEl.classList.contains("drop-target-below") ? "below" : null;
              itemEl.classList.remove("drop-target-above", "drop-target-below", "drop-target-subtask");
              if (mode) this._dropIdea(e.dataTransfer.getData("text/plain"), itemEl.dataset.id, mode);
            });
          });

          // 7. Mobile Touch Drag & Drop on Handle
          let activeTouch = null;
          let ghostEl = null;
          let currentTargetEl = null;
          let currentMode = null;

          ideasList.querySelectorAll(".drag-handle").forEach((handle) => {
            handle.addEventListener(
              "touchstart",
              (e) => {
                const touch = e.touches[0];
                const itemEl = handle.closest(".idea-item");
                if (!itemEl) return;
                const id = handle.getAttribute("data-id");

                activeTouch = {
                  id: id,
                  itemEl: itemEl,
                  startX: touch.clientX,
                  startY: touch.clientY,
                };
                itemEl.classList.add("is-dragging");
                if (navigator.vibrate) navigator.vibrate(25);
              },
              { passive: false }
            );
          });

          ideasList.addEventListener(
            "touchmove",
            (e) => {
              if (!activeTouch) return;
              e.preventDefault();
              const touch = e.touches[0];

              if (!ghostEl) {
                ghostEl = document.createElement("div");
                ghostEl.className = "touch-drag-ghost";
                ghostEl.textContent = `⠿ ${activeTouch.itemEl.querySelector(".idea-text")?.textContent?.trim() || t("Notiz")}`;
                this.shadowRoot.appendChild(ghostEl);
              }
              ghostEl.style.left = `${touch.clientX + 10}px`;
              ghostEl.style.top = `${touch.clientY - 25}px`;

              ghostEl.style.display = "none";
              const targetNode = this.shadowRoot.elementFromPoint(touch.clientX, touch.clientY);
              ghostEl.style.display = "flex";

              const hitItem = targetNode ? targetNode.closest(".idea-item") : null;

              ideasList.querySelectorAll(".idea-item").forEach((el) => {
                el.classList.remove("drop-target-above", "drop-target-below", "drop-target-subtask");
              });

              if (hitItem && hitItem !== activeTouch.itemEl) {
                currentTargetEl = hitItem;
                const rect = hitItem.getBoundingClientRect();
                const offsetX = touch.clientX - rect.left;
                const offsetY = touch.clientY - rect.top;

                if (offsetX > rect.width * 0.35 && !hitItem.classList.contains("is-subtask")) {
                  hitItem.classList.add("drop-target-subtask");
                  currentMode = "subtask";
                } else if (offsetY < rect.height / 2) {
                  hitItem.classList.add("drop-target-above");
                  currentMode = "above";
                } else {
                  hitItem.classList.add("drop-target-below");
                  currentMode = "below";
                }
              } else {
                currentTargetEl = null;
                currentMode = null;
              }
            },
            { passive: false }
          );

          const endTouchDrag = (event) => {
            if (!activeTouch) return;

            ghostEl?.remove();
            ghostEl = null;
            activeTouch.itemEl.classList.remove("is-dragging");

            if (event.type === "touchend" && currentTargetEl && currentMode) {
              if (navigator.vibrate) navigator.vibrate(currentMode === "subtask" ? 35 : 25);
              this._dropIdea(activeTouch.id, currentTargetEl.dataset.id, currentMode);
            }

            ideasList.querySelectorAll(".idea-item").forEach((el) => {
              el.classList.remove("drop-target-above", "drop-target-below", "drop-target-subtask");
            });

            activeTouch = null;
            currentTargetEl = null;
            currentMode = null;
          };

          ideasList.addEventListener("touchend", endTouchDrag);
          ideasList.addEventListener("touchcancel", endTouchDrag);
        }
      }
    }
    ideasList.scrollTop = scrollTop;
    // The grid list has no height limit, so the page scrolls instead of the list;
    // rebuilding it would otherwise throw the page back to the top.
    outerScroll.forEach(({ el, top }) => { if (el.scrollTop !== top) el.scrollTop = top; });
    this._applySelectionMode();
  } catch (err) {
    console.error("Brainstorm card _updateContent error:", err);
  }
}

  _scrollParents() {
    const result = [];
    let node = this;
    while (node) {
      if (node.nodeType === 1 && node.scrollTop > 0) result.push({ el: node, top: node.scrollTop });
      node = node.assignedSlot || node.parentElement || (node.getRootNode && node.getRootNode().host) || null;
    }
    const root = document.scrollingElement;
    if (root && root.scrollTop > 0 && !result.some(({ el }) => el === root)) result.push({ el: root, top: root.scrollTop });
    return result;
  }

  _shadowRootReady() {
    return this.shadowRoot && this.shadowRoot.getElementById("ideaInput") !== null;
  }

  getCardSize() {
    return 4;
  }
}

class BrainstormCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = { ...BRAINSTORM_CARD_DEFAULTS };
    this._hass = null;
    this._form = null;
  }

  connectedCallback() {
    window.addEventListener("keydown", this._onKeyDown);
    this._render();
  }

  setConfig(config) {
    this._config = {
      ...BRAINSTORM_CARD_DEFAULTS,
      ...(config || {}),
    };
    if (this._form) {
      this._form.schema = this._getSchema();
      this._form.data = this._config;
      if (this._hass) this._form.hass = this._hass;
    } else {
      this._render();
    }
  }

  set hass(hass) {
    setLanguage(hass);
    this._hass = hass;
    if (this._form) {
      this._form.hass = hass;
      this._form.schema = this._getSchema();
    } else if (this.shadowRoot && !this._form) {
      this._render();
    }
  }

  _escapeHtml(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  _getCategoryOptions() {
    const defaultList = ["Inbox"];
    const categories = [];
    const sensorName = (this._config && this._config.sensor) || "sensor.brainstorm_ideen_ubersicht";
    if (this._hass && this._hass.states && this._hass.states[sensorName]) {
      const stateObj = this._hass.states[sensorName];
      if (stateObj.attributes && Array.isArray(stateObj.attributes.categories)) {
        stateObj.attributes.categories.forEach((c) => {
          if (!categories.includes(c)) categories.push(c);
        });
      }
    }
    defaultList.forEach((c) => {
      if (!categories.includes(c)) categories.push(c);
    });
    if (this._config && this._config.default_category && this._config.default_category !== "all" && !categories.includes(this._config.default_category)) {
      categories.push(this._config.default_category);
    }

    const icons = {
      inbox: "📥",
      smarthome: "🔷",
      "haus & garten": "🟢",
      haus: "🟢",
      garten: "🟢",
      projekte: "🟣",
      alltag: "🟡",
      brainstorm: "🔮",
      ideen: "🌸",
      einkauf: "🍊",
      finanzen: "🪙",
      familie: "❤️",
      arbeit: "💼",
      gesundheit: "🍏",
    };

    return [
      { value: "all", label: t("🌟 Alle Kategorien (Standard)") },
      ...categories.map((c) => {
        const icon = icons[c.toLowerCase()] || "🏷️";
        return { value: c, label: `${icon} ${c}` };
      }),
    ];
  }

  _getSchema() {
    const catOptions = this._getCategoryOptions();
    return [
      {
        name: "title",
        label: t("Kartentitel"),
        default: "Brainstorm Hub",
        selector: { text: {} },
      },
      {
        name: "sensor",
        label: t("Sensor-Entität"),
        default: "sensor.brainstorm_ideen_ubersicht",
        selector: { entity: { domain: ["sensor"] } },
      },
      {
        name: "level",
        label: t("Bedienstufe dieser Karte"),
        default: "auto",
        selector: {
          select: {
            mode: "dropdown",
            options: ["auto", "beginner", "normal", "pro"].map((value) => ({ value, label: levelLabel(value) })),
          },
        },
      },
      {
        name: "row_actions",
        label: t("Knöpfe in den Zeilen"),
        default: "auto",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "auto", label: t("Automatisch: Handy ⋯, Maus beim Darüberfahren") },
              { value: "inline", label: t("Immer alle Knöpfe zeigen") },
              { value: "menu", label: t("Immer nur ⋯") },
            ],
          },
        },
      },
      {
        name: "show_last_alexa",
        label: t("Zuletzt aktive Alexa (Last Alexa) anzeigen"),
        default: false,
        selector: { boolean: {} },
      },
      {
        name: "last_alexa_entity",
        label: t("Last Alexa Entität (Echo / Sensor)"),
        default: "sensor.last_alexa",
        selector: { entity: { domain: ["sensor", "media_player"] } },
      },
      {
        name: "color_mode",
        label: t("Standard-Farbmodus"),
        default: "theme",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "theme", label: t("🎨 Theme-Farben (Dynamisch nach Home Assistant Theme)") },
              { value: "multicolor", label: t("🌈 Bunt (Multicolor-Kategoriefarben)") },
            ],
          },
        },
      },
      {
        name: "default_category",
        label: t("Standard-Filterkategorie beim Öffnen"),
        default: "all",
        selector: {
          select: {
            mode: "dropdown",
            custom_value: true,
            options: catOptions,
          },
        },
      },
      {
        name: "max_items",
        label: t("Maximale Notizenanzahl (0 = Unbegrenzt)"),
        default: 0,
        selector: { number: { min: 0, max: 200, mode: "box" } },
      },
      {
        name: "show_quick_input",
        label: t("Schnelleingabe-Feld für neue Notizen anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_mic",
        label: t("Mikrofon im Schnelleingabe-Feld anzeigen (nur über HTTPS)"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_search",
        label: t("Suchfeld über der Liste anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_categories",
        label: t("Kategorie-Tabs anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "hide_empty_categories",
        label: t("Kategorien ohne Notizen (0) ausblenden"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "compact_mode",
        label: t("Kompakte Zeilenhöhe (mehr Aufgaben auf einen Blick)"),
        default: false,
        selector: { boolean: {} },
      },
      {
        name: "show_badge",
        label: t("Zähler-Badge im Header anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_logo",
        label: t("Logo im Header anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_mindmap_button",
        label: t("Mindmap-Schaltfläche (🧠) im Header anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_color_toggle",
        label: t("Farbmodus-Umschalter (🎨/🌈) im Header anzeigen"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_source_icons",
        label: t("Quellen-Icons anzeigen (Alexa, Assist, Handy, Dashboard)"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "show_timestamps",
        label: t("Relative Zeitangaben anzeigen (z.B. 'vor 5 Min.')"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "allow_edit",
        label: t("Bearbeiten von Notizen erlauben (Klick & Stift-Icon)"),
        default: true,
        selector: { boolean: {} },
      },
      {
        name: "allow_delete",
        label: t("Löschen von Notizen erlauben (✕-Schaltfläche)"),
        default: true,
        selector: { boolean: {} },
      },
    ];
  }

  async _render() {
    if (!this.shadowRoot) return;

    if (window.loadCardHelpers) {
      try {
        const helpers = await window.loadCardHelpers();
        if (helpers && helpers.createCardElement) {
          await helpers.createCardElement({ type: "entities", entities: [] });
        }
      } catch {}
    }

    if (this._form) {
      this._form.data = this._config;
      this._form.schema = this._getSchema();
      if (this._hass) this._form.hass = this._hass;
      return;
    }

    this.shadowRoot.innerHTML = `
      <style>
        .editor-container {
          display: flex;
          flex-direction: column;
          gap: 14px;
          padding: 8px 0;
          font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif);
        }
        .editor-header {
          display: flex;
          align-items: center;
          gap: 10px;
          padding-bottom: 10px;
          border-bottom: 1px solid var(--divider-color, rgba(0,0,0,0.12));
          color: var(--primary-text-color, #212121);
          font-weight: 600;
          font-size: 1.05rem;
        }
        .editor-header img {
          width: 26px;
          height: 26px;
          object-fit: contain;
        }
        .fallback-container {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .fallback-row {
          display: flex;
          flex-direction: column;
          gap: 4px;
        }
        .fallback-label {
          font-size: 0.85rem;
          font-weight: 500;
          color: var(--secondary-text-color, #757575);
        }
        .fallback-input, .fallback-select {
          padding: 8px 12px;
          border-radius: 8px;
          border: 1px solid var(--divider-color, #ccc);
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color, #000);
          font-size: 0.9rem;
        }
      </style>
      <div class="editor-container">
        <div class="editor-header">
          <img src="${BULB_URL}" alt="Brainstorm" onerror="this.style.display='none'" />
          <span>${t("Brainstorm Hub – Visuelle Kartenkonfiguration")}</span>
        </div>
        <div id="formContainer"></div>
      </div>
    `;

    const formContainer = this.shadowRoot.getElementById("formContainer");

    if (customElements.get("ha-form")) {
      const form = document.createElement("ha-form");
      form.hass = this._hass;
      form.data = this._config;
      form.schema = this._getSchema();
      form.computeLabel = (s) => s.label || s.name;
      form.computeHelper = (s) => s.helper || "";
      form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        if (!ev.detail || !ev.detail.value) return;
        this._config = {
          ...this._config,
          ...ev.detail.value,
        };
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: this._config },
            bubbles: true,
            composed: true,
          })
        );
      });
      formContainer.appendChild(form);
      this._form = form;
    } else {
      this._renderFallback(formContainer);
    }
  }

  _renderFallback(container) {
    container.innerHTML = `
      <div class="fallback-container">
        <div class="fallback-row">
          <label class="fallback-label">${t("Kartentitel")}</label>
          <input class="fallback-input" id="fbTitle" type="text" value="${this._escapeHtml(this._config.title || 'Brainstorm Hub')}" />
        </div>
        <div class="fallback-row">
          <label class="fallback-label">${t("Sensor-Entität")}</label>
          <input class="fallback-input" id="fbSensor" type="text" value="${this._config.sensor || 'sensor.brainstorm_ideen_ubersicht'}" />
        </div>
        <div class="fallback-row">
          <label class="fallback-label" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
            <input type="checkbox" id="fbShowLastAlexa" ${this._config.show_last_alexa ? 'checked' : ''} />
            <span>${t("Zuletzt aktive Alexa (Last Alexa) anzeigen")}</span>
          </label>
        </div>
        <div class="fallback-row">
          <label class="fallback-label">${t("Last Alexa Entität")}</label>
          <input class="fallback-input" id="fbLastAlexaEntity" type="text" value="${this._config.last_alexa_entity || 'sensor.last_alexa'}" />
        </div>
        <div class="fallback-row">
          <label class="fallback-label">${t("Standard-Filterkategorie beim Öffnen")}</label>
          <select class="fallback-select" id="fbDefaultCat">
            ${this._getCategoryOptions().map(o => `<option value="${this._escapeHtml(o.value)}" ${(this._config.default_category || 'all') === o.value ? 'selected' : ''}>${this._escapeHtml(o.label)}</option>`).join("")}
          </select>
        </div>
        <div class="fallback-row">
          <label class="fallback-label">${t("Farbmodus")}</label>
          <select class="fallback-select" id="fbColorMode">
            <option value="theme" ${(this._config.color_mode || 'theme') === 'theme' ? 'selected' : ''}>${t("🎨 Theme-Farben")}</option>
            <option value="multicolor" ${this._config.color_mode === 'multicolor' ? 'selected' : ''}>${t("🌈 Bunt (Multicolor)")}</option>
          </select>
        </div>
        <div class="fallback-row">
          <label class="fallback-label" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
            <input type="checkbox" id="fbHideEmpty" ${this._config.hide_empty_categories ? 'checked' : ''} />
            <span>${t("Kategorien ohne Notizen (0) ausblenden")}</span>
          </label>
        </div>
        <div class="fallback-row">
          <label class="fallback-label" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
            <input type="checkbox" id="fbShowLogo" ${this._config.show_logo !== false ? 'checked' : ''} />
            <span>${t("Logo im Header anzeigen")}</span>
          </label>
        </div>
        <div class="fallback-row">
          <label class="fallback-label" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
            <input type="checkbox" id="fbCompactMode" ${this._config.compact_mode ? 'checked' : ''} />
            <span>${t("Kompakte Zeilenhöhe (mehr Aufgaben auf einen Blick)")}</span>
          </label>
        </div>
      </div>
    `;
    const fbTitle = container.querySelector("#fbTitle");
    const fbSensor = container.querySelector("#fbSensor");
    const fbShowLastAlexa = container.querySelector("#fbShowLastAlexa");
    const fbLastAlexaEntity = container.querySelector("#fbLastAlexaEntity");
    const fbDefaultCat = container.querySelector("#fbDefaultCat");
    const fbColorMode = container.querySelector("#fbColorMode");
    const fbHideEmpty = container.querySelector("#fbHideEmpty");
    const fbShowLogo = container.querySelector("#fbShowLogo");
    const fbCompactMode = container.querySelector("#fbCompactMode");

    const emitChange = () => {
      this._config = {
        ...this._config,
        title: fbTitle ? fbTitle.value : this._config.title,
        sensor: fbSensor ? fbSensor.value : this._config.sensor,
        show_last_alexa: fbShowLastAlexa ? fbShowLastAlexa.checked : Boolean(this._config.show_last_alexa),
        last_alexa_entity: fbLastAlexaEntity ? fbLastAlexaEntity.value : this._config.last_alexa_entity,
        default_category: fbDefaultCat ? fbDefaultCat.value : this._config.default_category,
        color_mode: fbColorMode ? fbColorMode.value : this._config.color_mode,
        hide_empty_categories: fbHideEmpty ? fbHideEmpty.checked : Boolean(this._config.hide_empty_categories),
        show_logo: fbShowLogo ? fbShowLogo.checked : Boolean(this._config.show_logo !== false),
        compact_mode: fbCompactMode ? fbCompactMode.checked : Boolean(this._config.compact_mode),
      };
      this.dispatchEvent(
        new CustomEvent("config-changed", {
          detail: { config: this._config },
          bubbles: true,
          composed: true,
        })
      );
    };

    if (fbTitle) fbTitle.addEventListener("input", emitChange);
    if (fbSensor) fbSensor.addEventListener("input", emitChange);
    if (fbShowLastAlexa) fbShowLastAlexa.addEventListener("change", emitChange);
    if (fbLastAlexaEntity) fbLastAlexaEntity.addEventListener("input", emitChange);
    if (fbDefaultCat) fbDefaultCat.addEventListener("change", emitChange);
    if (fbColorMode) fbColorMode.addEventListener("change", emitChange);
    if (fbHideEmpty) fbHideEmpty.addEventListener("change", emitChange);
    if (fbShowLogo) fbShowLogo.addEventListener("change", emitChange);
    if (fbCompactMode) fbCompactMode.addEventListener("change", emitChange);
  }
}

if (!customElements.get("brainstorm-card-editor")) {
  customElements.define("brainstorm-card-editor", BrainstormCardEditor);
}

if (!customElements.get("brainstorm-card")) {
  customElements.define("brainstorm-card", BrainstormCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "brainstorm-card")) {
  window.customCards.push({
    type: "brainstorm-card",
    name: "Brainstorm Card",
    preview: true,
    description: t("Moderne Schnellerfassung und Themen-Filter für Brainstorm Hub"),
    documentationURL: "https://github.com/nukleuz80/ha_brainstorm",
  });
}

console.info(
  "%c BRAINSTORM-CARD %c v2.0.0-beta.74 ",
  "color: #07070e; background: #00f5ff; font-weight: bold; border-radius: 4px 0 0 4px; padding: 2px 4px;",
  "color: #ffffff; background: #9d4edd; font-weight: bold; border-radius: 0 4px 4px 0; padding: 2px 4px;"
);
