# Design brief: pa_2608_24686

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: two-stage cascode power amplifier (PA) (pa)
- Function: compact, fully differential, two-stage V-band cascode power amplifier for high output power and efficiency
- Topology: fully differential two-stage cascode topology with EDMOS transistors, transformer baluns, and optimized device core

## Design objectives (stated requirements)

- **optimal_load_resistance_r_opt** 50 Ω  
  Evidence: p. 2, B. Transformer and Balun Design [d_texts_76]
- **optimal_load_capacitance_c_par** 90 fF  
  Evidence: p. 2, B. Transformer and Balun Design [d_texts_76]
- high output power and efficiency within a compact core area  
  Evidence: p. 4, V. CONCLUSION [d_texts_193]
- high power density  
  Evidence: p. 4, V. CONCLUSION [d_texts_193]

## Fixed constraints / implementation

- **gate_finger_width** 1 µm **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_57]
- **gate_length** 24 nm **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_57]
- **neutralization_capacitor_c_n** 58 fF **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_74]
- **compensating_inductor_l_s** 8 nH **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_74]
- **neutralization_capacitor_common_source_driver** 31 fF **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_74]

## Test conditions

- **operating_frequency** 50 GHz  
  Evidence: p. 1, An Ultra-Compact Differential V -Band Power Amplif [d_texts_7]
- small-signal S-parameter measurements using Keysight PNA-X  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_117]
- large-signal CW measurements using external signal generator and power meter  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_117]
- frequency sweep from 46 to 54 GHz  
  Evidence: p. 4, B. Large-Signal CW Measurements [d_texts_191]

## Design variables

- unit EDMOS transistor dimensions (gate finger width, gate length, number of gate fingers)  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_57]
- number of unit EDMOS devices in common-source and common-gate stages  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_57]

## Design assets

- 22nm FD-SOI CMOS process (22FDX+)  
  Evidence: p. 1, An Ultra-Compact Differential V -Band Power Amplif [d_texts_7]

## Ports

- RF_in  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_114]
- RF_out  
  Evidence: p. 3, III. CIRCUIT IMPLEMENTATION [d_texts_114]

## Reported results: measured

- **saturated_output_power** 18.8 dBm (conditions: 50 GHz)  
  Evidence: p. 1, An Ultra-Compact Differential V -Band Power Amplif [d_texts_7]
- **p1db** 18.1 dBm (conditions: 50 GHz)  
  Evidence: p. 1, An Ultra-Compact Differential V -Band Power Amplif [d_texts_7]
- **power_added_efficiency** 21 % (conditions: 50 GHz, at P1dB)  
  Evidence: p. 1, An Ultra-Compact Differential V -Band Power Amplif [d_texts_7]
- **pa_efficiency_at_p1db** 21 % (conditions: 50 GHz)  
  Evidence: p. 4, V. CONCLUSION [d_texts_193]
- **p1db_compression_point_frequency_range** 46 to 54 GHz  
  Evidence: p. 4, B. Large-Signal CW Measurements [d_texts_191]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- process_node: not stated. No supported statement of process_node was extracted from the processed pages.
- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- gain: not stated. No supported statement of gain was extracted from the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
