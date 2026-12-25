"""Background jobs service: idle sweep, reminders, profile merge, memory hooks.

One cohesive module: everything here runs outside turns (scheduler
sweep, task reminders, profile merge) or as a BotRuntime hook
(memory flush/search/task catalog). See :class:`service.BackgroundJobsService`.
"""
from __future__ import annotations

from .service import BackgroundJobsDeps, BackgroundJobsService

__all__ = ["BackgroundJobsDeps", "BackgroundJobsService"]
