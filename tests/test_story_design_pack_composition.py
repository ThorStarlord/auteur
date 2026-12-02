from auteur.story_design_packs.composition import compose_packs


def test_composition_synthesizes_interactions_and_pins_hashes():
    result = compose_packs(["superhero", "anti_hero", "hard_determinism", "corporate_superhuman_metropolis"])
    assert len(result.selected_packs) == 4
    assert result.reinforcing_patterns
    assert result.productive_tensions
    assert any("×" in item for item in result.reinforcing_patterns + result.productive_tensions)
    assert len(result.applicable_design_priors) >= 8
    assert all(item.content_hash for item in result.pack_provenance)


def test_composition_does_not_create_a_silent_conflict_winner():
    result = compose_packs(["anti_hero", "hard_determinism"])
    assert result.productive_tensions
    assert result.actual_conflicts == []


def test_discovery_context_preserves_selected_sources_and_rule_strengths():
    from auteur.story_design_packs.integration import build_story_design_context
    from auteur.story_design_packs.registry import get_design_pack_registry

    ids = ["superhero", "anti_hero", "hard_determinism", "corporate_superhuman_metropolis"]
    context = build_story_design_context(ids)
    composition = compose_packs(ids).model_dump(mode="json")
    assert {key: context[key] for key in composition} == composition
    rows = context["selected_pack_knowledge"]
    assert [row["source"]["pack_id"] for row in rows] == ids
    assert {row["knowledge"]["pack_kind"] for row in rows} == {
        "genre", "character", "theme", "setting"
    }
    for row in rows:
        source = row["source"]
        pack, digest = get_design_pack_registry().get(source["pack_id"], source["version"])
        assert digest == source["content_hash"]
        assert row["knowledge"] == pack.model_dump(mode="json")
    rules = rows[1]["knowledge"]["compatibility_rules"]
    assert any(rule["rule_id"] == "antihero_determinism"
               and rule["strength"] == "STRONG_DEFAULT"
               and rule["relation"] == "tension" for rule in rules)
    assert "not accepted story facts" in context["usage"]
    assert "do not force coverage of every selected pack" in context["usage"]
    assert "what it enables or forecloses later against a direct alternative" in context["usage"]
    assert "Reconsider relevance when the task, constraints or scale change" in context["usage"]
    assert "does not deselect its source" in context["usage"]
    assert build_story_design_context(None) is None
    assert build_story_design_context([]) is None


def test_discovery_context_rejects_resource_drift(monkeypatch):
    import pytest

    from auteur.story_design_packs import integration
    from auteur.story_design_packs.registry import get_design_pack_registry

    real = get_design_pack_registry()

    class DriftedRegistry:
        def get(self, pack_id, version):
            pack, digest = real.get(pack_id, version)
            return pack.model_copy(update={"description": "Changed resource."}), digest

    monkeypatch.setattr(integration, "get_design_pack_registry", lambda: DriftedRegistry())
    with pytest.raises(ValueError, match="changed while preparing"):
        integration.build_story_design_context(["hard_determinism"])


def test_relationship_pack_composes_with_existing_distinct_domains():
    from auteur.story_design_packs.integration import build_story_design_context

    ids = ["superhero", "hard_determinism", "corporate_superhuman_metropolis",
           "reciprocal_expertise"]
    result = compose_packs(ids)
    assert result.actual_conflicts == []
    assert any("Reciprocal Expertise" in line and "Hard Determinism" in line
               for line in result.reinforcing_patterns)
    assert any("Reciprocal Expertise" in line and "Corporate Superhuman Metropolis" in line
               for line in result.productive_tensions)
    context = build_story_design_context(ids)
    row = context["selected_pack_knowledge"][-1]
    assert row["knowledge"]["pack_kind"] == "relationship"
    assert row["source"]["pack_id"] == "reciprocal_expertise"
    assert any(rule["rule_id"] == "reciprocal_expertise_corporate"
               and rule["strength"] == "STRONG_DEFAULT"
               for rule in row["knowledge"]["compatibility_rules"])
    assert "reciprocal_expertise" not in [
        source.pack_id for source in compose_packs(["superhero"]).selected_packs
    ]

def test_experience_pack_retains_source_strength_and_heterogeneous_interactions():
    from auteur.story_design_packs.integration import build_story_design_context
    from auteur.story_design_packs.registry import get_design_pack_registry

    ids = ["superhero", "anti_hero", "hard_determinism",
           "corporate_superhuman_metropolis", "reciprocal_expertise",
           "competence_delight"]
    context = build_story_design_context(ids)
    composition = compose_packs(ids).model_dump(mode="json")
    assert {key: context[key] for key in composition} == composition
    rows = context["selected_pack_knowledge"]
    assert [row["source"]["pack_id"] for row in rows] == ids
    assert len({row["knowledge"]["pack_kind"] for row in rows}) == 6
    pack, digest = get_design_pack_registry().get("competence_delight")
    assert rows[-1]["knowledge"] == pack.model_dump(mode="json")
    assert rows[-1]["source"]["content_hash"] == digest
    assert any(rule["rule_id"] == "competence_antihero"
               and rule["strength"] == "BOUNDARY_WARNING"
               for rule in rows[-1]["knowledge"]["compatibility_rules"])
    assert any("Competence Delight" in line and "Reciprocal Expertise" in line
               for line in composition["reinforcing_patterns"])
    assert any("Competence Delight" in line and "Anti-Hero" in line
               for line in composition["productive_tensions"])
    assert composition["actual_conflicts"] == []
    assert [p.pack_id for p in compose_packs(["superhero"]).selected_packs] == ["superhero"]
    assert build_story_design_context(None) is None


def test_two_experience_packs_are_independently_selectable_and_composable():
    from auteur.story_design_packs.integration import build_story_design_context
    from auteur.story_design_packs.registry import get_design_pack_registry

    ids = ["competence_delight", "emotional_ambivalence"]
    for order in (ids, ids[::-1]):
        context = build_story_design_context(order + [order[0]])
        rows = context["selected_pack_knowledge"]
        assert [row["source"]["pack_id"] for row in rows] == order
        assert [row["knowledge"]["pack_kind"] for row in rows] == ["experience"] * 2
        summary = compose_packs(order).model_dump(mode="json")
        assert {key: context[key] for key in summary} == summary
        assert any("Emotional Ambivalence" in line and "Competence Delight" in line
                   for line in summary["reinforcing_patterns"])
        assert summary["actual_conflicts"] == []
        for row in rows:
            pack, digest = get_design_pack_registry().get(row["source"]["pack_id"])
            assert row["knowledge"] == pack.model_dump(mode="json")
            assert row["source"]["content_hash"] == digest
    for pack_id in ids:
        context = build_story_design_context([pack_id])
        assert [row["source"]["pack_id"] for row in context["selected_pack_knowledge"]] == [pack_id]
        assert not context["reinforcing_patterns"]
        assert not context["productive_tensions"]


def test_ambivalence_context_preserves_moral_and_relational_tensions():
    from auteur.story_design_packs.integration import build_story_design_context

    ids = ["superhero", "anti_hero", "hard_determinism",
           "corporate_superhuman_metropolis", "reciprocal_expertise",
           "competence_delight", "emotional_ambivalence"]
    context = build_story_design_context(ids)
    assert len(context["selected_packs"]) == 7
    assert len({row["knowledge"]["pack_kind"] for row in context["selected_pack_knowledge"]}) == 6
    rules = context["selected_pack_knowledge"][-1]["knowledge"]["compatibility_rules"]
    assert any(rule["rule_id"] == "ambivalence_antihero"
               and rule["strength"] == "BOUNDARY_WARNING"
               and rule["relation"] == "tension" for rule in rules)
    assert any("Emotional Ambivalence" in line and "Anti-Hero" in line
               for line in context["productive_tensions"])
    assert any("Emotional Ambivalence" in line and "Reciprocal Expertise" in line
               for line in context["reinforcing_patterns"])
    assert context["actual_conflicts"] == []
    assert build_story_design_context(None) is None


def test_reader_anticipation_composes_without_automatic_selection():
    from auteur.story_design_packs.integration import build_story_design_context
    from auteur.story_design_packs.registry import get_design_pack_registry

    ids = ["competence_delight", "emotional_ambivalence", "reader_anticipation", "superhero"]
    for order in (ids, ids[::-1]):
        context = build_story_design_context(order + ["reader_anticipation"])
        rows = context["selected_pack_knowledge"]
        assert [row["source"]["pack_id"] for row in rows] == order
        row = next(row for row in rows if row["source"]["pack_id"] == "reader_anticipation")
        pack, digest = get_design_pack_registry().get("reader_anticipation")
        assert row["knowledge"] == pack.model_dump(mode="json")
        assert row["source"]["content_hash"] == digest
        assert any("Reader Anticipation" in line and "Competence Delight" in line
                   for line in context["reinforcing_patterns"])
        assert any("Reader Anticipation" in line and "Emotional Ambivalence" in line
                   for line in context["reinforcing_patterns"])
        assert any("Reader Anticipation" in line and "Superhero" in line
                   for line in context["productive_tensions"])
        assert context["actual_conflicts"] == []
    assert [p.pack_id for p in compose_packs(["competence_delight"]).selected_packs] == [
        "competence_delight"
    ]
    assert build_story_design_context(None) is None
