"""Build data/manifest_v3.json: 15 arXiv papers kept from manifest_v2 (entries unchanged) + 23 IEEE papers.

Copies the chosen IEEE PDFs from data/papers_ieee/ and data/papers_ieee_incoming/ into data/papers_v3/ under
short ids (never overwrites), hashes them and records the split fixed at selection (see IMPROVEMENT_LOG.md,
2026-12-04). Refuses to run if data/manifest_v3.json exists.
"""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import part_a as a  # noqa: E402

KEEP_ARXIV = ['ota_2508_05499', 'ldo_2507_20522', 'lna_2509_17242', 'pa_2306_14668',  # dev
              'ldo_2310_18998', 'ldo_1405_0806', 'lna_2512_00443', 'pa_2608_24686', 'pa_2608_24687',
              'opamp_2309_04863', 'ota_1409_0171', 'amp_2406_17779', 'bgr_2508_15729', 'bgr_2611_38878',
              'bgr_1807_06242']
DROPPED_ARXIV = {
    'ldo_1203_5778': 'self-contradictory values', 'lna_2509_01770': 'design-space study, no single circuit',
    'lna_1904_12999': 'ML tuning paper', 'lna_2509_02224': 'thin specs (student report)',
    'opamp_2012_15737': 'inconsistent values', 'opamp_1411_3506': 'incomplete PDF text',
    'ldo_2209_12726': 'thin specs', 'bgr_2110_01932': 'incomplete PDF text', 'pa_2511_12137': 'inconsistent values'}
I, N = 'data/papers_ieee/', 'data/papers_ieee_incoming/'
# paper_id, family, split, source file, venue, year, doi_or_url, title, note
IEEE = [
    ('ldo_jssc2023_3279843', 'ldo', 'dev', I + 'ldo_jssc2023_3279843.pdf', 'JSSC', 2023, '10.1109/JSSC.2023.3279843',
     'A Wide-Load-Range and High-Slew Capacitor-Less NMOS LDO With Adaptive-Gain Nested Miller Compensation and '
     'Pre-Emphasis Inverse Biasing', ''),
    ('lna_tcsi2024_liu', 'lna', 'dev', I + 'lna_tcsi2024_liu.pdf', 'TCAS-I', 2024, None,
     'A 0.6 V, 1.74 mW, 2.9 dB NF Inductorless Wideband LNA in 28-nm CMOS Exploiting Noise Cancellation and Current '
     'Reuse', ''),
    ('ota_tcsi2023_3239757', 'ota', 'dev', I + 'ota_tcsi2023_3239757.pdf', 'TCAS-I', 2023, '10.1109/TCSI.2023.3239757',
     'Power-Efficient Single-Stage Class-AB OTA Based on Non-Linear Nested Current Mirrors', ''),
    ('bgr_tcsi2024_3425828', 'bandgap', 'dev', I + 'bgr_tcsi2024_3425828.pdf', 'TCAS-I', 2024,
     '10.1109/TCSI.2024.3425828',
     '0.4-V Supply, 12-nW Reverse Bandgap Voltage Reference With Single BJT and Indirect Curvature Compensation', ''),
    ('dcdc_jssc2015_boost', 'dc_dc', 'dev', I + 'dcdc_jssc2015_boost.pdf', 'JSSC', 2015, None,
     'A 10 mV-Input Boost Converter With Inductor Peak Current Control and Zero Detection for Thermoelectric and Solar '
     'Energy Harvesting With 220 mV Cold-Start and -14.5 dBm, 915 MHz RF Kick-Start', 'Shrivastava'),
    ('osc_tcsi2011_zhang', 'oscillator', 'dev',
     N + 'A_Low-Power_Process-and-_Temperature-_Compensated_Ring_Oscillator_With_Addition-Based_Current_Source.pdf',
     'TCAS-I', 2011, None,
     'A Low-Power, Process-and-Temperature-Compensated Ring Oscillator With Addition-Based Current Source', 'Zhang'),
    ('circ_jssc2019_nagulu', 'circulator', 'dev',
     N + 'Non-Magnetic_CMOS_Switched-Transmission-Line_Circulators_With_High_Power_Handling_and_Antenna_Balancing_'
         'Theory_and_Implementation.pdf', 'JSSC', 2019, None,
     'Non-Magnetic CMOS Switched-Transmission-Line Circulators With High Power Handling and Antenna Balancing: Theory '
     'and Implementation', 'Nagulu'),
    ('ldo_10596985', 'ldo', 'test', I + 'ldo_10596985.pdf', 'TCAS-I', 2024,
     'https://ieeexplore.ieee.org/document/10596985/',
     'A High-PSRR NMOS LDO Regulator With Intrinsic Gain-Tracking Ripple Cancellation Technique',
     'course brief example'),
    ('lna_10398190', 'lna', 'test', I + 'lna_10398190.pdf', 'JSSC', 2024, 'https://ieeexplore.ieee.org/document/10398190/',
     'A 52-73-GHz LNA With Tri-Coupled Transformer for Gm Boosting and Enhanced Noise Canceling',
     'course brief example'),
    ('pa_10546477', 'pa', 'test', I + 'pa_10546477.pdf', 'JSSC', 2024, 'https://ieeexplore.ieee.org/document/10546477/',
     'A Compact E-Band Load-Modulation Balanced Power Amplifier in 65-nm CMOS', 'course brief example'),
    ('lna_jssc2024_3440053', 'lna', 'test', I + 'lna_jssc2024_3440053.pdf', 'JSSC', 2025, '10.1109/JSSC.2024.3440053',
     'A 70-86-GHz Deep-Noise-Canceling LNA With Dual-Stage Noise Cancellation Using Asymmetric Compensation '
     'Transformer and 4-to-1 Hybrid-Phase Combiner', ''),
    ('pa_jssc2024_3453321', 'pa', 'test', I + 'pa_jssc2024_3453321.pdf', 'JSSC', 2024, '10.1109/JSSC.2024.3453321',
     'A Millimeter-Wave Four-Way Doherty Power Amplifier With Over-GHz Modulation Bandwidth', ''),
    ('pa_jssc2023_3310980', 'pa', 'test', I + 'pa_jssc2023_3310980.pdf', 'JSSC', 2023, '10.1109/JSSC.2023.3310980',
     'A Transformer-Based Quadrature Doherty Digital Power Amplifier With 4.1 W Peak Power in 28 nm Bulk CMOS', ''),
    ('opamp_tvlsi2023_10296839', 'op_amp', 'test', I + 'opamp_10296839.pdf', 'TVLSI', 2023,
     'https://ieeexplore.ieee.org/document/10296839/',
     'A 55-nm Three-Stage Operational Transconductance Amplifier With Single Cascode Miller Compensation for Large '
     'Capacitive Loads', ''),
    ('amp_jssc2023_3225950', 'amplifier', 'test', I + 'opamp_jssc2023_3225950.pdf', 'JSSC', 2023,
     '10.1109/JSSC.2022.3225950',
     'A 1.8-GOhm Input-Impedance 0.15-uV Input-Referred-Ripple Chopper Amplifier With Local Positive Feedback and '
     'SAR-Assisted Ripple Reduction', ''),
    ('amp_jssc2022_3151106', 'amplifier', 'test', I + 'ia_jssc2022_3151106.pdf', 'JSSC', 2022,
     '10.1109/JSSC.2022.3151106',
     'A Low-Noise Low-Power Chopper Instrumentation Amplifier With Robust Technique for Mitigating Chopping Ripples',
     ''),
    ('bgr_jssc2024_3294996', 'bandgap', 'test', I + 'bgr_jssc2024_3294996.pdf', 'JSSC', 2024,
     '10.1109/JSSC.2023.3294996',
     'Sub-uW Auto-Calibration Bandgap Voltage Reference With 1sigma Inaccuracy of +-0.12% Within -40C to 120C', ''),
    ('bgr_tcsi2023_segmented', 'bandgap', 'test', I + 'bgr_tcsi2023_segmented.pdf', 'TCAS-I', 2023, None,
     'An 1 V Supply, 740 nW, 8.7 ppm/C Bandgap Voltage Reference With Segmented Curvature Compensation', ''),
    ('osc_tcsi2023_3261182', 'oscillator', 'test', I + 'osc_tcsi2023_3261182.pdf', 'TCAS-I', 2023,
     '10.1109/TCSI.2023.3261182',
     'A 254-nW 20-kHz On-Chip RC Oscillator With 21-ppm/C Minimum Temperature Stability and 10-ppm Long Term '
     'Stability', 'Shrivastava'),
    ('ldo_jssc2014_onabajo', 'ldo', 'test',
     N + 'External_Capacitor-Less_Low_Drop-Out_Regulator_With_25_dB_Superior_Power_Supply_Rejection_in_the_0.44_MHz_'
         'Range.pdf', 'JSSC', 2014, None,
     'External Capacitor-Less Low Drop-Out Regulator With 25 dB Superior Power Supply Rejection in the 0.4-4 MHz Range',
     'Onabajo'),
    ('lna_tcsi2018_onabajo', 'lna', 'test',
     N + 'Analysis_and_Demonstration_of_an_IIP3_Improvement_Technique_for_Low-Power_RF_Low-Noise_Amplifiers.pdf',
     'TCAS-I', 2018, None,
     'Analysis and Demonstration of an IIP3 Improvement Technique for Low-Power RF Low-Noise Amplifiers', 'Onabajo'),
    ('dcdc_jssc2016_zhang', 'dc_dc', 'test',
     N + 'A_Fully_Integrated_Reconfigurable_Switched-Capacitor_DC-DC_Converter_With_Four_Stacked_Output_Channels_for_'
         'Voltage_Stacking_Applications.pdf', 'JSSC', 2016, None,
     'A Fully Integrated Reconfigurable Switched-Capacitor DC-DC Converter With Four Stacked Output Channels for '
     'Voltage Stacking Applications', 'Zhang'),
    ('circ_jssc2020_nagulu', 'circulator', 'test',
     N + 'Multi-Watt_1-GHz_CMOS_Circulator_Based_on_Switched-Capacitor_Clock_Boosting.pdf', 'JSSC', 2020, None,
     'Multi-Watt, 1-GHz CMOS Circulator Based on Switched-Capacitor Clock Boosting', 'Nagulu'),
]


def main():
    out = ROOT / 'data/manifest_v3.json'
    if out.exists():
        raise FileExistsError(out)
    import fitz
    v2 = {p['paper_id']: p for p in a.load_json(ROOT / 'data/manifest_v2.json')['papers']}
    papers = [dict(v2[pid]) for pid in KEEP_ARXIV]
    dest = ROOT / 'data/papers_v3'
    dest.mkdir(exist_ok=True)
    for pid, fam, split, src, venue, year, ref, title, note in IEEE:
        target = dest / f'{pid}.pdf'
        if not target.exists():
            shutil.copy2(ROOT / src, target)
        with fitz.open(target) as d:
            pages = len(d)
        papers.append({'paper_id': pid, 'family': fam, 'split': split, 'title': title, 'venue': venue, 'year': year,
                       'doi_or_url': ref, 'pdf': f'data/papers_v3/{pid}.pdf', 'sha256': a.digest(target),
                       'bytes': target.stat().st_size, 'pdf_pages': pages, 'source': 'ieee', 'corpus': 'ieee_v3',
                       'pilot_previously_inspected': False, 'selection_note': note,
                       'copyright': 'IEEE; do not redistribute the PDF'})
    a.save_json(out, {'description': 'Part A v3 corpus: 15 arXiv papers from manifest_v2 + 23 IEEE (JSSC/TCAS-I/TVLSI) '
                      'papers. Split fixed at selection (2026-12-04), before any pipeline output on the IEEE papers.',
                      'created': a.utcnow(), 'dropped_from_v2': DROPPED_ARXIV, 'papers': papers})
    for s in ['dev', 'test']:
        print(s, sum(p['split'] == s for p in papers), 'ieee',
              sum(p['split'] == s and p['source'] == 'ieee' for p in papers))


if __name__ == '__main__':
    main()
