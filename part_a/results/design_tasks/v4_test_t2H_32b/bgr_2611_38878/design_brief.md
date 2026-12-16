# Design brief: bgr_2611_38878

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: 0.9V Bandgap Reference (BGR) (bandgap)
- Function: sub-1 V bandgap reference with low temperature coefficient over a wide temperature range
- Topology: opamp-based β-multiplier topology combining PTAT current generator, CTAT V BE stage, two-stage operational amplifier, and start-up circuit

## Design objectives (stated requirements)

- achieve low temperature coefficient (TC) over a wide temperature range  
  Evidence: p. 1, Dr. Akhil Masurkar [d_texts_7]
- maintain stable output voltage under wide PVT variations  
  Evidence: p. 1, Dr. Akhil Masurkar [d_texts_7]
- generate a sub-1 V reference while preserving low TC  
  Evidence: p. 1, I. INTRODUCTION [d_texts_21]

## Fixed constraints / implementation

- **output_voltage** 0.9 V **[ambiguous: ]**  
  Evidence: p. 1, Contributions [d_texts_26]
- **process_node** 180 nm  
  Evidence: p. 1, Contributions [d_texts_26]; p. 8, V. CONCLUSION [d_texts_140]
- **temperature_range** -200 to 200 °C **[ambiguous: ]**  
  Evidence: p. 1, Contributions [d_texts_26]
- **supply_voltage** 1.8 V  
  Evidence: p. 2, III. PROPOSED CIRCUIT DESIGN [d_texts_56]; p. 8, V. CONCLUSION [d_texts_140]
- **output_capacitance** 2 pF  
  Evidence: p. 5, C. BGR Core Design [d_texts_103]
- **temperature_span** 400 °C **[ambiguous: ]**  
  Evidence: p. 8, V. CONCLUSION [d_texts_140]
- **opamp_gain** 65 dB **[ambiguous: ]**  
  Evidence: p. 8, V. CONCLUSION [d_texts_140]

## Test conditions

- DC operating point analysis  
  Evidence: p. 6, IV. SIMULATION RESULTS AND DISCUSSION [d_texts_122]
- temperature sweep from -200°C to +200°C  
  Evidence: p. 6, IV. SIMULATION RESULTS AND DISCUSSION [d_texts_122]
- transient analysis of start-up circuit  
  Evidence: p. 6, D. Start-Up Circuit [d_texts_119]
- power consumption estimation  
  Evidence: p. 8, V. CONCLUSION [d_texts_140]

## Design variables

- emitter-area ratio N = 8 for dual PNP BJTs  
  Evidence: p. 3, III. PROPOSED CIRCUIT DESIGN [d_texts_59]
- resistor network (R1, R2, R3, R4)  
  Evidence: p. 3, III. PROPOSED CIRCUIT DESIGN [d_texts_59]
- two-stage operational amplifier with 65 dB open-loop gain  
  Evidence: p. 3, III. PROPOSED CIRCUIT DESIGN [d_texts_59]
- start-up circuit with RC time delay  
  Evidence: p. 5, D. Start-Up Circuit [d_texts_110]

## Design assets

- GPDK 180nm CMOS process design kit  
  Evidence: p. 2, III. PROPOSED CIRCUIT DESIGN [d_texts_56]

## Ports

- VDD  
  Evidence: p. 2, III. PROPOSED CIRCUIT DESIGN [d_texts_56]
- GND  
  Evidence: p. 2, III. PROPOSED CIRCUIT DESIGN [d_texts_56]

## Reported results: measured

- none stated

## Reported results: simulated

- **temperature_coefficient** 7.09 ppm/°C (conditions: -200 °C to +200 °C)  
  Evidence: p. 1, Contributions [d_texts_26]
- **temperature_coefficient** 7.09 ppm/°C (conditions: over a 400 °C span)  
  Evidence: p. 2, D. Gap Analysis and Motivation for This Work [d_texts_54]
- **dc_gain** 65 dB  
  Evidence: p. 5, C. BGR Core Design [d_texts_108]
- **temperature_coefficient** 7.09 ppm/°C (conditions: -200°C to +200°C)  
  Evidence: p. 6, IV. SIMULATION RESULTS AND DISCUSSION [d_texts_122]; p. 8, C. Performance Summary [d_texts_138]
- **reference_voltage_range** 897.8 to 900.4 mV (conditions: -200 °C to +200 °C)  
  Evidence: p. 7, A. Reference Voltage vs. Temperature [d_texts_126]
- **total_variation_in_reference_voltage** 2.55 mV (conditions: -200 °C to +200 °C)  
  Evidence: p. 7, A. Reference Voltage vs. Temperature [d_texts_126]
- **quiescent_power_consumption** 162 µW  
  Evidence: p. 8, V. CONCLUSION [d_texts_140]

## Reported results: role unspecified

- none stated

## Missing information

- psrr: not stated. No supported statement of psrr was extracted from the processed pages.
- power_consumption: not stated. No supported statement of power_consumption was extracted from the processed pages.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
