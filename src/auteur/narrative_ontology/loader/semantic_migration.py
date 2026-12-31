"""Opt-in interpretation of the reviewed legacy slice. No legacy loader changes."""

import json
from collections import Counter
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import yaml

from ..schema.canonical import parse_collection
from .migration import Rehearsal, _pointer
from .pilot_decisions import CONCEPTS, EDGES, FINGERPRINTS, INCOMING, RULES


def _reviewed_records(archive, sources):
    seen = set()
    for filename, source in sources.items():
        if source["adapter"] != "catalog":
            continue
        records = yaml.safe_load(archive.read("sources/" + filename))["concepts"]
        for name, record in records.items():
            selected = name in CONCEPTS
            edges = [
                (i, e)
                for i, e in enumerate(record.get("relationships", []))
                if selected or e["target_concept"] in CONCEPTS
            ]
            if not selected and not edges:
                continue
            value = record if selected else [edge for _, edge in edges]
            fingerprint = sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()
            if fingerprint != FINGERPRINTS.get(name):
                raise ValueError(f"{name} changed since semantic review")
            seen.add(name)
            yield filename, name, record, edges
    if missing := FINGERPRINTS.keys() - seen:
        raise ValueError(f"missing reviewed sources: {sorted(missing)}")


def _edge_claim(name, edge):
    target = edge["target_concept"]
    key = f"{name}_{target}"
    subject, obj = "concept:" + name, "concept:" + target
    if name in CONCEPTS:
        relation, condition, interpretation = EDGES[key]
    else:
        relation, condition, interpretation = None, INCOMING[key], edge["description"]
    claim = dict(modality="possible", conditions=[condition], explanation=edge["description"])
    if relation:
        claim.update(subject=subject, relation=relation, object=obj, function=interpretation)
    else:
        claim.update(statement=interpretation, references=[subject, obj])
    return key, claim


def reconstruct(baseline: Rehearsal) -> Rehearsal:
    """Produce a separate canonical draft and a source-to-claim decision ledger."""
    report = baseline.report
    if report["adapter_version"] != "0.1":
        raise ValueError("expected the original 0.1 rehearsal")
    data = baseline.draft.model_dump(mode="json", by_alias=True, exclude_unset=True)
    data["metadata"].update(id="legacy_semantic_draft", version="0.2")
    claims = data["claims"] = {}
    decisions = report["decisions"] = {}
    sources = report["sources"]

    def add(key, filename, path, original, claim):
        if key in claims:
            raise ValueError(f"duplicate decision {key}")
        claims[key] = {**claim, "basis": f"Editorial interpretation of {filename}#{path}"}
        decisions[key] = {"file": filename, "path": path, "original": original}

    with ZipFile(BytesIO(baseline.archive())) as archive:
        members = [(key, archive.read(key)) for key in archive.namelist() if key.startswith("sources/")]
        for filename, name, record, edges in _reviewed_records(archive, sources):
            fields = sources[filename]["fields"]
            prefix = _pointer("concepts", name)
            links = []
            for i, edge in edges:
                key, claim = _edge_claim(name, edge)
                add(key, filename, f"{prefix}/relationships/{i}", edge, claim)
                links.append(key)
            if name not in CONCEPTS:
                fields[prefix + "/relationships"]["interpreted_links"] = links
                continue
            kind, definition, constitution, distinction = CONCEPTS[name]
            data["concepts"][name].update(
                kind=kind, definition=definition, constitution=constitution, distinction=distinction
            )
            for old, new in (("category", "kind"), ("definition", "definition")):
                fields[f"{prefix}/{old}"] = {
                    "status": "interpreted",
                    "target": f"{prefix}/{new}",
                    "original": record[old],
                }
            fields[prefix + "/relationships"] = {"status": "interpreted", "claims": links}
            parents = []
            for i, parent in enumerate(record["parent_concepts"]):
                key = f"{name}_parent_{parent}"
                add(
                    key,
                    filename,
                    f"{prefix}/parent_concepts/{i}",
                    parent,
                    dict(
                        references=["concept:" + name, "concept:" + parent],
                        modality="possible",
                        statement="A beat can present a clue. The evidence can also persist across multiple beats.",
                        conditions=["The author chooses to stage discovery as a discrete beat."],
                    ),
                )
                parents.append(key)
            fields[prefix + "/parent_concepts"] = {"status": "interpreted", "claims": parents}
            prompts = []
            for i, rule in enumerate(record["validation_rules"]):
                key = rule["rule_id"]
                domain, condition, question, guidance = RULES[key]
                add(
                    key,
                    filename,
                    f"{prefix}/validation_rules/{i}",
                    rule,
                    dict(
                        subject="concept:" + name,
                        domain=domain,
                        assessment=question,
                        guidance=guidance,
                        applicability=["Legacy scope: " + " or ".join(rule["applies_to"])],
                        conditions=[condition],
                        explanation=rule["condition"],
                    ),
                )
                prompts.append(key)
            fields[prefix + "/validation_rules"] = {"status": "interpreted", "claims": prompts}
    if claims.keys() != EDGES.keys() | INCOMING.keys() | RULES.keys() | {"Clue_parent_Beat"}:
        raise ValueError("incomplete decision coverage")
    encoded = yaml.safe_dump(data, sort_keys=False, allow_unicode=True).encode()
    draft = parse_collection(encoded.decode())
    draft.validate_links()
    if draft.model_dump(mode="json", by_alias=True, exclude_unset=True) != data:
        raise ValueError("semantic draft changed during serialization")
    report.update(
        adapter_version="0.2",
        draft_sha256=sha256(encoded).hexdigest(),
        counts=dict(Counter(item["status"] for source in sources.values() for item in source["fields"].values())),
    )
    members.extend(
        [("draft.yaml", encoded), ("report.json", json.dumps(report, indent=2, ensure_ascii=False).encode())]
    )
    return Rehearsal(tuple(members))
