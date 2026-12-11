from __future__ import annotations

import json
import os
from pathlib import Path

from auteur.series.vertical_slice_service import SeriesVerticalSliceService
from auteur.series.vertical_slice_store import VerticalSliceStore


project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
store = VerticalSliceStore(project)
service = SeriesVerticalSliceService(project)
bundles = [bundle for bundle, _metadata in store.load_accepted_realization_bundles()]
state = service._canonical_state_from_bundles(bundles)
candidate = store.load_realization_candidate("rooms-in-common-book-7-quiet-basin-v1")
comparisons = []
for transition in candidate.transitions:
    key = f"{transition.subject}.{transition.attribute}"
    current = state.values.get(key)
    comparisons.append({
        "transition_id": transition.transition_id,
        "key": key,
        "before": transition.before,
        "current": current,
        "matches": transition.before == current,
        "before_length": len(transition.before) if transition.before is not None else None,
        "current_length": len(current) if current is not None else None,
    })
print(json.dumps({
    "accepted_bundle_order": [bundle.bundle_id for bundle in bundles],
    "canonical_values": state.values,
    "comparisons": comparisons,
}, indent=2, ensure_ascii=False))
