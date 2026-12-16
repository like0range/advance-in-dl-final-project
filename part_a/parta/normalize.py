"""Stage C v2: deterministic normalisation of Stage N numeric claims before assembly (no model involved).

1. Name normalisation. Models name quantities freely (e.g. 'power_supply_rejection_ratio', 'psrr_dc',
   'forward_gain', 'maximum_pae', 'output_power_at_1db_gain_compression', 'settlement_time'). Generic,
   datasheet-level regex rules map them to the canonical names of parta.names; the model's own name is
   kept as source_name. Rules are written per quantity type, not per paper; anything unmatched is left as is.
2. Return loss -> S-parameter. A positive 'return loss' in dB becomes s11/s22 with negated value and
   mirrored operator (8 dB return loss  ==  S11 = -8 dB; '> 8 dB' == '< -8 dB'). Flagged.
3. Requirement wording. A claim labelled design_requirement whose quotes contain no requirement wording
   (target, spec, require, must, should, need, goal, objective, aim, designed to/for, at least, at most,
   minimum, maximum, up to, constraint) is reassigned to role 'implementation' and flagged, so design
   choices are not presented as objectives. Status becomes 'ambiguous' via the flag.
Every change is recorded in the item's 'normalization' list.
"""
import copy
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a as a  # noqa: E402

RULES = [
    (r'^(power_supply_rejection(_ratio)?|psrr|psr)(_.*)?$', 'psrr'),
    (r'^(common_mode_rejection(_ratio)?|cmrr)(_.*)?$', 'cmrr'),
    (r'^(maximum_|max_|peak_)?(pae|power_added_efficiency)(_.*)?$', 'power_added_efficiency'),
    (r'^(maximum_|max_|peak_)?(de|drain_efficiency)(_.*)?$', 'drain_efficiency'),
    (r'^(output_)?(power_)?(at_)?(1_?db|p1db|p_1db|op1db)(_gain)?(_compression)?(_point)?(_power)?$', 'p1db'),
    (r'^output_power_at_1_?db(_gain)?_compression(_point)?$', 'p1db'),
    (r'^(input_)?(ip1db|input_p1db|icp1db|input_1_?db_compression(_point)?)$', 'input_p1db'),
    (r'^(saturated_output_power|psat|p_sat|saturation_output_power|output_power_saturated)(_.*)?$',
     'saturated_output_power'),
    (r'^(iip3|input_third_order_intercept(_point)?|input_ip3)(_.*)?$', 'iip3'),
    (r'^(oip3|output_third_order_intercept(_point)?|output_ip3)(_.*)?$', 'oip3'),
    (r'^(minimum_|min_|average_|mean_)?(noise_figure|nf)(_.*)?$', 'noise_figure'),
    (r'^(forward_gain|power_gain|small_signal_gain|s21|voltage_gain|transducer_gain|peak_gain|max(imum)?_gain)'
     r'(_.*)?$', 'gain'),
    (r'^(dc_gain|open_loop_(dc_)?gain|dc_open_loop_gain|low_frequency_gain)(_.*)?$', 'dc_gain'),
    (r'^(unity_gain_(bandwidth|frequency)|ugbw|ugb|ugf|gbw|gbp|gain_bandwidth(_product)?)(_.*)?$',
     'unity_gain_bandwidth'),
    (r'^(phase_margin|pm)(_.*)?$', 'phase_margin'),
    (r'^(average_)?(slew_rate|sr)(_.*)?$', 'slew_rate'),
    (r'^(settl(e|ing|ement)_time|recovery_time|transient_recovery_time|response_time)(_.*)?$', 'settling_time'),
    (r'^((total_|core_|static_|dc_)?(power_consumption|power_dissipation|dissipated_power|dc_power))(_.*)?$',
     'power_consumption'),
    (r'^(quiescent_current|iq|ground_current|bias_current_total)(_.*)?$', 'quiescent_current'),
    (r'^(output_voltage_)?(droop|undershoot|voltage_droop|voltage_undershoot)$', 'undershoot'),
    (r'^output_voltage_?(droop|undershoot)$', 'undershoot'),
    (r'^(output_voltage_)?(overshoot|voltage_overshoot)$', 'overshoot'),
    (r'^output_voltage_?overshoot$', 'overshoot'),
    (r'^(supply_voltage|input_voltage|vdd|vin|vcc)(_range|_max|_min|_nominal)?$', 'supply_voltage'),
    (r'^(nominal_|maximum_|minimum_)(supply_voltage|input_voltage)$', 'supply_voltage'),
    (r'^(dropout(_voltage)?|vdo)(_.*)?$', 'dropout_voltage'),
    (r'^(max(imum)?_)?(load_current|output_current|iload)(_range)?$', 'load_current'),
    (r'^(max(imum)?_|min(imum)?_)?(load_capacitance|capacitive_load|cl)(_range)?$', 'load_capacitance'),
    (r'^(line_regulation)(_.*)?$', 'line_regulation'),
    (r'^(load_regulation)(_.*)?$', 'load_regulation'),
    (r'^(temperature_coefficient|tc|tempco)(_.*)?$', 'temperature_coefficient'),
    (r'^(input_referred_noise|input_noise|integrated_input_noise|input_noise_density)(_.*)?$', 'input_noise'),
    (r'^(die_|chip_|active_|core_|silicon_|layout_)?area$', 'area'),
    (r'^(technology(_node)?|process(_node|_technology)?|cmos_process|cmos_technology)$', 'process_node'),
    (r"^(center_|centre_|operating_|carrier_|oscillation_|oscillator_|output_|clock_|nominal_)frequency$|^f_?osc$", "operating_frequency"),
    (r"^(peak_|maximum_|max_|power_|conversion_|power_conversion_|end_to_end_)?(conversion_)?efficiency(_.*)?$", "efficiency"),
    (r"^(tx_ant_|ant_rx_|tx_|rx_)?insertion_loss(_.*)?$|^il(_.*)?$", "insertion_loss"),
    (r"^(tx_rx_|tx_to_rx_)?isolation(_.*)?$", "isolation"),
    (r"^switching_frequency(_.*)?$|^f_?sw$", "switching_frequency"),
    (r"^cold_?start(_up)?(_voltage)?$|^minimum_cold_start_voltage$", "cold_start_voltage"),
    (r"^(input_)?offset(_voltage)?(_.*)?$|^vos$", "offset_voltage"),
    (r'^(3_?db_)?bandwidth(_3_?db)?$', 'bandwidth'),
]
RETURN_LOSS = [(r'^(input_)?(return_loss|reflection_loss|matching)(_.*)?$|^input_reflection(_coefficient)?$', 's11'),
               (r'^output_(return_loss|reflection_loss|reflection(_coefficient)?)(_.*)?$', 's22')]
MIRROR = {'>': '<', '<': '>', '>=': '<=', '<=': '>=', '=': '=', '~': '~', 'range': 'range'}
REQUIREMENT = re.compile(r'target|spec|requir|must|should|need|goal|objective|aim|designed\s+(to|for)|at\s+least|'
                         r'at\s+most|minimum|maximum|up\s+to|constrain|better\s+than|less\s+than|greater\s+than|'
                         r'no\s+more\s+than|no\s+less\s+than|wanted|desired', re.I)


# Units a renamed quantity must be compatible with (a rename is skipped otherwise, e.g. psrr_p2 in Hz).
REF_UNITS = {'psrr': ['dB'], 'cmrr': ['dB'], 'gain': ['dB', ''], 'dc_gain': ['dB', ''], 'noise_figure': ['dB'],
             's11': ['dB'], 's22': ['dB'], 'p1db': ['dBm'], 'input_p1db': ['dBm'], 'iip3': ['dBm'], 'oip3': ['dBm'],
             'saturated_output_power': ['dBm', 'W'], 'power_added_efficiency': ['%'], 'drain_efficiency': ['%'],
             'unity_gain_bandwidth': ['Hz'], 'bandwidth': ['Hz'], 'operating_frequency': ['Hz'], 'phase_margin': ['deg'],
             'slew_rate': ['V/s'], 'settling_time': ['s'], 'power_consumption': ['W'], 'quiescent_current': ['A'],
             'load_current': ['A'], 'supply_voltage': ['V'], 'dropout_voltage': ['V'], 'undershoot': ['V', '%'],
             'overshoot': ['V', '%'], 'load_capacitance': ['F'], 'area': ['m^2'], 'process_node': ['m'],
             'temperature_coefficient': ['ppm/K', 'V/K'], 'line_regulation': ['V/V', '%/V', ''],
             "load_regulation": ["V/A", "%/A", ""], "efficiency": ["%"], "insertion_loss": ["dB"], "isolation": ["dB"],
             "switching_frequency": ["Hz"], "cold_start_voltage": ["V"], "offset_voltage": ["V"]}


def unit_ok(target, value, unit):
    if target not in REF_UNITS:
        return True
    try:
        _, base = a.numeric_base(value if not isinstance(value, list) else value[:1], unit)
    except Exception:
        return False
    for ref in REF_UNITS[target]:
        try:
            if a.numeric_base(1, ref)[1] == base:
                return True
        except Exception:
            continue
    return False


def _key(name):
    return re.sub(r'[^a-z0-9]+', '_', str(name).lower()).strip('_')


def normalize_name(name):
    key = _key(name)
    for pattern, target in RULES:
        if re.match(pattern, key):
            return target
    return None


def fact(f):
    f = copy.deepcopy(f)
    notes = []
    key = _key(f.get('name', ''))
    for pattern, target in RETURN_LOSS:
        if re.match(pattern, key):
            f['source_name'] = f['name']
            f['name'] = target
            vals = f['value'] if isinstance(f['value'], list) else [f['value']]
            if str(f.get('unit') or '') == 'dB' and all(isinstance(v, (int, float)) and v > 0 for v in vals):
                f['value'] = [-v for v in reversed(vals)] if isinstance(f['value'], list) else -f['value']
                f['operator'] = MIRROR.get(f['operator'], f['operator'])
                notes.append(f'return loss {key} restated as {target} (value negated, operator mirrored)')
            else:
                notes.append(f'{key} renamed {target}')
            break
    else:
        target = normalize_name(key)
        if target and target != key and unit_ok(target, f.get('value'), f.get('unit')):
            f['source_name'] = f['name']
            f['name'] = target
            notes.append(f'name {key} normalised to {target}')
    if f.get('role') == 'design_requirement':
        quotes = ' '.join(str(e.get('quote', '')) for e in f.get('evidence', []))
        if not REQUIREMENT.search(quotes):
            f['role'] = 'implementation'
            notes.append('role design_requirement reassigned to implementation: no requirement wording in quote')
    if notes:
        f['normalization'] = notes
    return f
