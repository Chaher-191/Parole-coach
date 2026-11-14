"""Révision du vocabulaire : progression d'état et prochaine révision indicative.

Les intervalles préparent un futur système de révisions espacées ; ils ne
déclenchent aucune notification dans cette version.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from ..models import VocabStatus, VocabularyEntry

ORDER = [VocabStatus.to_discover, VocabStatus.to_practice, VocabStatus.acquiring, VocabStatus.mastered]
INTERVAL_DAYS = {
    VocabStatus.to_discover: 1,
    VocabStatus.to_practice: 2,
    VocabStatus.acquiring: 5,
    VocabStatus.mastered: 21,
}

ReviewResult = Literal["a_revoir", "correct", "facile"]


def apply_review(entry: VocabularyEntry, result: ReviewResult) -> VocabularyEntry:
    idx = ORDER.index(entry.status)
    if result == "a_revoir":
        idx = max(1, idx - 1) if idx > 0 else 1  # un mot revu passe au moins « à pratiquer »
    elif result == "correct":
        idx = min(idx + 1, len(ORDER) - 1)
    else:
        idx = min(idx + 2, len(ORDER) - 1)
    entry.status = ORDER[idx]
    now = datetime.now(timezone.utc)
    entry.review_count += 1
    entry.last_reviewed_at = now
    entry.next_review_at = now + timedelta(days=INTERVAL_DAYS[entry.status])
    return entry
