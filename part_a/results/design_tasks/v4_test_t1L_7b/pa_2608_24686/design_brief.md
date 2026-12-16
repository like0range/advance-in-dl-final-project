# Design brief: pa_2608_24686

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: two-stage fully differential cascode PA (pa)
- Function: high output power and efficiency
- Topology: fully differential cascode PA with EDMOS transistors and transformer-balun co-design

## Design objectives (stated requirements)

- **optimal_load_impedance** 50 Ω  
  Evidence: p. 2, B. Transformer and Balun Design [d_texts_76]

## Fixed constraints / implementation

- **neutralization_capacitor_value** 58 fF **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_74]
- **compensating_inductor_value** 8 nH **[ambiguous: ]**  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_74]
- **gate_finger_width** 1 µm  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_57]
- **gate_length** 24 nm  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_57]
- **process_node** 22 nm  
  Evidence: p. 4, A. Small-Siganl S-Parameter Measurements, Table 1 [d_tables_0]
- **supply_voltage** 1.2 to 2.4 V **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 4, A. Small-Siganl S-Parameter Measurements, Table 1 [d_tables_0]
- **operating_frequency** 50 GHz **[ambiguous: ]**  
  Evidence: p. 4, A. Small-Siganl S-Parameter Measurements, Table 1 [d_tables_0]

## Test conditions

- small-signal S-parameter measurements, CW large-signal measurements  
  Evidence: p. 3, IV. MEASUREMENT RESULTS [d_texts_117]

## Design variables

- neutralization capacitor Cn and compensating inductor Ls  
  Evidence: p. 2, A. Device Core Selection and Design [d_texts_74]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **power_added_efficiency** 21 % (conditions: 50 GHz)  
  Evidence: p. 4, B. Large-Signal CW Measurements [d_texts_191]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- saturated_output_power: not stated. No supported statement of saturated_output_power was extracted from the processed pages.
- p1db: not stated. No supported statement of p1db was extracted from the processed pages.
- gain: not stated. No supported statement of gain was extracted from the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
