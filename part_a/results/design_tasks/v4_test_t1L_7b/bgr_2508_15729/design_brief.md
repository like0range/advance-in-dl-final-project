# Design brief: bgr_2508_15729

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: Voltage reference (bandgap)
- Function: not stated
- Topology: not stated

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- **temperature_coefficient** 16.28 ppm/°C **[ambiguous: ]**  
  Evidence: p. 1, Harshith Reddy [d_texts_5]
- **min_supply_voltage** 0.5 V **[ambiguous: ]**  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_354]
- **supply_range** 0.5 to 3.3 V **[ambiguous: ]**  
  Evidence: p. 5, III. RESULTS OBTAINED [d_texts_354]
- **process_node** 90 nm  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]
- **power_consumption** 670 nW  
  Evidence: p. 5, TABLE I: [pdf_p5_t0_ocr4]
- **temp_range** -40 to 130 °C  
  Evidence: p. 5, TABLE I: [pdf_p5_t0_ocr4]

## Test conditions

- none stated

## Design variables

- none stated

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **ctat_slope** -0.549 nA/°C  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **ptat_slope** 0.731 nA/°C  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **curvature_compensation_slope** 0.194 nA/°C  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **temperature_coefficient** 137 ppm/°C (conditions: -40°C to 130°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **temperature_coefficient** 16.28 ppm/°C (conditions: -40°C to 130°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **reference_voltage_room_temperature** 205.5 mV  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **reference_voltage_min** 205.44 mV (conditions: 8°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **reference_voltage_max** 206.01 mV (conditions: 92°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **psrr** @10 kHz 350 dB  
  Evidence: p. 5, TABLE I: [pdf_p5_t0_ocr4]

## Reported results: simulated

- **reference_voltage** 204.85 mV  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]
- **temperature_coefficient** 16.28 ppm/°C  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]

## Reported results: role unspecified

- none stated

## Missing information

- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- output_voltage: not stated. No supported statement of output_voltage was extracted from the processed pages.
- topology_ref: not stated. No topology statement with evidence.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- test_conditions: not stated. No test conditions stated in the processed pages.
- design_variables: not stated. No design variables stated in the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
