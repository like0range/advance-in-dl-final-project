# Design brief: lna_2512_00443

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: variable-gain low noise amplifier (LNA) (lna)
- Function: low-power variable-gain low noise amplifier for mm-wave applications
- Topology: two-stage cascode common source topology with SNIM and variable gain using an auxiliary transistor

## Design objectives (stated requirements)

- **input_impedance_real_part** 50 Ω (conditions: at resonance frequency)  
  Evidence: p. 2, A. Input Impedance Matching [d_texts_143]
- low power consumption  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_324]
- good input matching across gain settings  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_324]
- robustness against process variations  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_397]
- high frequency operation  
  Evidence: p. 6, IV. CONCLUSION [d_texts_456]

## Fixed constraints / implementation

- **process_node** 28 nm  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]; p. 3, III. RESULTS OBTAINED [d_texts_189]
- **supply_voltage** 0.7 V (conditions: forward body biasing)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]; p. 3, D. Forward Body Biasing [d_texts_187]; p. 4, III. RESULTS OBTAINED [d_texts_324]; p. 6, IV. CONCLUSION [d_texts_456]
- **supply_voltage** 0.9 V  
  Evidence: p. 3, D. Forward Body Biasing [d_texts_187]
- **body_bias_voltage** 0.55 V  
  Evidence: p. 3, D. Forward Body Biasing [d_texts_187]
- **threshold_voltage_before_body_bias** 0.46 V  
  Evidence: p. 3, D. Forward Body Biasing [d_texts_187]
- **body_leakage_current** 1.2 µA  
  Evidence: p. 3, D. Forward Body Biasing [d_texts_187]
- **power_consumption** 5.9 mW  
  Evidence: p. 3, D. Forward Body Biasing [d_texts_187]
- **capacitor_c0_value** 0.75 pF (conditions: operating frequency of 40 GHz)  
  Evidence: p. 3, C. Variable Gain [d_texts_160]
- **operating_frequency** 40 GHz  
  Evidence: p. 3, C. Variable Gain [d_texts_160]

## Test conditions

- simulation across process corners  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_398]
- frequency sweep from 34 GHz to 45 GHz  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_324]
- gain variation with V_ctrl  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- input-referred 1-dB compression point measurement  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]
- third-order intercept point (IIP3) measurement  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_393]

## Design variables

- control voltage V_ctrl  
  Evidence: p. 5, IV. CONCLUSION [d_texts_426]
- forward body biasing voltage  
  Evidence: p. 5, IV. CONCLUSION [d_texts_426]

## Design assets

- UMC 28nm CMOS technology  
  Evidence: p. 3, III. RESULTS OBTAINED [d_texts_189]

## Ports

- none stated

## Reported results: measured

- none stated

## Reported results: simulated

- **gain** 21 dB (conditions: at 40.5 GHz)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **noise_figure** 2.8 dB (conditions: at 40.5 GHz)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **power_consumption** 4.5 mW (conditions: supply of 0.7 V)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]; p. 6, IV. CONCLUSION [d_texts_456]
- **input_referred_1db_compression_point** -21 dBm (conditions: highest gain configuration)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **third_order_intercept_point_ip3** -7.8 dBm (conditions: highest gain configuration)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **input_referred_1db_compression_point** -14.8 dBm (conditions: lowest gain configuration)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **third_order_intercept_point_ip3** 1.2 dBm (conditions: lowest gain configuration)  
  Evidence: p. 1, A 40 GHz Low-Power Variable-Gain Low Noise Amplifi [d_texts_4]
- **ro_vg_minimum** 45 Ω  
  Evidence: p. 3, C. Variable Gain [d_texts_160]
- **s11_minimum** -26.3 dB (conditions: at 40 GHz)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_324]
- **s11_range** -10 to -10 dB (conditions: in the range of 34 GHz to 45 GHz)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_324]
- **gain** 21 dB (conditions: at 40.5 GHz with zero V ctrl)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **minimum_gain** 15 dB (conditions: at 39.75 GHz with 0.7 V V ctrl)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **frequency_difference_max_gain** 0.75 GHz (conditions: between maximum gain frequencies)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **3db_bandwidth_high_gain** 37 to 43.8 GHz (conditions: at the highest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_325]
- **phase_deviation_max** 8 ° (conditions: at 40 GHz)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]
- **noise_figure** 2.8 dB (conditions: at the highest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]
- **noise_figure** 5.5 dB (conditions: at the lowest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]
- **p1db_compression_point_high_gain** -21 dBm (conditions: at 42 GHz with the highest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]
- **p1db_compression_point_low_gain** -14.8 dBm (conditions: at the lowest gain bias)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_392]
- **iip3** -7.8 dBm (conditions: at the highest gain)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_393]
- **iip3** 1.2 dBm (conditions: at the lowest gain state)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_393]
- **gain** 16.8 dB (conditions: at slowest corner (SS))  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_398]
- **gain** 23.8 dB (conditions: at fastest corner (FF))  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_398]
- **power_consumption** 3.2 mW (conditions: at slowest corner (SS))  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_398]
- **power_consumption** 5.9 mW (conditions: at fastest corner (FF))  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_398]
- **gain** 21 dB (conditions: highest gain)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_456]
- **noise_figure** 2.8 dB (conditions: highest gain)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_456]
- **bandwidth** 3743.8 GHz  
  Evidence: p. 6, IV. CONCLUSION [d_texts_456]

## Reported results: role unspecified

- **noise_figure** 2.3 dB (conditions: with trade-off of reduced linearity and increased power consumption)  
  Evidence: p. 2, B. Noise Analysis [d_texts_156]

## Missing information

- s11: not stated. No supported statement of s11 was extracted from the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
