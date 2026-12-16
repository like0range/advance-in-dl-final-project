"""Stage N probe v3e = v3d + a salvaging response parser. Prompt unchanged (v1); checks are v3d's.

Why (dev e4/e5 7B): ~1 in 20 page responses failed to parse and lost every claim on the page: output cut at the
token limit on table-heavy pages ('Unterminated string'), or one malformed object ("Expecting ',' delimiter").
Pages answered with '{}' were also counted as parse failures although they simply have no claims.
What: the v1 parser is tried first. If it fails, every complete JSON object in the response that has the claim
keys name, value and quote is kept (in order) and the broken tail is dropped; '{}' or an object without a claims
list yields an empty claims list. Salvaged claims go through all v1/v3/v3d checks like any other claim.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a_grounded_probe as v1  # noqa: E402
from parta import probe_numeric_v3d as v3d  # noqa: E402

INSTRUCTIONS = v1.INSTRUCTIONS
inspect_claims = v3d.inspect_claims
CLAIM_KEYS = {'name', 'value', 'quote'}
SALVAGED = {'pages': 0, 'claims': 0}  # per-process counters, printed by the job log only


def salvage(text):
    """Complete claim objects found anywhere in text (None if there are none and text is not an empty object)."""
    body = re.sub(r'^```(?:json)?\s*|\s*```\s*$', '', text.strip())
    try:
        data = json.loads(body)
        if isinstance(data, dict) and not isinstance(data.get('claims'), list):
            return []  # '{}' or an object without a claims list: no claims on this page
    except ValueError:
        pass
    decoder, claims, i = json.JSONDecoder(), [], body.find('{')
    while i != -1:
        try:
            obj, end = decoder.raw_decode(body, i)
        except ValueError:
            i = body.find('{', i + 1)
            continue
        if isinstance(obj, dict) and CLAIM_KEYS <= set(obj):
            claims.append(obj)
            i = body.find('{', end)
        else:
            i = body.find('{', i + 1)
    return claims or None


def parse_claims_response(text):
    try:
        return v1.parse_claims_response(text)
    except Exception:
        claims = salvage(text)
        if claims is None:
            raise
        SALVAGED['pages'] += 1
        SALVAGED['claims'] += len(claims)
        print('salvaged claims from unparseable response:', len(claims), flush=True)
        return claims
