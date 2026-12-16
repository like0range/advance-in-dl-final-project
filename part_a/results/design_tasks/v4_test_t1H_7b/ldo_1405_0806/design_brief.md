# Design brief: ldo_1405_0806

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: capacitor-less LDO (ldo)
- Function: low-dropout voltage regulator
- Topology: Multi-level current amplifier combined with a transient response enhancement network

## Design objectives (stated requirements)

- high stability and fast transient response  
  Evidence: p. 1, 1 ． Instruction [d_texts_11]

## Fixed constraints / implementation

- **output_capacitance** 10 pF  
  Evidence: p. 2, ３． The LDO structure for SoC [d_texts_22]

## Test conditions

- load transient from 1mA to 100mA  
  Evidence: p. 5, ５． The simulation results [d_texts_47]

## Design variables

- Miller capacitor Cm  
  Evidence: p. 1, DESIGN OF A CAPACITOR-LESS LOW-DROPOUT VOLTAGE REG [d_texts_7]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- none stated

## Reported results: simulated

- **loop_gain** 58 dB (conditions: 100mA load current)  
  Evidence: p. 5, ５． The simulation results [d_texts_44]
- **static_current** 45 uA (conditions: 100mA load current at different input voltages)  
  Evidence: p. 5, ５． The simulation results [d_texts_44]

## Reported results: role unspecified

- none stated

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
- settling_time: not stated. No supported statement of settling_time was extracted from the processed pages.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
