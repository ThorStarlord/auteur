import json, sys, yaml
from pathlib import Path
from auteur.expression.pilot import ExpressionStore, ProseCandidate
project, source = map(Path, sys.argv[1:3])
store = ExpressionStore(project)
rows = []
for i in range(1, 4):
    scene_id = f'scene_01_{i:02}'
    scene = project / 'chapters' / '01' / 'scenes' / f'{scene_id}.yaml'
    accepted_path = scene.parent / scene.stem / 'accepted.yaml'
    if accepted_path.exists():
        accepted = ProseCandidate.model_validate(yaml.safe_load(accepted_path.read_text(encoding='utf-8')))
    else:
        prose = (source / 'chapters' / '01' / 'scenes' / scene_id / 'prose_v001.md').read_text(encoding='utf-8')
        candidate = store.generate(scene, prose, executor={'kind': 'human-authored'})
        accepted = store.accept(candidate.candidate_id, accepted_by='simulated-author/auteur-installed-m1')
    rows.append({
        'scene_id': scene_id,
        'accepted_expression_id': accepted.candidate_id,
        'content_sha256': accepted.content_hash,
        'revision': accepted.accepted_revision,
        'findings': len(accepted.validation_findings),
        'executor_kind': accepted.executor.kind,
    })
print(json.dumps({'result': 'accepted', 'authority': 'installed Auteur ExpressionStore', 'expressions': rows}, ensure_ascii=False, indent=2))
