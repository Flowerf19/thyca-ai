---
status: accepted
created: 2026-12-25
last_updated: 2026-12-25
---

# Decision — what memory promises the user

## Decision

The architecture stays as in `2026-08-15-l2-hybrid-v1.md`: day files are the truth, `memory.sqlite` is an index, three ledgers and the shared profile. The user approved the list below on 2026-12-25 ("gom các cái cần sửa. rồi sửa luôn ở nhánh này"); M14 and the second sentence of M6 the same day, after a review ("chốt"). Lifetimes are those of `../plans/done/l2-memory-retrieval.md`; commit `c57c220` had shortened them without a decision.

`tests/test_memory_rules.py` checks each rule through a real app. Whoever changes a rule changes this table first, with the user's word; whoever changes only code leaves that file alone.

| Rule | Promise |
|---|---|
| M1 | A plain note is kept 30 days, a habit 90, an important note 180. |
| M2 | An open task never disappears by age. A closed one is kept 180 days after its last change. |
| M3 | A lasting fact about the user, told to one bot, is known to every bot after the next idle pass, and outlives its note. |
| M4 | What only one bot may know stays with that bot. |
| M5 | A newer fact takes the place of the one it contradicts. |
| M6 | Forgetting removes a fact from the notes, the shared profile and the search. A profile line that says the same in other words is named, so that it can be forgotten too. |
| M7 | A task can have a due date and one reminder time. Postponing changes the same task. |
| M8 | A task that is overdue or due within 7 days is always before the bot, however long nobody touched it. |
| M9 | Such a task is brought up at most once a day, over all bots, and only in a private talk with the user. |
| M10 | At the reminder time Thyca writes once in its own private chat, also when the model fails. If the program was off, the message comes at the next start and says that it is late. |
| M11 | A closed task reminds nobody. |
| M12 | The memory job reads the whole new part of a talk, however long it is. |
| M13 | When a long talk is shortened after a pause, a summary by the model stays in place of the old messages. |
| M14 | A talk that goes on without a pause is read while it goes on. The user never waits for it. |

## Technical choices, not promises

Late means 5 minutes or more. One message holds up to 20 tasks. The model has 60 seconds for a reminder, then a fixed sentence goes out. A failed profile merge waits 15 minutes, doubling up to a day.

## Known limits

- Reminders do not repeat. A daily one needs a bot with a schedule.
- Code marks a task as to be mentioned; whether the bot says it well depends on the model.
- Facts of a deleted bot stay in the shared profile.
- When a note becomes private to one bot (`about_user=false`), profile lines that say the same in other words are not named; only forgetting names them.
