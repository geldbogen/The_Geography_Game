# The Geography Game — Fix List (`agy-todo.md`)

Generated from repository audit. Right now the project is mid-migration from **Tkinter -> Dash**, which leaves neither frontend fully working, alongside core gameplay, data-pipeline, and test bugs.

---

## Suggested Order to Tackle This

1. **Decide frontend direction** — commit fully to Dash and remove/archive dead Tkinter code, or restore Tkinter first.
2. **Fix core backend + data pipeline** — `attack_backend`, `win_analysis`/`get_good_attribute`, border parsing, `Unknown_country`, `setup_data` null/`-1`/dedup/filtering/header fixes, and fix `pytest` so you have a safety net.
3. **Make one Dash game mode work end-to-end** — `number of countries`: map styling, click validation, modal buttons/closing, extra turns, reroll sync, and `dash_endscreen.py`.
4. **Wire up remaining game modes & clean up repo bloat** — continents, winning conditions, wormholes, session state, duplicated `pictures/`, and build artifacts.

---

## 1. Core Game Logic Bugs (Affect Both Frontends)

- [x] **1.1 Broken attack resolution (`attack_backend`)** — [`src/backend_game.py`](src/backend_game.py)
  - Fixed in PR #2 (`d513c0f`, commits `9fb1bdf` + `d6edafd`): `'hard defeat'` now claims `chosen_country_2`, `'loose'` transfers `chosen_country_1` to `chosen_country_2.owner` (ignoring `'Nobody'` and self-attacks), and edge cases are guarded. Covered by `tests/test_attack_backend.py`.
- [x] **1.2 `win_analysis` ignores `'hard defeat'` & `get_good_attribute` can crash or hang** — [`src/country.py#L111-L121`](src/country.py#L111-L121), [`src/player.py#L166-L196`](src/player.py#L166-L196)
  - ~~`Country.win_analysis()` drops `'hard defeat'` in `case _: pass`, counting dominant wins as `0`.~~ *(Fixed in PR #2, `d6edafd`.)*
  - ~~`Player.get_good_attribute()` loops forever if no remaining cluster passes the 25% + >=1 win filter.~~ *(Fixed: stops after 10 iterations; covered by `tests/test_player.py`.)*
  - ~~`Player.get_good_attribute()` divides by `number_of_all_possible_attacks` without checking for `0` (`ZeroDivisionError` if surrounded).~~ *(Fixed: defaults `probability` to `0.5` when `number_of_all_possible_attacks == 0`; covered by `tests/test_player.py`.)*
- [x] **1.3 11 false land borders from substring matching** — [`src/backend_game.py#L18-L45`](src/backend_game.py#L18-L45), [`src/setup_game.py#L24`](src/setup_game.py#L24)
  - Fixed by rewriting `data/important/country_borders.csv` to 304 exact `country_a,country_b` pairs (fixing the 7 duplicated col-0 names, `East Timor`, `Hong Kong[18]`, `Palestine[24]`, and the mislabeled `South Sudan` row; overseas `France–Brazil`, `France–Suriname`, and `France–Netherlands` borders intentionally excluded) and replacing both substring loops with `connect_neighboring_countries()`. Covered by `tests/test_country_borders.py` (33/33 passing).
- [ ] **1.4 `Unknown_country` leaks into the game & mutable defaults** — [`src/country.py#L138-L142`](src/country.py#L138-L142), [`src/backend_game.py#L21-L32`](src/backend_game.py#L21-L32), [`src/backend_game.py#L100-L144`](src/backend_game.py#L100-L144)
  - `Unknown_country` is instantiated with default `is_in_game=True` and `owner=mr_nobody`, so it lands in `all_countries_available`, gets appended *again* on every `BackendGame()` init (mutating the global default list), and can be randomly dealt as a player's starting country.
  - `mr_nobody` and `No_Data_Body` both use `name="Nobody"` ([`src/player.py#L211-L212`](src/player.py#L211-L212)), so `No_Data_Body` overwrites `mr_nobody` in `all_players["Nobody"]`.
- [ ] **1.5 Broken BFS distance methods & wrong global country list** — [`src/backend_game.py#L381-L445`](src/backend_game.py#L381-L445)
  - `find_distance` and `find_all_countries_with_max_distance_of_n` initialize `myset = set(country.name)` (a set of single letters, not `{country.name}`), crash with `IndexError` on disconnected graphs, and `find_all_countries_with_max_distance_of_n` returns prematurely on the first distance-`n` hit.
  - Several `BackendGame` methods (`find_top_n_countries`, `score`, BFS, wormholes) read global `all_countries_in_game` (which is empty in Dash) instead of `self.countries_in_game`.
- [x] **1.6 `is_end_only` categories aren't registered** — [`src/category.py#L77-L80`](src/category.py#L77-L80)
  - Fixed: `Category.__init__` now registers `dictionary_attribute_name_to_attribute[self.name] = [self]` before returning early, keeping `is_end_only` categories out of normal turn rolls while allowing direct lookup by name. Covered by `tests/test_category.py` (2/2 passing).

---

## 2. Dash Frontend (Incomplete & Buggy Flows)

- [ ] **2.1 Unowned countries lose their fill color** — [`src/assets/world_map_styling.js#L15-L20`](src/assets/world_map_styling.js#L15-L20)
  - Missing `else`: `'Nobody'` sets `fillColor = 'grey'`, then line 19 immediately overwrites it with `player_color_dict['Nobody']` (`undefined`).
- [ ] **2.2 Missing click & rule checks on the map** — [`src/dash_main_window.py#L31-L48`](src/dash_main_window.py#L31-L48), [`src/dash_main_window.py#L140-L191`](src/dash_main_window.py#L140-L191)
  - Players can attack their **own countries** and attack other players in **Peace Mode**.
  - Clicking a `rank == 0` country is blocked even when `treat_missing_data_as_bad=True`.
  - The header stays `"🌍 Geography Game 🗺️"` until the first click instead of showing round 1's attribute.
  - `Hong Kong`, `Macao`, and `Palestine` exist in [`src/country.py`](src/country.py) but are missing from [`src/assets/world_map.geojson`](src/assets/world_map.geojson) (unclickable); 9 GeoJSON features (`Andorra`, `Monaco`, `Vatican`, `'connection'`, etc.) aren't in the game.
- [ ] **2.3 Battle modal & turn progression bugs** — [`src/dash_popup_window.py#L212-L262`](src/dash_popup_window.py#L212-L262), [`src/dash_popup_extra_information_card.py#L16`](src/dash_popup_extra_information_card.py#L16)
  - On active categories, `guessed_correct_button` has **no text**, **replaces** the `"Continue Game"` button, and because `footer-buttons` is read back via `State`, it stays stuck as that blank extra-turn button for all remaining turns.
  - Closing the modal via Esc / outside click / `×` never runs `close_popup`, leaving `chosen_country_1`/`chosen_country_2` set so clicking again repeats the attack.
  - `'hard defeat'` and `'no data'`/`'draw'` don't grant an extra turn in Dash.
  - **No end screen**: `if game_should_end: pass` and [`src/dash_endscreen.py`](src/dash_endscreen.py) is empty.
  - `"See more on Wikipedia"` ignores `wiki_link` (does nothing) and passes a CSS dict to `size=` instead of `style=`.
  - Country A has no flag image in the modal; reroll counts start out of sync (`number_of_rounds // 3` displayed vs `3` on `Player`) and never refresh on turn changes.
  - Stray hardcoded `🇬🇶` emoji in `Category.replace_A_and_B_in_category_name` ([`src/category.py#L171`](src/category.py#L171)).
- [ ] **2.4 Setup screen options silently ignored or crashing** — [`src/dash_intro_app.py#L317-L443`](src/dash_intro_app.py#L317-L443), [`src/game_state.py`](src/game_state.py)
  - `continents`, `start-country="choose"`, and `wormhole-option` aren't wired up in Dash.
  - Winning conditions `"claim 2 countries"`, `"get gold"`, `"secret targets"`, `"secret attribute"`, and `"attribute"` are never initialized on `BackendGame` (crashing `check_if_game_should_end()` with `AttributeError`/`KeyError`), and `start_game` tries to read `end-attribute` / `reverse-attribute` from `ctx.states` without declaring them as `State(...)`.
  - Global `game_state.BACKEND_GAME` singleton breaks multi-tab/multi-user play, and reloading `/game` when `BACKEND_GAME` is `None` crashes.
  - Dead/broken callbacks (`initialize_game`, `navigate_back_to_setup`, `back_to_setup` reference non-existent IDs), Tailwind CDN JS URL passed to `external_stylesheets` ([`src/dash_intro_app.py#L16`](src/dash_intro_app.py#L16)), duplicate `@keyframes pulse` in [`src/assets/custom.css#L14-L44`](src/assets/custom.css#L14-L44), and no duplicate player-name validation.

---

## 3. Legacy Tkinter App (Currently Broken)

Decide whether to restore Tkinter or delete it once Dash reaches parity.

- [ ] **3.1 `setup_the_game()` signature mismatch** — [`src/intro_window.py#L322-L333`](src/intro_window.py#L322-L333) passes 11 arguments to `setup_the_game()`, which only accepts 4 ([`src/setup_game.py#L9-L13`](src/setup_game.py#L9-L13)).
- [ ] **3.2 Broken `main_window.py`** — [`src/main_window.py`](src/main_window.py) has `attack()` commented out, references undefined `get_country_by_position`/`green_image`/`greencountrydict` ([`src/image.py`](src/image.py) is all commented out), and calls old Tkinter signatures on `BackendGame.roll_a_new_attribute()` and `Category.replace_A_and_B_in_category_name()`.
- [ ] **3.3 Broken `endscreen.py`** — [`src/endscreen.py`](src/endscreen.py) crashes on `"get gold"` (calls `score()` instead of using `.gold`, `#L62-L66`), mismatches `"claim 2 countries"` vs `case "twocountriesclaimed":` (`#L267`), and pairs reversed countries with un-reversed scores (`#L118-L145`).

---

## 4. Data Pipeline & CSV Issues

- [ ] **4.1 Startup crash & sentinel ranking in `setup_data`** — [`src/setup_data.py#L39-L139`](src/setup_data.py#L39-L139)
  - When `treat_missing_data_as_bad=True`, `setup_data()` skips filtering out `null` and `-1.0`.
  - `Number of wiki-languages of the capital (higher is better).csv` has 4 playable countries with empty cells -> `float(None)` crashes `setup_all_data()`.
  - 6 `treat_missing_data_as_bad=True` CSVs (e.g., McDonald's: 83 countries, Books: 46) give `-1.0` sentinels real ranks instead of `rank = 0`.
- [ ] **4.2 Malformed CSVs & duplicate rows**
  - [`data/price of a mcdonalds menu in US$ (lower is better).csv#L1-L3`](<data/price of a mcdonalds menu in US$ (lower is better).csv#L1-L3>) starts with a blank line before its `0,1` header.
  - 2 CSVs ([`data/number of different plant species (higher is better).csv`](<data/number of different plant species (higher is better).csv>), [`data/number of total renewable water resources per capita (higher is better).csv`](<data/number of total renewable water resources per capita (higher is better).csv>)) have **no header row**, so Polars consumes #1 (`Brazil` and `Iceland`) as column headers and drops them.
  - **25 categories** have duplicate rows per country (e.g. *500 years dead women* in [`TODO.txt#L27`](TODO.txt#L27)), where later/worse rows silently overwrite earlier/better ones.
- [ ] **4.3 Rankings computed before filtering to playable countries** — [`src/setup_data.py#L109-L118`](src/setup_data.py#L109-L118)
  - **49 categories** have a non-playable entity (`World`, `Monaco`, `Greenland`, `Tuvalu`, `Pitcairn Islands`, etc.) at Rank #1, so no playable country has Rank #1, and tied values receive arbitrary distinct ranks.
- [ ] **4.4 Display text `(ERROR)`s, name collisions & portability**
  - **18 active categories** miss lookup in [`data/important/categoryname_to_displayed_sentences.csv`](data/important/categoryname_to_displayed_sentences.csv) (10 case mismatches, 8 missing entirely — causing `(ERROR)` in-game, including `number of different plant species` from [`TODO.txt`](TODO.txt)).
  - [`src/alternative_names.py#L13-L14`](src/alternative_names.py#L13-L14) maps `"Congo (DRC)"` under **both** `"Republic of the Congo"` and `"Democratic Republic of the Congo"`.
  - **200 of 291** CSV filenames in [`src/setup_data.py`](src/setup_data.py) don't match exact disk capitalization (works on Windows only; will crash on Linux/macOS/Docker).
  - Open data-quality items in [`TODO.txt`](TODO.txt): Turkey's most famous city is still `Edirne`; `Size of largest island` isn't active (`additional_information=False`, and the CSV lacks extra info columns); `Category.replace_A_and_B_in_category_name` and `dash_intro_app.py` use `.rstrip(".csv")` instead of `.removesuffix(".csv")`.

---

## 5. Tests, Dependencies & Repo Hygiene

- [ ] **5.1 Tests don't run or pass**
  - [`tests/test_setup_data.py`](tests/test_setup_data.py) calls `Country("Country1")` without required coordinate args, rebinds `global_definitions.all_countries_available` without updating `setup_data`'s reference, and asserts the wrong dict key (`'test'` vs `'for_testing_only/test.csv'`).
  - [`src/tests.py`](src/tests.py) executes `BackendGame` at import time before loading data (`IndexError`).
- [ ] **5.2 Out-of-sync `requirements.txt` & working-directory coupling**
  - [`requirements.txt`](requirements.txt) is missing `polars`, `dash`, and `dash-leaflet`, while listing unrelated Jupyter/IPython/pipreqs packages.
  - Relative `"data/..."` paths crash unless run from the repo root.
- [ ] **5.3 ~1.2 GB of repo bloat & dead files**
  - `pictures/` (519 MB) and `src/assets/pictures/` (536 MB) are full ~14,000-file duplicates of each other.
  - Committed build artifacts & backups: `start.exe` (50 MB), `build/` (72 MB), `map_backups/` (32 MB), `databackups/`, `.DS_Store`, and 3 backup GeoJSONs in `src/assets/`.
  - Unused/empty stubs: `app.py`, empty `backend/`/`frontend/`/`shared/` dirs, 0-byte `src/dash_endscreen.py`, `src/popup_window.py`, `src/world_app.py`, `src/world_app_3.py`, plus `src/quick_and_dirty_dash.py`, `src/solutionmaybe.py`, `src/help_analysis.py`, `src/check_for_missing_data_script.py`, and unwired `src/player_database.py`.

---

## Verification Notes

- CSVs, GeoJSON, and source files were verified statically with Python 3.9; the Python 3.12 environment with `polars`/`dash`/`pytest` was not executable in that shell.
- `tools/` scripts were not audited in detail.
