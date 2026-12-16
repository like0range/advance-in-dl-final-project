# Design brief: opamp_2309_04863

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: not stated
- Function: low-power high-gain Op-Amp for biomedical applications
- Topology: not stated

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- **process_node** 65 nm  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **supply_voltage** 0.9 V  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]

## Test conditions

- none stated

## Design variables

- compensation capacitor Cc  
  Evidence: p. 2, E. Design Equations and Methodology [d_texts_32]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **power_consumption** 0.29 mW  
  Evidence: p. 4, IV. CONCLUSION [d_texts_80]; p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **dc_gain** 40.4 dB  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **unity_gain_bandwidth** 60 MHz  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]
- **slew_rate** 18 V/µs  
  Evidence: p. 5, IV. CONCLUSION, Table III [d_tables_2]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- circuit_type: not stated. Circuit type not extracted with evidence.
- topology_ref: not stated. No topology statement with evidence.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
