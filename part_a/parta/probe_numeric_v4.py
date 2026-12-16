"""Stage N probe v4 = v1 prompt with two targeted edits + the v3d checks (unchanged).

Why (dev e4d 7B, draft gold_v3): 144 of 201 gold quantities were never extracted under any name; 115 of them are
printed literally in the page text the model received (7 only in table OCR, 22 elsewhere). The model
under-extracts: the v1 prompt says "There is no required list length" and gives no preferred names, so it reports
a few values per page under ad-hoc names.
Edits (everything else, including the JSON format and the fictional example, is the v1 prompt verbatim):
1. Completeness: report EVERY numerical specification of the proposed circuit printed on the page, one claim per
   value, and never values of other works, reference / figure / equation numbers or years.
2. Preferred names: the standard quantity names of the per-family checklists (parta/names.py) and a few common
   specs, to be used when they fit.
Grounding checks are v3d's (quote found or anchored, value literal, dimension, adjacency, This-work column).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a_grounded_probe as v1  # noqa: E402
from parta import probe_numeric_v3d as v3d  # noqa: E402

COMPLETE = ('Be complete: report EVERY numerical specification of the main proposed circuit that is printed on\n'
            'this page (abstract, body text, This Work table cells, captions), one claim per value; a range is one\n'
            'claim with two bounds. Never report values of other works, reference numbers, figure, table,\n'
            'equation or section numbers, or years.')
NAMES = ('Prefer these names when they fit: process_node, supply_voltage, input_voltage, output_voltage,\n'
         'dropout_voltage, load_current, quiescent_current, power_consumption, area, load_capacitance, dc_gain,\n'
         'gain, unity_gain_bandwidth, bandwidth, phase_margin, slew_rate, settling_time, psrr, cmrr,\n'
         'noise_figure, input_noise, iip3, p1db, s11, saturated_output_power, output_power,\n'
         'power_added_efficiency, efficiency, operating_frequency, temperature_coefficient, offset_voltage,\n'
         'overshoot, undershoot, insertion_loss, isolation, switching_frequency, fom.')
_OLD_LEN = 'There is no required list length.'
_OLD_NAMES = 'Use process_node for numerical technology feature size. Use area for die area.'
assert _OLD_LEN in v1.INSTRUCTIONS and _OLD_NAMES in v1.INSTRUCTIONS
INSTRUCTIONS = v1.INSTRUCTIONS.replace(_OLD_LEN, COMPLETE).replace(_OLD_NAMES, _OLD_NAMES + '\n' + NAMES)
parse_claims_response = v1.parse_claims_response
inspect_claims = v3d.inspect_claims
