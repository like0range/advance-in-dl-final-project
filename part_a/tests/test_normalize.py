"""CPU tests for Stage C v2 normalisation (parta.normalize)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parta import normalize as n  # noqa: E402


def f(name, value, unit, role='reported_measurement', op='=', quote='q'):
    return {'name': name, 'value': value, 'unit': unit, 'operator': op, 'role': role, 'conditions': '',
            'evidence': [{'source_id': 's', 'page': 1, 'quote': quote}]}


def test_names_and_unit_guard():
    assert n.fact(f('power_supply_rejection_ratio', 60, 'dB'))['name'] == 'psrr'
    assert n.fact(f('psrr_dc', 70, 'dB'))['name'] == 'psrr'
    assert n.fact(f('psrr_p2', 3, 'MHz'))['name'] == 'psrr_p2'  # Hz: not a PSRR, rename skipped
    assert n.fact(f('output_power_at_1db_gain_compression', 18, 'dBm'))['name'] == 'p1db'
    assert n.fact(f('maximum_pae', 30, '%'))['name'] == 'power_added_efficiency'
    assert n.fact(f('forward_gain', 32, 'dB'))['name'] == 'gain'
    assert n.fact(f('settlement_time', 2, 'us'))['name'] == 'settling_time'
    assert n.fact(f('ip1db', -20, 'dBm'))['name'] == 'input_p1db'
    out = n.fact(f('dc_gain', 70, 'dB'))
    assert 'source_name' not in out and 'normalization' not in out


def test_return_loss_and_requirement_wording():
    rl = n.fact(f('input_return_loss', 8, 'dB', op='>'))
    assert (rl['name'], rl['value'], rl['operator']) == ('s11', -8, '<')
    keep = n.fact(f('supply_voltage', 0.6, 'V', role='design_requirement', quote='operates from a 0.6 V supply'))
    assert keep['role'] == 'implementation' and keep['normalization']
    req = n.fact(f('phase_margin', 60, 'deg', role='design_requirement', quote='the target phase margin is 60 deg'))
    assert req['role'] == 'design_requirement'


def test_v3_names_and_families():
    from parta import names
    assert n.normalize_name('oscillation_frequency') == 'operating_frequency'
    assert n.normalize_name('peak_efficiency') == 'efficiency'
    assert n.normalize_name('TX-ANT insertion loss') == 'insertion_loss'
    assert n.normalize_name('tx_rx_isolation') == 'isolation'
    assert n.normalize_name('cold_start_voltage') == 'cold_start_voltage'
    fe = n.fact({'name': 'peak_efficiency', 'value': 83, 'unit': '%', 'operator': '=', 'role': 'reported_measurement',
                        'evidence': [{'quote': 'peak efficiency of 83%'}]})
    assert fe['name'] == 'efficiency' and fe['source_name'] == 'peak_efficiency'
    g = n.fact({'name': 'peak_efficiency', 'value': 2, 'unit': 'MHz', 'operator': '=', 'role': 'implementation',
                        'evidence': [{'quote': 'x'}]})
    assert g['name'] == 'peak_efficiency'  # unit guard: MHz is not an efficiency
    assert names.family_of('1-GHz CMOS circulator') == 'circulator'
    assert names.family_of('current-starved ring oscillator') == 'oscillator'
    assert names.family_of('VCO with tail filter') == 'oscillator'
    assert names.family_of('10 mV-input boost converter') == 'dc_dc'
    assert names.family_of('chopper instrumentation amplifier') == 'amplifier'
    assert names.family_of('three-stage operational transconductance amplifier') == 'ota'
    assert names.family_of('low-noise amplifier') == 'lna'
    assert names.family_of('capacitor-less LDO regulator') == 'ldo'
    assert names.canonical('oscillation_frequency') == 'operating_frequency'
