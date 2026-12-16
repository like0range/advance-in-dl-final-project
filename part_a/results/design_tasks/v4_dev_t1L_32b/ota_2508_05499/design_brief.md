# Design brief: ota_2508_05499

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: four-stage OTA (ota)
- Function: ultra-low-power four-stage OTA with minimal components and 100X load range
- Topology: not stated

## Design objectives (stated requirements)

- **load_range** 100  
  Evidence: p. 2, II. PROPOSED OTA ARCHITECTURE [d_texts_127]
- **minimum_drivable_load_capacitance** < 10 pF (conditions: damping_factor = 0.5)  
  Evidence: p. 2, A. Small-Signal Stability Analysis [d_texts_147]
- **phase_margin** 45 degrees (conditions: maximum_load_capacitance)  
  Evidence: p. 2, A. Small-Signal Stability Analysis [d_texts_147]
- wide load range (>100X)  
  Evidence: p. 1, 0.6-V, µW-Power 4-Stage OTA with Minimal Component [d_texts_4]
- minimal component count  
  Evidence: p. 1, 0.6-V, µW-Power 4-Stage OTA with Minimal Component [d_texts_4]
- high power efficiency  
  Evidence: p. 1, 0.6-V, µW-Power 4-Stage OTA with Minimal Component [d_texts_4]

## Fixed constraints / implementation

- **supply_voltage** 0.6 V **[ambiguous: ]**  
  Evidence: p. 1, 0.6-V, µW-Power 4-Stage OTA with Minimal Component [d_texts_2]; p. 3, IV. MEASUREMENT RESULTS [d_texts_185]; p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **fom_l_improvement_ratio** > 3.7 X (conditions: large-signal) **[ambiguous: ]**  
  Evidence: p. 1, 0.6-V, µW-Power 4-Stage OTA with Minimal Component [d_texts_4]
- **fom_s_improvement_ratio** > 11.3 X (conditions: small-signal) **[ambiguous: ]**  
  Evidence: p. 1, 0.6-V, µW-Power 4-Stage OTA with Minimal Component [d_texts_4]
- **process_node** 180 nm  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_184]; p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **bias_current** 200 nA **[ambiguous: ]**  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_184]
- **area** 0.024 mm²  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **number_of_stages** 4 **[ambiguous: ]**  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **number_of_transistors** 14 (conditions: excluding biasing transistors)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **number_of_dice_tested** 10  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]

## Test conditions

- dynamic open-loop response under load capacitance CL of 10 pF and 1 nF  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_186]
- large-signal step response in unity-gain configuration under 10 pF and 1 nF load  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_187]
- input common-mode range under 0.6-V supply  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_187]
- total harmonic distortion in unity-gain closed-loop configuration  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_187]
- Monte Carlo characterization across 10 die samples  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_188]

## Design variables

- transistor W/L ratios (e.g., M1-M14)  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_184]
- bias current IB  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_184]
- compensation capacitor Cm  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS [d_texts_365]
- RC compensation network (Ra, Ca)  
  Evidence: p. 2, II. PROPOSED OTA ARCHITECTURE [d_texts_127]

## Design assets

- 180 nm process  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_184]

## Ports

- VIN+ (V_in+), VIN- (V_in-), VOUT (V_out)  
  Evidence: p. 1, II. PROPOSED OTA ARCHITECTURE [d_texts_16]

## Reported results: measured

- **load_capacitance** < 10 pF (conditions: acceptable phase margin)  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_186]
- **load_capacitance** > 1 nF (conditions: acceptable phase margin)  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_186]
- **load_range** > 100 X  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_186]
- **input_common_mode_range** 0.45 V (conditions: 0.6-V supply)  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_187]
- **offset_voltage** 3.35 mV (conditions: across dice)  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_188]
- **unity_gain_bandwidth** 192 kHz (conditions: 1-nF load, averaged across ten dice)  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_353]
- **dc_gain** 119.3 dB (conditions: averaged across ten dice)  
  Evidence: p. 3, V. REMARKS AND CONCLUSIONS [d_texts_355]
- **settling_time** 13.5 µs (conditions: ±25 mV step, 1 nF load)  
  Evidence: p. 3, V. REMARKS AND CONCLUSIONS [d_texts_355]
- **slew_rate** 118.5 V/ms (conditions: averaged across dice, 1 nF load)  
  Evidence: p. 3, V. REMARKS AND CONCLUSIONS [d_texts_355]
- **power_consumption** 1.65 µW (conditions: averaged across dice)  
  Evidence: p. 3, V. REMARKS AND CONCLUSIONS [d_texts_355]
- **power_consumption** 1.65 µW (conditions: avg over 10 samples)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **gain** 119 dB (conditions: avg over 10 samples)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **unity_gain_bandwidth** 0.192 MHz (conditions: avg over 10 samples)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **slew_rate** 0.118 V/µs (conditions: avg over 10 samples)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **output_offset_voltage** 3.35 mV  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **cmrr** 182 dB (conditions: @DC)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **psrr** 51 dB (conditions: @1 kHz)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **noise** 750 nV/√Hz (conditions: @1 kHz)  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **figure_of_merit_small_signal** 116.4 P·W⁻¹·MHz⁻¹  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]
- **figure_of_merit_large_signal** 71.5 P·W⁻¹·(V/µs)⁻¹  
  Evidence: p. 4, V. REMARKS AND CONCLUSIONS, Table II [d_tables_0]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- topology_ref: not stated. No topology statement with evidence.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
