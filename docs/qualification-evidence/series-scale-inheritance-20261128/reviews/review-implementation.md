# Implementation review: commit abf788ff (Series-scale creative and predecessor inheritance)

Scope: diff abf788ff against ff749988 (scratchpad inherit/implementation.diff, all 1339 lines); design section 15 of docs/design/2026-11-27-long-horizon-creative-synthesis.md (lines 437-477, read from the worktree); MISSION.md Hard invariants (lines 59-79).

Code read in the worktree (H:\GithubRepositories\auteur\.worktrees\series-scale-inheritance):
- src/auteur/series/working_book_architecture.py: _check_number 714; _author_source 719-740; _visible_source_ids 743; _freshness 758-778; _check_semantics 401-444; _all_refs 447; _inherited_provenance 461-520; _check_references 528-575; book_prepare 798-830; _prepare_develop 877-945; _predecessor_numbers 954; _prior_books 965; _prior_changed 994; _carried_refs 1004; _carried_inheritance 1015; _carried_lineage 1040; book_complete 1087-1162; book_resume 1209-1368; _prepare_revision 2560-2632; _complete_revision 2645-2700; book_apply_review 2838-2934; withdraw request 2799-2834; instruction constants 3016 (_BOOK_SYSTEM), 3043-3055 (_BOOK_REVISION_SYSTEM).
- src/auteur/series/creative_proposals.py (whole file).
- src/auteur/beginner/studio_store.py 79-112 (CanvasItem).
- src/auteur/beginner/studio_architecture.py 372-420, 430-520, 2086-2147.
- src/auteur/beginner/studio_mentor.py 116-261; studio_series_context.py 330-355; studio_architecture_synthesis.py 50-92; host_agent.py 189-253.
- Tests in the diff, and grep of tests/ for book_resume, placeholder, source_authority, prior_books. Tests were not executed; every finding below rests on reading code and tests.

Counts: blocker 1, major 2, minor 12.

## Answers to the review questions

- Author authority (hard invariant): fails on the Studio mentor path (B1). The inherited-provenance path is safe: a placeholder-only claim is never author_source (working_book_architecture.py 477-511, and book_resume passes placeholder_ids at 1367). A creative proposal cannot become author source via provenance. Placeholders are never accepted: records are written with authority working_noncanonical.
- No author data loss: none found. New writes go through _atomic_json_write under the canvas lock. book_apply_review builds carried_lineage (2896) and the carried keys (2899-2900) before the write at 2902, so a raise leaves current.json untouched. record_creative_proposals is atomic and write-once per digest (creative_proposals.py 119-133).
- Deterministic validation: no nondeterminism found. Refs are sorted and deduplicated; the set digest uses canonical JSON; duplicate and missing dependency messages are sorted or ordered.
- Backwards compatibility: CanvasItem omits source_authority when unset (studio_store.py 98, 100-104). Stored requests keep their system text: load_host_agent_request re-derives the fingerprint from the stored system and settings (host_agent.py 240-253), and _BOOK_SYSTEM is used only at working_book_architecture.py 939, for new requests. Old revision packets carry no creative or predecessor keys, so _carried_refs returns empty sets and old completions behave as before. The existing test string author_source_and_series_synthesis_proposal is preserved.
- Revision keeps inheritance: yes. _prepare_revision reads the carried keys from the baseline record (2602), and book_apply_review carries them forward (2899-2900). The withdraw path (2821) builds settings without the carried keys, and apply then keeps the current record's keys, so nothing is dropped.
- Stale predecessor refused on completion, response kept as evidence: yes for develop (1115-1120) and revision (2663-2668), each writing stale_response.json first. Not checked at apply (M1).
- Placeholder reported as author_source: not through provenance. Yes through the mentor (B1).
- Relative placement reaching a creative proposal: no. RelativePlacement is the only kind "after" (studio_architecture_synthesis.py 80-81), and the validator rejects it at creative_proposals.py 67.

## B1. Blocker. Placeholders reach the Studio mentor as author material, and design D3's required label is never emitted

File and lines: src/auteur/beginner/studio_mentor.py
- 124-127: _select_working_sources keeps every canvas item that is not story-vision and has intention_status None. A placeholder has intention_status None, so it is kept. No source_authority filter exists in this file (grep for operator_placeholder finds nothing in studio_mentor.py).
- 186-190: a placeholder chosen as the working focus is labelled "authority": "author_working".
- 204-214: each selected item becomes an entry in working_ideas with "authority": "author_working" (206), and canvas/items/<id> is added to allowed_refs (214).
- 250-254: context["creative_intentions"] lists every item with intention_status set through _intention_view(item, excerpt=True), with no placeholder check. _intention_view labels each entry "authority": "author_directed_working_intention" (studio_architecture.py 403).

What breaks: any mentor context built from a canvas that holds a placeholder (the study placeholders are such items, per design 14.7 and 15.1) sends the placeholder text to the host as author working material, and the host may cite it as author evidence. Design D3 says a placeholder is "never author_directed_working_intention and never author source". Both labels are violated here.

Also, D3 requires the placeholder to be "presented as authority: operator_construction_placeholder". That string is not emitted anywhere in src (grep finds only the provenance basis string at working_book_architecture.py 496). The clause is unimplemented, and no test asserts it.

Confirmed by reading the lines above. Not confirmed: the browser twin in src/auteur/beginner/browser/studio_mentor_context.js 18-20 also labels every non-story-vision item "author_working". I did not trace which feed reaches the host, so it is noted, not counted.

Fix direction: filter source_authority is None in the mentor's working selection and its creative_intentions list; emit the D3 label for placeholders on each surface that shows them; add a test that builds mentor context from a canvas containing a placeholder.

## M1. Major. A predecessor that changes after a revision is completed is not checked when the revision is applied

File and lines: src/auteur/series/working_book_architecture.py
- 2663-2668 (_complete_revision) refuses a completion whose predecessor changed.
- 2858-2861 (book_apply_review) rechecks only _series_changed and _source_changed. _prior_changed is called only at 1115 and 2663.
- 2082: the review's context_changed flag also omits predecessors.
- 2902-2913: current.json is written with the revision's prior_books and carried citations.

Input that breaks it: prepare revision R of Book 2 with predecessor Book 1 pinned at sha X. Complete R (the review is written; Book 1 is still X). Revise and apply Book 1, so its sha becomes Y. Apply R: the apply succeeds. Book 2's record now cites prior_book_element refs resolved against X's elements, pins prior_books to X, and reports freshness "ready" (_freshness 758-778 ignores predecessors). If Book 1 removed an element in Y, Book 2 keeps a dangling citation.

Design D2 says the owner refuses a completion whose predecessor changed. The apply step is where current.json is written, so the guard does not hold through the lifecycle.

Test gap: the only predecessor-change test (tests/test_prior_book_inheritance.py, test_a_predecessor_that_changes_after_the_request_refuses_its_completion) exercises develop completion. Removing the revision check at 2663-2668 leaves every new test green, and no test exercises apply with a predecessor change.

Confirmed by reading the lines above.

## M2. Major. The wiring that keeps placeholders out of author_source is untested

File and lines: src/auteur/series/working_book_architecture.py 1364-1368. book_resume passes placeholder_ids built from source["book_source"] (source = _author_source at 1230).

Every new placeholder test calls _inherited_provenance directly and supplies placeholder_ids itself (tests/test_placeholder_provenance.py, test_a_claim_grounded_only_in_a_placeholder_is_not_author_source). Grep of tests/ shows no new test calls book_resume with a source_authority item. The existing book_resume tests (test_r06_finding_verification.py, test_working_book_inherited_authority.py) use author items only.

Removing the placeholder_ids argument at line 1367 makes book_resume report a placeholder-grounded claim as author_source, and every test stays green. That is the invariant D3 bullet 2 names.

Also untested: the mentor path (B1), and the intention status-update response (m1).

Confirmed by grep and by reading the test file.

## Minor findings

m1. src/auteur/beginner/studio_architecture.py 2121-2141 (set-intention-status). The item is updated and committed through store.apply (2129). The result then calls next(...) over _creative_intentions(store) (2138-2140), and _creative_intentions excludes placeholders (413-419). For a placeholder that carries an intention status, the command commits the change and then raises StopIteration. No data is corrupted, but the command reports failure after a successful write. Design 14.7 says the study placed Book source records as intention items, so this state exists in real data. Confirmed by reading.

m2. Identity, not recorded in design 15.3. working_book_architecture.py 3043-3055 changes _BOOK_REVISION_SYSTEM in place, without a version, and it is used for every new revision request (2627) and every new withdraw request (2821). The request fingerprint covers the system text (host_agent.py 205-212, 216), so every new revision and withdraw request gets a new identity, including for Books with no inheritance. Stored requests are unaffected (host_agent.py 240-253 re-derives from the stored system). The output-contract change (new Ref kinds) also changes identity for every new develop, revision and withdraw request; design 15.3 acknowledges that one. Only the develop text is versioned (D4). Confirmed by reading.

m3. Typed-edge targets and name sources accept the new kinds. working_book_architecture.py 558-562 refuses only a series_question typed-edge target. _all_refs (447-454) includes typed-edge targets and agent name_source, so a typed edge can target a creative_proposal or prior_book_element, and a name can be sourced from one. The v2 instruction says a typed-edge target is a Book element or Series node (3037-3038 area), and that a name source is a source_item or series_node. Enforcement is narrower than the instruction. Pre-existing for series_proposal, but the new kinds widen it. Confirmed by reading.

m4. Lineage location and kinds differ from design D5. D5 says the lineage projection is stored in the review. The code stores carried_lineage inside the current.json lineage entry (2896), and it covers series_proposal and prior_book_element as well as creative_proposal (_CARRIED_LINEAGE_KINDS, near 1000). Confirmed by reading.

m5. Predecessor currentness is not tracked after acceptance. _freshness (758-778) compares only Series and source fingerprints, so an accepted Book whose prior_book_element citations point to a superseded predecessor reports "ready". Design requires only refusal at completion, so this is a gap rather than a violation. Two related points: _prior_books (965) carries predecessor records without checking their own freshness against the Series, and _carried_inheritance (1015) re-pins a revision to the predecessor's current sha. The lineage then reports the citation as "continued" with no record of the pin change. Confirmed by reading.

m6. Provenance is not transitive. In _inherited_provenance, the prior_cited branch (the elif after creative_cited, around 500-503) reports prior_book_record without consulting how the predecessor element was grounded. A predecessor element grounded only in a placeholder is reported as prior_book_record in the successor. Not an author_source report, but the origin is hidden. Confirmed by reading.

m7. Stored set digest not verified on read. creative_proposals.py creative_packet (136-160) loads record["set"] from the file at 145-148 and never recomputes the digest against the file name. Design D1 describes the file as identified by the sha256 of its canonical JSON. Confirmed by reading.

m8. Dependency cycles accepted. CreativeProposal.not_its_own_dependency (74-76) rejects only self-dependency, and CreativeProposalSet.coherent (88-99) checks only duplicates and missing targets. A mutual dependency between two proposals is accepted. The design does not forbid cycles, so this is a gap, not a violation. Confirmed by reading.

m9. The source label passes through to the Book packet unexplained. creative_packet (creative_proposals.py 160) emits the proposal's source, including the label "author-fixed" (SourceLabel, the same file). The instruction says nothing about this label, and the packet note (_NOTE) says only that the set is not author material. A model may read "author-fixed" as author direction. Enforcement holds: attribution cannot be author_fixed in the element schema, and provenance never classifies a creative proposal as author source. Confirmed by reading.

m10. Rollback boundary not recorded. CanvasItem is extra="forbid" (studio_store.py 80), so pre-change code cannot load a canvas containing source_authority. The new Ref kinds in the Ref Literal (working_book_architecture.py, Ref class) mean pre-change code refuses Books that cite creative_proposal or prior_book_element. Neither boundary is recorded in design section 15, though the repository tracks such boundaries (MEMORY: reference stewardship compatibility). Confirmed by reading.

m11. Test weaknesses that would pass even if the feature regressed:
- tests/test_working_book_develop_instruction.py: the four rule and reference-kind tests assert substrings of _BOOK_SYSTEM. They fail only if the text is deleted, not if the owner stops enforcing the rule.
- tests/test_placeholder_provenance.py, test_an_item_without_a_source_authority_serializes_exactly_as_before: checks only that the key is absent, not that the rest of the serialized item is unchanged. No golden digest is pinned.
- tests/test_placeholder_provenance.py, test_a_placeholder_is_presented_as_a_construction_placeholder_and_never_as_author_direction: asserts source_authority in the packet, and does not assert design D3's authority label. It passes with that label absent.
- tests/test_placeholder_provenance.py, test_a_placeholder_recorded_as_an_intention_is_still_not_an_author_directed_intention: tests _creative_intentions only, not the mentor list (B1) or the status-update response (m1).
- No test checks that book_apply_review carries prior_books or series_proposals through apply. Removing "prior_books" from _CARRIED_RECORD_KEYS (working_book_architecture.py, near 1000) would pass the suite; test_working_book_lineage.py covers only creative proposals.
Confirmed by reading the tests.

m12. src/auteur/beginner/studio_series_context.py 344-346 lists a Book with only a placeholder under "Books the canvas keeps source items for", since it counts every group book-N item. Minor presentation issue. Confirmed by reading.

## Verified with no finding

- Placeholder-only claims: not author_grounded, and the basis is operator_construction_placeholder (_inherited_provenance). The existing string author_source_and_series_synthesis_proposal is preserved.
- Canvas items without source_authority serialize as before (the wrap serializer pops only a None value; studio_store.py 100-104).
- Series architecture: placeholders are excluded from _source all_items, intention_items and _dependency_parts (studio_architecture.py 437-446, 544-546), and the Series freshness fingerprint uses _creative_intentions (520), so adding a placeholder does not stale the Series candidate.
- Creative proposal refs: an unknown set or an unlisted proposal is refused (creative_packet 136-160, _check_references 550-551, and creative_refs from _carried_refs).
- A relative placement cannot reach a creative proposal (creative_proposals.py 67).
- Develop instruction v2 is used only for new requests (_BOOK_SYSTEM at 939); stored requests keep their text.
