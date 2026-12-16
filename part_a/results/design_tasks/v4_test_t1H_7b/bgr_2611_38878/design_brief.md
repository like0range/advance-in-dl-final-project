# Design brief: bgr_2611_38878

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: not stated
- Function: not stated
- Topology: not stated

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- **supply_voltage** 1.8 V  
  Evidence: p. 2, III. PROPOSED CIRCUIT DESIGN [d_texts_56]; p. 8, V. CONCLUSION [d_texts_140]

## Test conditions

- none stated

## Design variables

- none stated

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **temperature_coefficient** < 15 ppm/°C (conditions: over a temperature range four times wider)  
  Evidence: p. 7, A. Reference Voltage vs. Temperature [d_texts_131]

## Reported results: simulated

- **dc_gain** 65 dB  
  Evidence: p. 5, C. BGR Core Design [d_texts_108]
- **opamp_gain** 65 dB  
  Evidence: p. 8, V. CONCLUSION [d_texts_140]

## Reported results: role unspecified

- none stated

## Missing information

- process_node: not stated. No supported statement of process_node was extracted from the processed pages.
- power_consumption: not stated. No supported statement of power_consumption was extracted from the processed pages.
- circuit_type: not stated. Circuit type not extracted with evidence.
- topology_ref: not stated. No topology statement with evidence.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_variables: not stated. No design variables stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
