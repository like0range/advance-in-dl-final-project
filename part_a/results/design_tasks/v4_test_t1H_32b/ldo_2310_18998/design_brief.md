# Design brief: ldo_2310_18998

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: capacitor-less analog LDO (ldo)
- Function: low-dropout regulator with dual-range load current capability
- Topology: not stated

## Design objectives (stated requirements)

- minimal settling time  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- low quiescent current  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- small voltage fluctuations  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- compact area  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]

## Fixed constraints / implementation

- **process_node** 65 nm  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]; p. 3, III. MEASUREMENT RESULTS [d_texts_29]; p. 4, IV. CONCLUSION [d_texts_41]
- **supply_voltage** 1.5 V  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]; p. 2, A. Bias Switching for Dual-Range Load Currents, Fig. 3 [d_texts_21]
- **output_voltage** 1.2 V  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]; p. 2, A. Bias Switching for Dual-Range Load Currents [d_texts_19]
- **load_current_range_low_mode** 0 to 500 µA (conditions: low current mode) **[ambiguous: ]**  
  Evidence: p. 2, A. Bias Switching for Dual-Range Load Currents [d_texts_19]
- **load_current_range_high_mode** 5 to 15 mA (conditions: high current mode) **[ambiguous: ]**  
  Evidence: p. 2, A. Bias Switching for Dual-Range Load Currents [d_texts_22]
- **area** 0.165 mm^2  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_29]; p. 4, IV. CONCLUSION [d_texts_41]
- **load_capacitance** 160 pF  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_29]
- **current_ratio** 1 to 4 **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 3, B. Stability Analysis [d_texts_27]
- **quiescent_current** 3 µA  
  Evidence: p. 4, IV. CONCLUSION [d_texts_41]
- **quiescent_current** 50 to 110 µA  
  Evidence: p. 4, IV. CONCLUSION [d_texts_41]

## Test conditions

- AC open-loop response with 10 pF load  
  Evidence: p. 2, A. Bias Switching for Dual-Range Load Currents, Fig. 3 [d_texts_21]
- measured PSR at different load currents **[ambiguous]**  
  Evidence: p. 3, III. MEASUREMENT RESULTS, Fig. 5 [d_pictures_4]
- measured transient response for load current stepping from 0 to 15mA **[ambiguous]**  
  Evidence: p. 3, III. MEASUREMENT RESULTS, Fig. 6 [d_pictures_5]
- measured quiescent currents for dual-range vs. conventional LDO architectures **[ambiguous]**  
  Evidence: p. 4, III. MEASUREMENT RESULTS, Fig. 7 [d_pictures_6]

## Design variables

- on-chip compensation capacitor (CC)  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- on-chip load capacitor (CLOAD)  
  Evidence: p. 2, I. INTRODUCTION [d_texts_13]

## Design assets

- 65nm TSMC LP process  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_29]

## Ports

- VIN  
  Evidence: p. 2, II. CIRCUIT IMPLEMENTATION [d_texts_16]
- VOUT  
  Evidence: p. 2, II. CIRCUIT IMPLEMENTATION [d_texts_16]

## Reported results: measured

- **quiescent_current** 3 µA (conditions: 0-500 µA load current range)  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **quiescent_current** 50 µA (conditions: 5-15mA load current range)  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **load_current_switch_time** 80 ns (conditions: switching from 0 to 15mA)  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **undershoot** 100 mV (conditions: switching from 0 to 15mA within 80ns)  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **current_efficiency** 99.98 %  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **quiescent_current** 3 µA (conditions: low current mode)  
  Evidence: p. 2, A. Bias Switching for Dual-Range Load Currents [d_texts_19]; p. 3, III. MEASUREMENT RESULTS [d_texts_29]
- **quiescent_current** 50 to 110 µA (conditions: high current mode)  
  Evidence: p. 2, A. Bias Switching for Dual-Range Load Currents [d_texts_22]
- **quiescent_current** 50 to 110 µA (conditions: load current ranging from 5mA to 15mA)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_32]
- **psrr** 40 dB (conditions: up to 10kHz)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_33]
- **psrr** >= 32 dB (conditions: both low and high current modes)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_33]
- **psrr** < 40 dB (conditions: up to 10kHz)  
  Evidence: p. 4, IV. CONCLUSION [d_texts_41]

## Reported results: simulated

- **unity_gain_bandwidth** 4.5 MHz (conditions: low current mode)  
  Evidence: p. 3, B. Stability Analysis [d_texts_27]
- **unity_gain_bandwidth** 165 MHz (conditions: high current mode)  
  Evidence: p. 3, B. Stability Analysis [d_texts_27]

## Reported results: role unspecified

- **fom** 0.21 ps  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]; p. 4, IV. CONCLUSION [d_texts_41]
- **transient_response_time** 1.07 ns  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_39]
- **output_voltages_overshoot** 60 mV  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_38]
- **output_voltages_undershoot** 100 mV  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_38]
- **rising_edge_time** 80 ns  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_38]
- **falling_edge_time** 80 ns  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_38]
- **settling_time** < 500 ns (conditions: transition from low to high current mode)  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_38]
- **dropout_voltage** 300 mV  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **load_current** 15 mA (conditions: maximum)  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **psrr** -43 to -8 dB (conditions: at 10kHz)  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **total_capacitance** 200 pF  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]

## Missing information

- topology_ref: not stated. No topology statement with evidence.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
