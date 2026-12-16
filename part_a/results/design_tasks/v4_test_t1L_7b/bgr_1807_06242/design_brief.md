# Design brief: bgr_1807_06242

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: High-Order Compensated Op-amp-less Bandgap Reference (bandgap)
- Function: A high-order compensated bandgap reference with improved temperature coefficient and power supply rejection ratio.
- Topology: Curvature compensation circuit using temperature characteristics of transistor's current gain β. (Fig. 7)

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- none stated

## Test conditions

- none stated

## Design variables

- Transistor sizes and their ratio.  
  Evidence: p. 1, II. LIMITATION OF FIRST ORDER COMPENSATION [d_texts_56]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **psrr** -50 dB (conditions: 1MHz)  
  Evidence: p. 1, A High-Order Compensated Op-amp-less Bandgap Refer [d_texts_2]
- **psrr** -38 dB (conditions: 1GHz)  
  Evidence: p. 1, A High-Order Compensated Op-amp-less Bandgap Refer [d_texts_2]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- process_node: not stated. No supported statement of process_node was extracted from the processed pages.
- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- output_voltage: not stated. No supported statement of output_voltage was extracted from the processed pages.
- temperature_coefficient: not stated. No supported statement of temperature_coefficient was extracted from the processed pages.
- power_consumption: not stated. No supported statement of power_consumption was extracted from the processed pages.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
