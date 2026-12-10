from auteur.beginner.creative_divergence import infer_creative_discoveries


def values(text: str) -> set[str]:
    return {item["value"] for item in infer_creative_discoveries(text)}


def test_keeps_clear_new_place_and_named_character() -> None:
    discovered = values(
        "At the abandoned seaside convent, Sister Beatrice tells Detective Miller the truth."
    )
    assert "Sister Beatrice" in discovered
    assert "abandoned seaside convent" in discovered


def test_filters_real_generated_non_place_prepositional_phrases() -> None:
    discovered = values(
        "Miller saw doubt in Miller's face, blood on his hand, a man in a gray jacket, "
        "and rain on Vance's shoulders before driving to the abandoned seaside convent."
    )
    assert "abandoned seaside convent" in discovered
    assert "Miller's face" not in discovered
    assert "a gray jacket" not in discovered
    assert "Vance's shoulders" not in discovered


def test_keeps_common_location_heads_without_general_noun_extraction() -> None:
    discovered = values(
        "She waited in the restaurant, crossed to the police precinct, and slept in an apartment."
    )
    assert "restaurant" in discovered
    assert "police precinct" in discovered
    assert "an apartment" in discovered


def test_ignores_markdown_chapter_title_as_a_named_element() -> None:
    discovered = values(
        "# The Winter Route\n\nIri checked the harbor office index again."
    )
    assert "The Winter Route" not in discovered


def test_ignores_sentence_initial_weekday_as_a_named_element() -> None:
    discovered = values("On Thursday afternoon, Inez returned to the courtyard.")
    assert "On Thursday" not in discovered


def test_ignores_action_phrase_before_a_place_head() -> None:
    discovered = values(
        "The book was built to move information through an office, not to say what it meant."
    )
    assert "move information through an office" not in discovered


def test_ignores_infinitive_action_before_a_place_head() -> None:
    discovered = values("She had not been assigned to study the building.")
    assert "study the building" not in discovered


def test_keeps_a_destination_after_to() -> None:
    discovered = values("She walked to the abandoned building.")
    assert "abandoned building" in discovered


def test_ignores_referential_office_phrases_and_nested_place_mentions() -> None:
    discovered = {
        item["value"]
        for item in infer_creative_discoveries(
            "She carried the copy to our office, turned toward the office, "
            "and entered its records room. The edge matched the harbor office route mark.",
            baseline_text="the harbor office and the North Signal Station records room",
        )
    }
    assert discovered == set()


def test_ignores_demonstrative_references_to_place_types() -> None:
    assert values("Iri returned to this office and looked in that room.") == set()
