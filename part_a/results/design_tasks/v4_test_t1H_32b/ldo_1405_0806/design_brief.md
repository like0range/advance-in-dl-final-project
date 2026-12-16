# Design brief: ldo_1405_0806

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: capacitor-less LDO (ldo)
- Function: capacitor-less low-dropout voltage regulator for SoC applications
- Topology: multi-level current amplifier with transient enhancement network and 4pF Miller capacitor

## Design objectives (stated requirements)

- **required_on_chip_capacitor_value** 4 pF  
  Evidence: p. 1, 1 ． Instruction [d_texts_11]
- high stability over full load range  
  Evidence: p. 1, 1 ． Instruction [d_texts_11]
- fast transient response  
  Evidence: p. 1, DESIGN OF A CAPACITOR-LESS LOW-DROPOUT VOLTAGE REG [d_texts_7]
- low quiescent current  
  Evidence: p. 1, DESIGN OF A CAPACITOR-LESS LOW-DROPOUT VOLTAGE REG [d_texts_7]
- reduced silicon area due to minimal on-chip capacitance  
  Evidence: p. 1, 1 ． Instruction [d_texts_11]

## Fixed constraints / implementation

- **load_range_min** 1 mA (conditions: full load range) **[ambiguous: ]**  
  Evidence: p. 1, 1 ． Instruction [d_texts_11]
- **load_range_max** 200 mA (conditions: full load range) **[ambiguous: ]**  
  Evidence: p. 1, 1 ． Instruction [d_texts_11]
- **output_parasitic_capacitance** 10 to 100 pF **[ambiguous: ]**  
  Evidence: p. 2, ３． The LDO structure for SoC [d_texts_22]
- **miller_capacitance** 4 pF **[ambiguous: ]**  
  Evidence: p. 6, 6 ． Conclusion [d_texts_52]

## Test conditions

- AC open-loop response with 100mA load  
  Evidence: p. 5, ５． The simulation results [d_texts_44]
- static current measurement at different input voltages with 100mA load  
  Evidence: p. 5, ５． The simulation results [d_texts_44]

## Design variables

- Miller capacitor Cm  
  Evidence: p. 1, DESIGN OF A CAPACITOR-LESS LOW-DROPOUT VOLTAGE REG [d_texts_7]
- transient enhancement circuit parameters (e.g., C1, R22-R24, R28)  
  Evidence: p. 4, ４． The transient enhancement circuit [d_texts_40]

## Design assets

- 20V Bipolar process  
  Evidence: p. 5, ５． The simulation results [d_texts_44]
- Cadence software  
  Evidence: p. 5, ５． The simulation results [d_texts_44]

## Ports

- none stated

## Reported results: measured

- none stated

## Reported results: simulated

- **loop_gain** 58 dB (conditions: 100mA load current)  
  Evidence: p. 5, ５． The simulation results [d_texts_44]
- **phase_margin** 64 ° (conditions: 100mA load current)  
  Evidence: p. 5, ５． The simulation results [d_texts_44]
- **static_current** 45 uA (conditions: 100mA load current, varying input voltages)  
  Evidence: p. 5, ５． The simulation results [d_texts_44]
- **voltage_peak** 40 mV (conditions: VIN = -15V, load current changes from 1mA to 100mA)  
  Evidence: p. 5, ５． The simulation results [d_texts_47]
- **settling_time** 30 us (conditions: VIN = -15V, load current changes from 1mA to 100mA)  
  Evidence: p. 5, ５． The simulation results [d_texts_47]
- **peak_voltage_overshoot** 40 mV (conditions: load current change from 1mA to 100mA in 10us)  
  Evidence: p. 6, 6 ． Conclusion [d_texts_52]
- **static_current** 45 uA (conditions: input voltage range)  
  Evidence: p. 6, 6 ． Conclusion [d_texts_52]

## Reported results: role unspecified

- **peak_voltage_light_to_heavy_load_change** 40 mV (conditions: load changes from light to heavy)  
  Evidence: p. 1, DESIGN OF A CAPACITOR-LESS LOW-DROPOUT VOLTAGE REG [d_texts_7]

## Missing information

- process_node: not stated. No supported statement of process_node was extracted from the processed pages.
- input_voltage: not stated. No supported statement of input_voltage was extracted from the processed pages.
- output_voltage: not stated. No supported statement of output_voltage was extracted from the processed pages.
- dropout_voltage: not stated. No supported statement of dropout_voltage was extracted from the processed pages.
- load_current: not stated. No supported statement of load_current was extracted from the processed pages.
- quiescent_current: not stated. No supported statement of quiescent_current was extracted from the processed pages.
- psrr: not stated. No supported statement of psrr was extracted from the processed pages.
- load_capacitance: not stated. No supported statement of load_capacitance was extracted from the processed pages.
- undershoot: not stated. No supported statement of undershoot was extracted from the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
