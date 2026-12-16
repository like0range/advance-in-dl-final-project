"""Canonical quantity names, circuit-family detection and per-family missing-information checklists.

Used by assembly (parta.assemble) and evaluation (parta.evaluate_v2) alike, so both see
the same names. Builds on part_a.canonical_name / ALIASES; EXTRA_ALIASES only adds
spellings observed in model output (e.g. 'technology' for process node).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import part_a as a  # noqa: E402

EXTRA_ALIASES = {
    'technology': 'process_node', 'process': 'process_node', 'technology_node_size': 'process_node',
    'gain_bandwidth_product': 'unity_gain_bandwidth', 'gbw_product': 'unity_gain_bandwidth',
    'power': 'power_consumption', 'power_dissipation': 'power_consumption',
    'die_area': 'area', 'active_area': 'area', 'chip_area': 'area', 'core_area': 'area',
    'quiescent_current_consumption': 'quiescent_current', 'iq': 'quiescent_current',
    'vin': 'input_voltage', 'input_voltage_range': 'input_voltage', 'vout': 'output_voltage',
    'dropout': 'dropout_voltage', 'iload': 'load_current', 'max_load_current': 'load_current',
    'cl': 'load_capacitance', 'pm': 'phase_margin', 'sr': 'slew_rate', 'sr_av': 'slew_rate', 'srav': 'slew_rate',
    'center_frequency': 'operating_frequency', 'frequency': 'operating_frequency',
    'psat': 'saturated_output_power', 'pout': 'output_power', 'p_out': 'output_power',
    'op1db': 'p1db', 'output_p1db': 'p1db', 'input_return_loss': 's11',
    'nf': 'noise_figure', 'minimum_noise_figure': 'noise_figure',
    'power_gain': 'gain', 'voltage_gain': 'gain', 's21': 'gain', 'small_signal_gain': 'gain',
    'oscillation_frequency': 'operating_frequency', 'output_frequency': 'operating_frequency',
    'conversion_efficiency': 'efficiency', 'peak_efficiency': 'efficiency', 'power_conversion_efficiency': 'efficiency',
    'input_referred_noise': 'input_noise', 'input_offset': 'offset_voltage', 'input_offset_voltage': 'offset_voltage',
    # v3d dev round: unambiguous synonyms seen in model output (signed / family-dependent names left alone)
    'total_power': 'power_consumption', 'total_power_consumption': 'power_consumption', 'pdc': 'power_consumption',
    'pd_dc': 'power_consumption', 'dc_power': 'power_consumption', 'dc_power_consumption': 'power_consumption',
    'v_dd': 'supply_voltage', 'vdd': 'supply_voltage', 'v_os': 'offset_voltage', 'vos': 'offset_voltage',
    'offset_voltage_input_referred': 'offset_voltage', 'three_db_bandwidth': 'bandwidth', '3db_bandwidth': 'bandwidth',
    'figure_of_merit': 'fom', 'cold_start_minimum_voltage': 'cold_start_voltage',
    'minimum_cold_start_voltage': 'cold_start_voltage',
    'load_transient_overshoot': 'overshoot', 'load_transient_response_overshoot': 'overshoot',
    'load_transient_undershoot': 'undershoot', 'load_transient_response_undershoot': 'undershoot',
}


def canonical(name):
    base = a.canonical_name(name)
    return EXTRA_ALIASES.get(base, base)


FAMILY_PATTERNS = [  # order matters: first match wins (v3 adds circulator, oscillator, dc_dc, amplifier)
    ('circulator', r'circulator'),
    ('oscillator', r'oscillator|\bvco\b'),
    ('dc_dc', r'dc[- ]?dc|boost converter|buck converter|switched[- ]capacitor (dc|converter|regulator|voltage)|charge[- ]pump converter'),
    ('ldo', r'\bldo\b|low[- ]dropout|linear regulator|voltage regulator'),
    ('lna', r'\blna\b|low[- ]noise amplifier'),
    ('pa', r'\bpa\b|power amplifier'),
    ('bandgap', r'bandgap|voltage reference'),
    ('adc', r'\badc\b|analog[- ]to[- ]digital'),
    ('ota', r'\bota\b|transconductance amplifier'),
    ('op_amp', r'op[- ]?amp|operational amplifier'),
    ('amplifier', r'instrumentation amplifier|chopper|biopotential|neural (recording )?amplifier|amplifier'),
]


def family_of(text):
    t = str(text or '').lower()
    for family, pattern in FAMILY_PATTERNS:
        if re.search(pattern, t):
            return family
    return 'other'


# Key quantities whose absence is reported as missing information. Generic, per family;
# written from the course brief's example and standard datasheet specs, not from gold files.
QUANTITY_CHECKLIST = {
    'op_amp': ['supply_voltage', 'process_node', 'load_capacitance', 'dc_gain', 'unity_gain_bandwidth',
               'phase_margin', 'slew_rate', 'power_consumption'],
    'ota': ['supply_voltage', 'process_node', 'load_capacitance', 'dc_gain', 'unity_gain_bandwidth',
            'phase_margin', 'slew_rate', 'power_consumption'],
    'ldo': ['process_node', 'input_voltage', 'output_voltage', 'dropout_voltage', 'load_current',
            'quiescent_current', 'psrr', 'load_capacitance', 'undershoot', 'settling_time'],
    'lna': ['process_node', 'supply_voltage', 'operating_frequency', 'gain', 'noise_figure', 's11', 'iip3',
            'power_consumption'],
    'pa': ['process_node', 'supply_voltage', 'operating_frequency', 'saturated_output_power', 'p1db',
           'power_added_efficiency', 'gain'],
    'bandgap': ['process_node', 'supply_voltage', 'output_voltage', 'temperature_coefficient', 'psrr',
                'power_consumption'],
    'adc': ['process_node', 'supply_voltage', 'resolution', 'sampling_rate', 'sndr', 'power_consumption'],
    'amplifier': ['process_node', 'supply_voltage', 'gain', 'bandwidth', 'input_noise', 'cmrr', 'power_consumption'],
    'oscillator': ['process_node', 'supply_voltage', 'operating_frequency', 'temperature_coefficient',
                   'power_consumption', 'area'],
    'circulator': ['process_node', 'operating_frequency', 'insertion_loss', 'isolation', 'p1db', 'noise_figure',
                   'power_consumption', 'area'],
    'dc_dc': ['process_node', 'supply_voltage', 'output_voltage', 'efficiency', 'load_current', 'switching_frequency'],
    'other': ['process_node', 'supply_voltage', 'power_consumption'],
}
# Non-numeric task elements every design task should state or explicitly mark as missing.
STRUCTURE_CHECKLIST = ['circuit_type', 'topology_ref', 'design_objectives', 'test_conditions', 'design_variables',
                       'design_assets']
