# Design brief: pa_2608_24687

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: two-stage cascode PA (pa)
- Function: wideband power amplifier for upper W -band and lower D -band applications
- Topology: not stated

## Design objectives (stated requirements)

- **f_max** 370 GHz  
  Evidence: p. 1, A. Load-Pull Simulation and Impedance Modeling [d_texts_14]

## Fixed constraints / implementation

- **process_node** 130 nm  
  Evidence: p. 1, An Efficient W D -/ -Band Power Amplifier in a 130 [d_texts_6]; p. 4, V. CONCLUSION [d_texts_251]
- **external_load_impedance** 50 Ω **[ambiguous: ]**  
  Evidence: p. 2, A. Load-Pull Simulation and Impedance Modeling [d_texts_74]
- **chip_size** 1030 to 490 µm **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 3, B. Band Pass Filter-Based Matching Network Design, Fig. 3 [d_texts_150]
- **base_bias_voltage_driver_stage** 0.8 V (conditions: Class-B operation)  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_154]
- **base_bias_voltage_output_stage** 0.85 V (conditions: Class-AB operation)  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_154]

## Test conditions

- small-signal characterization using E-, F-, and D-band extenders  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_156]
- large-signal characterization using F-band extender and VDI Erickson power meter  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_156]

## Design variables

- transistor size (10 µm)  
  Evidence: p. 1, A. Load-Pull Simulation and Impedance Modeling [d_texts_12]
- bias conditions (Class-B and Class-AB)  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_154]
- matching network parameters (R opt, C dev)  
  Evidence: p. 2, A. Load-Pull Simulation and Impedance Modeling [d_texts_74]

## Design assets

- Infineon Technologies' 130-nm SiGe BiCMOS process (B11HFC)  
  Evidence: p. 1, A. Load-Pull Simulation and Impedance Modeling [d_texts_14]

## Ports

- RF input  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_153]
- RF output  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_153]
- DC supply  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_154]

## Reported results: measured

- **small_signal_gain_bandwidth** 71 to 133 GHz  
  Evidence: p. 1, An Efficient W D -/ -Band Power Amplifier in a 130 [d_texts_6]
- **gain_flatness** 15.7 dB (conditions: 75-128 GHz)  
  Evidence: p. 1, An Efficient W D -/ -Band Power Amplifier in a 130 [d_texts_6]
- **gain_fluctuation** < 1 dB (conditions: 75-128 GHz)  
  Evidence: p. 1, An Efficient W D -/ -Band Power Amplifier in a 130 [d_texts_6]
- **saturated_output_power** 8.8 to 11.7 dBm (conditions: across the 90-130 GHz frequency range)  
  Evidence: p. 1, An Efficient W D -/ -Band Power Amplifier in a 130 [d_texts_6]; p. 4, IV. MEASUREMENT RESULTS [d_texts_248]
- **power_added_efficiency** 7.2 to 11.1 %  
  Evidence: p. 1, An Efficient W D -/ -Band Power Amplifier in a 130 [d_texts_6]
- **small_signal_bandwidth** 71 to 133 GHz **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_217]
- **gain** 16.7 dB  
  Evidence: p. 4, V. CONCLUSION [d_texts_251]
- **3db_gain_bandwidth** 71 to 133 GHz  
  Evidence: p. 4, V. CONCLUSION [d_texts_251]
- **1db_gain_bandwidth** 75 to 128 GHz  
  Evidence: p. 4, V. CONCLUSION [d_texts_251]
- **peak_saturated_output_power** 11.7 dBm  
  Evidence: p. 4, V. CONCLUSION [d_texts_251]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- operating_frequency: not stated. No supported statement of operating_frequency was extracted from the processed pages.
- p1db: not stated. No supported statement of p1db was extracted from the processed pages.
- topology_ref: not stated. No topology statement with evidence.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
