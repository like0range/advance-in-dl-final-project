"""Pagewise numeric extraction probe, version 2 (development; see IMPROVEMENT_LOG.md).

Changes relative to part_a_grounded_probe (v1), which stays unchanged:
  1. Output must be the object {"claims": [...]}; an empty page is {"claims": []}.
     A literal {} still counts as a parse failure (no silent repair).
  2. Abstract, introduction summary and conclusion statements about this work count.
  3. Names are the base quantity from a fixed cross-family vocabulary; frequency,
     mode and load qualifiers go to conditions, not into the name.
  4. Sample statistics (averages over N dice, sigma, % spread) go to a separate
     `statistics` key instead of conditions. The task schema has no such field,
     so it is kept in all_claims_with_checks.json, not in the fact record.
  5. One claim per quantity per page; no restatement in other units or rounding.
  6. Equation, figure, table, section and citation numbers are never quantities.
Mechanical checks (quote lookup, literal value, dimensions, duplicates) are v1's.
"""
import part_a_grounded_probe as v1

FIELDS = ('name', 'value', 'unit', 'operator', 'role', 'conditions', 'statistics', 'quote')


def parse_claims_response(text):
    import json
    import re
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```\s*$', '', text)
    data = json.loads(text)
    claims = data if isinstance(data, list) else data.get('claims') if isinstance(data, dict) else None
    if not isinstance(claims, list):
        raise ValueError('Expected a claims object or a bare list of claim objects')
    if not all(isinstance(item, dict) and 'name' in item and 'value' in item and 'quote' in item for item in claims):
        raise ValueError('List contains objects that are not extraction claims')
    return claims


def inspect_claims(a, claims, page_pack):
    """Split off `statistics`, run v1's unchanged checks, then reattach it to the audit rows."""
    stats, stripped = [], []
    for claim in claims:
        if isinstance(claim, dict):
            claim = dict(claim)
            stats.append(claim.pop('statistics', None))
        else:
            stats.append(None)
        stripped.append(claim)
    inspected, anchored = v1.inspect_claims(a, stripped, page_pack)
    for row, stat in zip(inspected, stats):
        row['statistics'] = stat
    return inspected, anchored


INSTRUCTIONS = '''Extract every explicitly stated NUMERICAL fact about the main proposed
circuit (this work) from this ONE PAGE.

OUTPUT FORMAT. Return exactly one JSON object: {"claims": [ ... ]}. If the page
has no relevant quantity, return {"claims": []}. Never return {} or a bare list.
Each claim has exactly these keys: name, value, unit, operator, role,
conditions, statistics, quote.
- value: a number, or a list of two numbers for a range. unit: a separate string.
- operator: =, ~, >, <, >=, <=, or range.
- conditions: operating/test conditions only (frequency, load, supply, gain
  mode, temperature, input level, test configuration). Use "" if none.
- statistics: sample statistics only (e.g. "mean of 8 samples", "sigma 3%",
  "spread 2%"). Use "" if none. Never put statistics in conditions.
- quote: a verbatim continuous passage copied from the page text or table that
  contains the number and its unit. Do not paraphrase or invent a quote.

WHAT COUNTS. Statements about this work anywhere on the page count, including
the title, abstract, introduction summary, results text, conclusion, and the
This Work column of a comparison table. Process technology counts, e.g. "built
in a 65-nm CMOS process" is process_node 65 nm. Values of other works, cited
references and prior art do not count. In a comparison table, use only the
column for this work; ignore every other column.

NOT QUANTITIES. Equation numbers, figure/table/section numbers, citation
numbers and page numbers are never values. "(12)" after "shown in" or
"equation" is a reference, not a quantity.

ROLE is one of implementation, design_requirement, reported_measurement,
reported_simulation, reported_result_unspecified, test_definition.
Implementation: process node, supply setting, output voltage setting, area,
component sizes/counts. Measured performance MUST be reported_measurement;
simulated performance MUST be reported_simulation. design_requirement only
when the text states a required/target specification; a capability the
circuit achieves or supports is a reported result or implementation, not a
requirement.

NAME is the base physical quantity in snake_case. Prefer these names:
process_node, supply_voltage, input_voltage, output_voltage, dropout_voltage,
quiescent_current, bias_current, load_current, power_consumption, area,
load_capacitance, load_range_ratio, dc_gain, gain, unity_gain_bandwidth,
bandwidth, phase_margin, slew_rate, settling_time, overshoot, undershoot,
psrr, cmrr, line_regulation, load_regulation, noise_figure, input_noise,
s11, iip3, p1db, operating_frequency, output_power, saturated_output_power,
power_added_efficiency, drain_efficiency, fom.
Qualifiers belong in conditions, not in the name: PSRR at DC is psrr with
conditions "DC"; gain in high-gain mode is gain with conditions "high-gain
mode". Gain-bandwidth product is unity_gain_bandwidth. Current is in A or its
multiples; voltage overshoot/undershoot is in V; slew_rate is in V/time.
A transistor bias current is bias_current, not quiescent_current.

ONE CLAIM PER QUANTITY. Report each distinct quantity once per page, in the
unit the page uses. Do not restate the same value in another unit or rounding.
Separate values for separate conditions are separate claims.

FICTIONAL example only: "A fictitious amplifier built in a 40-nm process uses
a 1 V supply. Its measured DC gain is 50 dB, averaged over 6 chips, with a
2 pF load. See equation (7)."
Example output:
{"claims":[{"name":"process_node","value":40,"unit":"nm","operator":"=","role":"implementation","conditions":"","statistics":"","quote":"A fictitious amplifier built in a 40-nm process"},{"name":"supply_voltage","value":1,"unit":"V","operator":"=","role":"implementation","conditions":"","statistics":"","quote":"uses a 1 V supply"},{"name":"dc_gain","value":50,"unit":"dB","operator":"=","role":"reported_measurement","conditions":"2 pF load","statistics":"average over 6 chips","quote":"Its measured DC gain is 50 dB, averaged over 6 chips, with a 2 pF load."}]}
END EXAMPLE. The (7) is an equation reference and is not extracted. Use only
the actual page supplied next, never the fictional example.'''
