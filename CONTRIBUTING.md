# Home Assistant Development Standards & Guidelines

This project strictly adheres to the official Home Assistant developer documentation and standards as specified at [contributors.home-assistant.io](https://contributors.home-assistant.io/).

## 1. Code Style & Standards
- **Typing**: Always include `from __future__ import annotations` at the top of every Python file. Use strict, modern type hints (`dict[str, Any]`, `list[str]`, `Callable[[], None]`, `Awaitable[None]`).
- **Formatting**: Follow PEP 8 and Home Assistant conventions (conforming to `ruff` / `black`, 88 char line length, double quotes, standard import sorting: stdlib -> 3rd-party -> homeassistant -> relative local imports).
- **Asynchronous Execution**: Never run blocking operations inside the main event loop. All I/O, storage calls, and heavy computations must use `asyncio` or be offloaded via `await hass.async_add_executor_job(...)`.

## 2. Integration Architecture
- **Manifest (`manifest.json`)**:
  - Maintain complete metadata (`integration_type`, `iot_class`, `documentation`, `issue_tracker`, `codeowners`, `single_config_entry: true` if applicable).
- **Config Flow & Options Flow**:
  - Implement configuration flows inheriting from `config_entries.ConfigFlow` and `config_entries.OptionsFlowWithConfigEntry` (or `OptionsFlow`).
  - Never hardcode user-facing texts; manage all schema labels, error messages, and descriptions via `strings.json` and `translations/{lang}.json`.
  - Use `async_show_menu` for multi-step configuration tasks.
- **Entity Platform Design**:
  - Always enable `_attr_has_entity_name = True`.
  - Assign deterministic, unique identifiers via `_attr_unique_id`.
  - Provide complete device information via `device_info = DeviceInfo(...)`.
  - Leverage `_attr_translation_key` for entity naming and states.
- **Data Storage & State Management**:
  - Persist integration state through `homeassistant.helpers.storage.Store`.
  - Never modify files inside `custom_components/` at runtime. User data lives strictly in `/config/` or `.storage/`.
- **Exception Handling & Logging**:
  - Use `_LOGGER = logging.getLogger(__name__)`.
  - Raise standard exceptions (`HomeAssistantError`, `ConfigEntryNotReady`, `ServiceValidationError`) from `homeassistant.exceptions`.
  - Do not use bare `except:` or swallow exceptions silently.

## 3. Frontend & Custom Cards
- Follow official Home Assistant Lovelace Custom Card specifications:
  - Register components with `customElements.define(...)`.
  - Implement `setConfig`, `getCardSize`, and `getStubConfig`.
  - Use official theme CSS custom properties (`var(--primary-color)`, `var(--card-background-color)`, `var(--primary-text-color)`, etc.) to support both light and dark themes seamlessly.
  - Ensure full responsiveness on mobile screens (responsive wraps, minimum touch target sizes).

## 4. Versioning, Releases & Documentation Maintenance
- **Synchronized Versioning**: Versions across all touchpoints (`manifest.json`, `brainstorm-card.js`, `lovelace_resources`, `lovelace.yaml`, and Git tags) must strictly match and be bumped consistently on every feature or bugfix release.
- **Repository README (`README.md`, `README_de.md`)**: the landing page, kept short and searchable.
  - Full documentation lives in `wiki/` (German and English page pairs). The workflow `wiki.yml` publishes it to the GitHub wiki on every push to `main`; `tests/test_wiki.py` checks links and language pairs. Edit the wiki only there, never in the GitHub web editor.
  - The complete version history lives in `CHANGELOG.md` and `CHANGELOG_de.md`; the READMEs show the latest five versions.
  - Maintain an exhaustive, professional, and clear project description.
  - Document all supported voice command variants (Alexa Dialog, Alexa Direct, Assist Sentences, To-do list intents).
  - Include up-to-date installation instructions for both the Marketplace (HACS) and manual methods, card configuration, and screenshots.
  - Keep release notes clear and informative for users.
- **Videos** (`tools/video`): Each storyboard `script_*.py` lists the README and wiki sections it shows in `COVERS`. On every release, check whether the change touches one of them; if so, update the scenes, rebuild with `build.py <script>` and attach the new MP4 to the release. Videos are never committed, only attached to GitHub releases, and the docs link to the release asset. English terms in the narration get phonemes in `tools/video/pron.py`; check new ones with `ph.py` and `saytest.py`.

## 7. Add a Language

A new language can arrive in three steps, each useful by itself. Tests run over all listed languages and report anything that is missing.

1. **Interface:** Add `custom_components/brainstorm/translations/<code>.json` and a dictionary in `custom_components/brainstorm/cards/translations/<code>.json`. Register the locale in `brainstorm-i18n.js`. Use the same stable keys as `en.json`; a missing translation shows the English text. Keep existing keys when changing wording.
2. **Input:** Add `custom_components/brainstorm/languages/<code>.py` with a `PACK`, using `en.py` as the model, and list it in `languages/__init__.py`. It holds the rules for short tasks, dates and priorities, the category words, all spoken texts and the Alexa voice model.
3. **Voice:** Add `examples/custom_sentences/<code>/brainstorm.yaml` and `examples/intent_script.<code>.yaml`, and update the language table in both READMEs.

Without a pack, a language keeps text as it is, with a capital first letter, and answers in English. Stored category names are never translated, and new standard categories only apply to a new installation.

