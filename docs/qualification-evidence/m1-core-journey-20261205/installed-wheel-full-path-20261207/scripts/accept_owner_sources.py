import hashlib, json, shutil, sys
from pathlib import Path
from auteur.provenance import ArtifactStore
project, source = map(Path, sys.argv[1:3])
for relative in ['chapters/01/outline.yaml']:
    destination = project / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / relative, destination)
for source_scene in sorted((source / 'chapters/01/scenes').glob('scene_01_*.yaml')):
    destination = project / source_scene.relative_to(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_scene, destination)
store = ArtifactStore(project)
rows = []
for relative, kind, rationale in [
    ('story_identity.yaml', 'story_identity', 'Reuse the previously accepted finite Mystery Identity as the source for this disposable installed-wheel replay.'),
    ('blueprint.yaml', 'blueprint', 'Compile the accepted Identity through the installed CLI and accept its whole-story Blueprint for this disposable replay.'),
    ('chapters/01/outline.yaml', 'chapter_outline', 'Accept the existing author-supplied one-Chapter structure through the Chapter owner.'),
    *[(f'chapters/01/scenes/scene_01_{i:02}.yaml', 'scene_realization', 'Accept the existing typed Scene Realization through the Scene owner.') for i in range(1, 4)],
]:
    path = project / relative
    accepted = store.accept(path, kind, accepted_by='simulated-author/auteur-installed-m1', rationale=rationale)
    rows.append({'path': relative, 'artifact_type': kind, **accepted.model_dump(mode='json')})
print(json.dumps({'result': 'accepted', 'authority': 'installed Auteur ArtifactStore owners', 'accepted': rows}, ensure_ascii=False, indent=2))
