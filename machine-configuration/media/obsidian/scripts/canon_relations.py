def opposite_error(source, target):
    types_and_scope = (source.kind, target.kind, source.scope)
    if types_and_scope != ("Definition", "Definition", target.scope):
        return "opposite requires reciprocal definitions in the same scope"
    if ("opposite", source.record_id) not in target.edges:
        return "opposite requires reciprocal definitions in the same scope"
    return None


def evidence_error(source, target):
    if target.kind not in {"Evidence", "Axiom"}:
        return "justified_by requires Evidence or Axiom"
    return None


VALIDATORS = {"opposite": opposite_error, "justified_by": evidence_error}


def supersession_error(source, target):
    if (source.kind, source.scope, "superseded") != (
        target.kind,
        target.scope,
        target.status,
    ):
        return f"supersedes requires a superseded {source.kind} in {source.scope}"
    return None


def support_error(source, relation, target):
    if (source.status, target.status) in {
        ("accepted", "draft"),
        ("accepted", "superseded"),
    }:
        return f"{relation} cannot depend on {target.status} record {target.record_id}"
    check = VALIDATORS.get(relation)
    return check(source, target) if check else None


def relationship_error(source, relation, target_id, target):
    if target is None or target_id == source.record_id:
        return f"{relation} has missing or self-referencing target {target_id}"
    if relation == "supersedes":
        return supersession_error(source, target)
    return support_error(source, relation, target)


def check_relations(records):
    errors = []
    for record in records.values():
        for relation, target_id in record.edges:
            message = relationship_error(
                record, relation, target_id, records.get(target_id)
            )
            if message:
                errors.append(f"{record.record_id}: {message}")
    return errors
