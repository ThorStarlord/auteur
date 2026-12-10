from pathlib import Path
root = Path.cwd()
test_path = root / "tests/test_beginner_discovery.py"
text = test_path.read_text(encoding="utf-8")
text = text.replace(
    'assert mystery_direction.identity_candidate.target_experience.primary == "curiosity"\n\ndef test_deterministic_generic_mystery',
    'assert mystery_direction.identity_candidate.target_experience.primary == "curiosity"\n\n\ndef test_deterministic_generic_mystery',
    1,
)
test_path.write_text(text.rstrip() + "\n", encoding="utf-8")
source_path = root / "src/auteur/beginner/discovery.py"
source = source_path.read_text(encoding="utf-8")
old = """        # When a relationship dynamic is active it supplies the emotional
        # promise, matching the composition rule in mapping.py so the
        # synthesized candidate integrates instead of raising a spurious
        # composition tension.
"""
new = """        # Preserve a relationship direction's emotional promise. Otherwise,
        # keep deterministic Mystery candidates on the genre's curiosity-led
        # reader experience instead of inheriting a generic template's dread.
"""
if old not in source:
    raise SystemExit("expected comment block not found")
source_path.write_text(source.replace(old, new, 1), encoding="utf-8")