# Design brief: ldo_2310_18998

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: capacitor-less low-dropout regulator (LDO) (ldo)
- Function: low-dropout regulator with dual-range load currents for biomedical applications
- Topology: flipped voltage follower (FVF) configuration with a super source follower buffer (Fig. 2)

## Design objectives (stated requirements)

- low quiescent current and fast transient response  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]

## Fixed constraints / implementation

- **bias_current_low** 3 µA  
  Evidence: p. 2, A. Bias Switching for Dual-Range Load Currents [d_texts_19]
- **process_node** 65 nm  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_29]
- **active_chip_area** 0.165 mm^2  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_29]
- **output_voltage** 1.2 V  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **dropout_voltage** 300 mV  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **la_max** 15 mA  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **max_current_eff** 99.98 %  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **tr** 1.07 ns  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **total_capacitance** 200 pF  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]

## Test conditions

- none stated

## Design variables

- on-chip compensation capacitor (CC)  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **bias_current** 3 µA  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **bias_current** 50 µA  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]
- **quiescent_current** 3 µA (conditions: low current mode)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_29]
- **quiescent_current** 50 to 110 µA (conditions: load current ranging from 5mA to 15mA)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_32]
- **psrr** 40 dB (conditions: 1kHz to 10MHz frequency range, no load case)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_33]
- **psrr** 32 dB (conditions: 1kHz to 10MHz frequency range, no load case)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_33]
- **quiescent_current_reduction_factor** 14 x  
  Evidence: p. 4, III. MEASUREMENT RESULTS [d_texts_38]
- **psrr** -43 to -8 dB  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]
- **operating_frequency** 1 MHz  
  Evidence: p. 4, TABLE I [pdf_p4_t0_ocr4]

## Reported results: simulated

- **unity_gain_bandwidth** 4.5 MHz (conditions: low current mode)  
  Evidence: p. 3, B. Stability Analysis [d_texts_27]
- **unity_gain_bandwidth** 165 MHz (conditions: high current mode)  
  Evidence: p. 3, B. Stability Analysis [d_texts_27]

## Reported results: role unspecified

- **fom_improvement_ratio** 0.21 ps  
  Evidence: p. 1, A 0.21-ps FOM Capacitor-Less Analog LDO with Dual- [d_texts_3]

## Missing information

- input_voltage: not stated. No supported statement of input_voltage was extracted from the processed pages.
- load_current: not stated. No supported statement of load_current was extracted from the processed pages.
- load_capacitance: not stated. No supported statement of load_capacitance was extracted from the processed pages.
- undershoot: not stated. No supported statement of undershoot was extracted from the processed pages.
- settling_time: not stated. No supported statement of settling_time was extracted from the processed pages.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
