"""Separate installed-wheel checks. Run with a fresh venv's python -I outside the checkout."""

import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

import auteur
from auteur.beginner.studio_genre_context import build_genre_pack_context
from auteur.narrative_ontology.loader import OntologyLoader
from auteur.narrative_ontology.style_linter import load_style_rules


class InstalledL0(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = Path(auteur.__file__).resolve().parent
        if not cls.package.is_relative_to(Path(sys.prefix).resolve()):
            raise RuntimeError(f"Expected an installed wheel inside {sys.prefix}, found {cls.package}")
        cls.baseline = json.loads(Path(__file__).with_name("l0_baseline.json").read_text(encoding="utf-8"))

    def test_ontology_resources(self):
        data = self.package / "data" / "ontology"
        loader = OntologyLoader()
        genres = ("base", "mystery", "netorare", "gentlefemdom")
        self.assertEqual({p.name for p in data.glob("*.yaml")}, {f"{g}_ontology.yaml" for g in genres})
        for genre in genres:
            with self.subTest(genre=genre):
                path = data / f"{genre}_ontology.yaml"
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
                digest = hashlib.sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                self.assertEqual(digest, self.baseline["catalogs"][path.name])
                loaded = loader.load_base_ontology() if genre == "base" else loader.load_genre_ontology(genre)
                self.assertEqual(loaded, raw["concepts"])

    def test_selected_pack_text(self):
        for key, digest in self.baseline["packs"].items():
            with self.subTest(selection=key):
                context = build_genre_pack_context(f"Genre packs: {key}")
                self.assertEqual(context["status"], "ready")
                self.assertEqual(context["packs"][0]["content_hash"], digest)

    def test_checkout_only_style_rules(self):
        with self.assertRaises(FileNotFoundError) as error:
            load_style_rules()
        self.assertEqual(Path(error.exception.filename).name, "writing_style_ontology.yaml")

    def test_lint_style_command_currently_returns_without_dispatch(self):
        # A nonexistent input would fail if the registered handler actually ran.
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                "from auteur.cli import main; raise SystemExit(main())",
                "ontology",
                "lint-style",
                "missing-draft.txt",
                "--json",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
