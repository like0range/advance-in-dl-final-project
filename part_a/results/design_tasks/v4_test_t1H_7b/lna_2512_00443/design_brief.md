# Design brief: lna_2512_00443

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: two-stage cascode common source topology (other)
- Function: low-power variable-gain low noise amplifier
- Topology: two-stage cascode common source topology with SNIM and variable gain using an auxiliary transistor (Fig. 2)

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- **supply_voltage** 0.7 V  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]; p. 3, D. Forward Body Biasing [d_texts_187]; p. 4, III. RESULTS OBTAINED [d_texts_324]
- **process_node** 28 nm  
  Evidence: p. 3, III. RESULTS OBTAINED [d_texts_189]

## Test conditions

- none stated

## Design variables

- control bias voltage Vctrl  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **peak_dc_gain** 21 dB (conditions: 40.5 GHz)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **noise_figure** 2.8 dB (conditions: 40.5 GHz)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **power_consumption** 4.5 mW  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **noise_figure** 2.3 dB  
  Evidence: p. 2, B. Noise Analysis [d_texts_156]
- **dc_gain** 21 dB (conditions: highest gain, V ctrl = 0)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_456]
- **unity_gain_bandwidth** 3743.8 GHz (conditions: highest gain, V ctrl = 0)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_456]

## Reported results: simulated

- **small_signal_resistance** <= 45 Ω (conditions: operating frequency of 40 GHz)  
  Evidence: p. 3, C. Variable Gain [d_texts_160]
- **dc_gain** 21 dB (conditions: 40.5 GHz, zero V ctrl)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **dc_gain** 15 dB (conditions: 39.75 GHz, 0.7 V V ctrl)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **dc_gain_bandwidth_maximum** 6.8 GHz (conditions: 37 GHz to 43.8 GHz, highest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **noise_figure** 2.8 dB (conditions: 42 GHz, highest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]

## Reported results: role unspecified

- none stated

## Missing information

- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
