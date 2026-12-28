---
status: accepted
created: 2026-12-28
last_updated: 2026-12-28
---

# Decision — the dark mode switch is an eclipse

## Decision

The user approved the prototype after several rounds ("oke lấy màu", "cho phép merge vào main nhé") and then its place in the app ("oke triển khai đi", 2026-12-28). The app holds the only copy, in `share/eclipse/`; the prototype page is gone.

| Rule | Promise |
|---|---|
| E1 | The switch in the menu and the switch on the vault gate are the same switch and always show the same state. The moon cat slides over the sun cat for dark, and away for light. |
| E2 | A change spreads from the pressed switch over the whole page. Streaks fly out and come to rest as stars; for light the stars and streaks return to the switch. |
| E3 | A second press during the change turns it round from where it is, without a jump back to the start. |
| E4 | A press on anything else during the change ends the change at once and reaches what is really under the pointer. |
| E5 | The dark page has stars behind everything. The sheet is slightly see-through in dark mode, so they show faintly there. A few glint three times, then all stand still. |
| E6 | With calm motion, from the app or from the system, the page changes at once and the stars stand still. The same holds in a browser without view transitions. |
| E7 | The chosen mode is kept for the next visit. |

`tests/test_webui_eclipse_rules.py` and `tests/test_webui_eclipse_presses.py` check these rules with real presses in a browser.

## Limits

- During the change, about one second, the browser sends no hover to the page, and text cannot be selected.
- On a slow machine the page ends the change at the first frame that comes later than two seconds after the last press.
- During the change a middle click does nothing, and the first turn of the wheel only ends the change.
- Text on the sheet keeps 4.5:1 also over a star. Text that lies on the sky itself, such as the names under the bots, can cross the 3 px core of a star.
- A new bot colour that arrives during the change is painted at once.
