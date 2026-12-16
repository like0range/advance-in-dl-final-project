# Design brief: amp_2406_17779

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: biopotential amplifier (amplifier)
- Function: low-power, low-noise bioamplifier for multi-channel electrode arrays
- Topology: two single-ended operational transconductance amplifiers (OTA) (Fig. 3)

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- **load_capacitance** 150 fF **[ambiguous: ]**  
  Evidence: p. 2, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_38]
- **process_node** 28 nm  
  Evidence: p. 7, VI. RESULTS [d_texts_123]
- **supply_voltage** 1.2 V  
  Evidence: p. 7, VI. RESULTS [d_texts_123]
- **tech_node** 28 nm  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **vdd_voltage** 1.2 V  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **area** 0.0025 mm²  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]

## Test conditions

- none stated

## Design variables

- none stated

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **mid_band_gain** 58 dB  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]; p. 7, A. Frequency Bandwidth and Mid-Band Gain [d_texts_130]
- **power_efficiency_factor** 175 unknown  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **area_efficiency_factor** 0.43 unknown  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **input_noise** < 10 µV  
  Evidence: p. 6, D. Input-Referred Noise [d_texts_102]
- **total_amplifier_supply_current** 10 fA  
  Evidence: p. 6, G. Efficiency [d_texts_113]
- **psrr** 50 dB (conditions: 150 Hz to 7.1 kHz bandwidth)  
  Evidence: p. 8, C. PSRR [d_texts_139]
- **nef** 10.6 dimensionless (conditions: measured BW of 7 kHz and the measured input-referred noise level of 15.8 µVrms)  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_158]
- **pef** 134.8 dimensionless (conditions: supply voltage of 1.2 V)  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_158]
- **area_efficiency_factor** 0.34 dimensionless (conditions: layout area of 2500 µm²)  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_158]
- **gain_db** 58 dB  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- gain: not stated. No supported statement of gain was extracted from the processed pages.
- bandwidth: not stated. No supported statement of bandwidth was extracted from the processed pages.
- cmrr: not stated. No supported statement of cmrr was extracted from the processed pages.
- power_consumption: not stated. No supported statement of power_consumption was extracted from the processed pages.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_variables: not stated. No design variables stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
