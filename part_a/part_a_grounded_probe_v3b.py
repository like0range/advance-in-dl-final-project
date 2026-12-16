"""Pagewise probe v3b = v1 prompt and parser + v1 checks + v3 post-checks (development; see IMPROVEMENT_LOG.md).

v3 (part_a_grounded_probe_v3) carries the v2 prompt. On dev, the v2 prompt was not a
net improvement while the v3 checks removed false positives, so v3b pairs the
unchanged v1 INSTRUCTIONS with the v3 checks. v1's exact seven-key claim format is
kept (no `statistics` key), using v1.inspect_claims directly. The extra checks and
the rejection set are imported from v3 unchanged. Neither v1 nor v3 is modified.
"""
import part_a_grounded_probe as v1
import part_a_grounded_probe_v3 as v3

INSTRUCTIONS = v1.INSTRUCTIONS
parse_claims_response = v1.parse_claims_response


def inspect_claims(a, claims, page_pack):
    inspected, anchored = v1.inspect_claims(a, claims, page_pack)
    clean_rows = [r for r in inspected if not r['flags']]
    if len(clean_rows) != len(anchored):
        raise RuntimeError('Unexpected v1 inspection layout; refusing to guess row-fact pairing.')
    kept = []
    for row, fact in zip(clean_rows, anchored):
        flags = v3.extra_flags(a, fact, page_pack)
        row['flags'].extend(flags)
        row['v3_checks'] = flags
        if not v3.REJECT.intersection(flags):
            kept.append(fact)
    for index, fact in enumerate(kept, 1):
        fact['id'] = f'f{index}'
    return inspected, kept
