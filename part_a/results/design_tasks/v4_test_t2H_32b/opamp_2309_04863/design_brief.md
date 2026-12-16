# Design brief: opamp_2309_04863

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: two-stage operational amplifier (op_amp)
- Function: low-power high-gain operational amplifier for biomedical applications
- Topology: two-stage Miller-compensated topology

## Design objectives (stated requirements)

- **phase_margin** < 60 degrees (conditions: unstable signal response)  
  Evidence: p. 2, E. Design Equations and Methodology [d_texts_32]
- low-noise, low-power amplifier for enhanced measurement accuracy and reliability in biomedical signal analysis  
  Evidence: p. 1, I. INTRODUCTION [d_texts_10]
- improved monitoring quality and efficiency for medical professionals and patients  
  Evidence: p. 1, I. INTRODUCTION [d_texts_10]

## Fixed constraints / implementation

- **process_node** 65 nm **[ambiguous: ]**  
  Evidence: p. 1, Design of a Low-Power High-Gain Bio-Medical Operat [d_texts_5]; p. 3, E. Design Equations and Methodology, Fig. 4 [d_texts_48]; p. 4, F. Calculated Dimensions of the MOSFETs [d_texts_70]; p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **process_node** 180 nm **[ambiguous: ]**  
  Evidence: p. 3, E. Design Equations and Methodology, Fig. 4 [d_texts_48]
- **transistor_length** 65 to 180 nm (conditions: pMOS devices) **[ambiguous: ]**  
  Evidence: p. 3, E. Design Equations and Methodology, Fig. 4 [d_texts_48]
- **supply_voltage** 0.9 V  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **load_capacitance** 4 pF  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **common_mode_input_low** <= 0.125 V **[ambiguous: ]**  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **common_mode_input_high** >= 5 V **[ambiguous: ]**  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]

## Test conditions

- AC analysis **[ambiguous]**  
  Evidence: p. 5, IV. CONCLUSION, Fig. 7 [d_pictures_10]

## Design variables

- transistor W/L dimensions (M1, M2, M3, M4, M5, M6) **[ambiguous]**  
  Evidence: p. 4, F. Calculated Dimensions of the MOSFETs, Table II [d_tables_1]
- compensation capacitor Cc  
  Evidence: p. 2, E. Design Equations and Methodology [d_texts_30]
- bias currents (ID1, ID5)  
  Evidence: p. 2, E. Design Equations and Methodology [d_texts_35]

## Design assets

- TSMC 65nm technology, tsmcN65 library, nch lvt mac, pch lvt mac  
  Evidence: p. 1, A. Choice of Devices [d_texts_14]

## Ports

- VIN+, VIN-, VOUT, VDD, GND  
  Evidence: p. 2, E. Design Equations and Methodology [d_texts_24]

## Reported results: measured

- none stated

## Reported results: simulated

- none stated

## Reported results: role unspecified

- **dc_gain** 40.4 dB  
  Evidence: p. 4, IV. CONCLUSION [d_texts_80]; p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **unity_gain_bandwidth** 60 MHz  
  Evidence: p. 4, IV. CONCLUSION [d_texts_80]; p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **power_consumption** 0.29 mW  
  Evidence: p. 4, IV. CONCLUSION [d_texts_80]; p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **input_noise** 8 nV/sqrt(Hz)  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **phase_margin** 61.3 degrees  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **cmrr** 68 dB  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **slew_rate** 18 V/us  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]

## Missing information

- none recorded

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
