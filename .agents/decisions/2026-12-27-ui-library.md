---
status: accepted
created: 2026-12-27
last_updated: 2026-12-27
---

# Decision — one small file for each interface part

## Decision

The user approved a shared interface library on 2026-12-27 ("mình muốn code phải dễ sửa và dễ đọc", "đề xuất của bạn ổn nhưng các file kia sẽ phình nên có thể chia nhỏ hơn, ví dụ ui của các cái gì là 1 file"). No framework and no build step: the page keeps loading plain scripts and style sheets.

| Rule | Promise |
|---|---|
| L1 | Each interface part has its own small file in `share/ui/`: `<part>.css`, and `<part>.js` next to it when it has markup or behaviour. A file holds one part only. |
| L2 | The look of a part is written only in its file. A page or a card places parts (size, padding, text size, grid, order); it does not change their colour, border, shadow or kind of type. A variation that a page needs is a named state in the file of the part. |
| L3 | Every page loads the parts, the chat too. |
| L4 | Repeated behaviour is written once: show and hide a secret, a status line, a list of durations, sending a form (lock, send, report). |
| L5 | Each card of the chat has its own file in `chat/js/cards/`. |
| L6 | `scripts/checks/check-ui-parts.sh`, a step of Tier 1, fails when a page writes its own look for a part, a corner outside the scale, a select without the shared arrow or a password without the show button. |

## Parts

| Part | Files | Holds |
|---|---|---|
| Field | `field.css`, `field.js` | label with input, select, textarea; the select arrow; checkbox row |
| Secret field | `secret-field.css`, `secret-field.js` | a secret with one show/hide button |
| Button | `button.css` | main, quiet, danger, icon button |
| Status | `status.css`, `status.js` | one line for progress, success, warning, error |
| Note | `note.css` | small hint, empty state |
| Notice | `notice.css` | a tinted box with one message: neutral, success, warning, error |
| Tag | `tag.css` | small label |
| Fold | `fold.css` | a section that opens and closes |
| Card | `card.css` | framed block in a page or in the chat |
| Duration | `duration.js` | the list of time limits |
| Form request | `form-request.js` | lock the controls, send, show the error, unlock |

Colours, sizes, the corner scale and the reset stay in `share/base.css`. A corner with one value uses a step of that scale, `0`, `50%` or `inherit`:

| Step | Size | For |
|---|---|---|
| `--r-xs` | 6px | code, small marks |
| `--r-sm` | 10px | rows and small buttons inside a box |
| `--r-md` | 14px | fields, buttons, notices |
| `--r-lg` | 18px | cards inside a page, chat cards |
| `--r-xl` | 22px | page cards |
| `--r-2xl` | 26px | dialogs |
| `--r-full` | 999px | pills |

A shape with different corners, such as a chat bubble or a chart bar, writes its own values.

## Key card

The card shows the secret field and two buttons. Where the key may be used, where it is kept and for how long are in a closed section "Tùy chọn". Its closed line still says these three values, because the user must see what the key may be used for before giving it. The share card and the MCP card keep their scope and command in view for the same reason. All three cards use the same plain words ("Dùng cho", "nơi được phép dùng") in place of "phạm vi", "tập con" and "target".

When a bot proposes a time that is not in the list, the share card shows that time as chosen and sends it. Before, the card said "Theo khóa gốc" and sent nothing, and the server then used the proposed time anyway.

## Steps

1. The parts that the chat cards need, and the cards of the chat.
2. The other screens: vault, connections, profile, diary, usage, new group.
3. Remove what is left over; add the check of L6.
