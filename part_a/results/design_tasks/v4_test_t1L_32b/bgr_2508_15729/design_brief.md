# Design brief: bgr_2508_15729

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: CMOS voltage reference (bandgap)
- Function: low-voltage CMOS voltage reference with curvature compensation
- Topology: PTAT, CTAT, curvature compensation, and output reference generator stages

## Design objectives (stated requirements)

- **drain_source_bias_voltage** 150 mV (conditions: for M1 and M2)  
  Evidence: p. 2, A. PTAT Circuit [d_texts_119]
- **output_reference_voltage** 205 mV  
  Evidence: p. 4, D. Output Reference Generator [d_texts_250]
- low temperature coefficient, low operating supply voltage, good line sensitivity, high power supply rejection ratio (PSRR), power efficiency  
  Evidence: p. 1, Harshith Reddy [d_texts_5]

## Fixed constraints / implementation

- **process_node** 90 nm  
  Evidence: p. 1, Harshith Reddy [d_texts_5]; p. 4, III. RESULTS OBTAINED [d_texts_252]; p. 6, IV. CONCLUSION [d_texts_376]
- **supply_voltage** 0.5 V  
  Evidence: p. 1, Harshith Reddy [d_texts_5]
- **thermal_voltage_at_high_temperature** 34.6 mV (conditions: at 130°C) **[ambiguous: ]**  
  Evidence: p. 2, A. PTAT Circuit [d_texts_119]
- **ctat_gate_voltage_slope** -0.43 mV/°C **[ambiguous: ]**  
  Evidence: p. 3, B. CTAT Circuit [d_texts_170]
- **temperature_range** -40 to 130 °C (conditions: Temp. Range)  
  Evidence: p. 5, TABLE I: [pdf_p5_t0_ocr4]

## Test conditions

- temperature range from -40°C to 130°C, supply voltage range from 0.5V to 3.3V, Monte Carlo simulations  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]

## Design variables

- aspect ratios of M1 and M2 (Np), resistor R1, cascode current mirrors (M3-M6), aspect ratio of M0, resistor R2, curvature compensation current (I_comp), feedback resistors R3  
  Evidence: p. 1, A. PTAT Circuit [d_texts_13]

## Design assets

- 90 nm process node, LVT transistor models, all-region MOSFET model  
  Evidence: p. 1, Harshith Reddy [d_texts_5]

## Ports

- VREF (output reference voltage)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]

## Reported results: measured

- **quiescent_current** 1.3 µA (conditions: at room temperature)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **power_consumption** 0.67 to 4.3 µW (conditions: supply voltage varies from 0.5V to 3.3V)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **output_reference_voltage_room_temperature** 205.5 mV (conditions: at 27°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **output_reference_voltage_min** 205.44 mV (conditions: at 8°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **output_reference_voltage_max** 206.01 mV (conditions: at 92°C)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **temperature_coefficient** 137 ppm/°C (conditions: without curvature compensation)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **maximum_deviation_without_compensation** 4.69 mV (conditions: without curvature compensation)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **temperature_coefficient** 16.28 ppm/°C (conditions: with curvature compensation)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **maximum_deviation_with_compensation** 0.57 mV (conditions: with curvature compensation)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_277]
- **ctat_slope** -0.549 nA/°C  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **ptat_slope** 0.731 nA/°C  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]
- **curvature_compensation_slope** 0.194 nA/°C (conditions: best fit)  
  Evidence: p. 4, III. RESULTS OBTAINED [d_texts_252]

## Reported results: simulated

- **reference_voltage** 204.85 mV (conditions: -40 °C to 130 °C)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]
- **temperature_coefficient** 16.28 ppm/°C (conditions: -40 °C to 130 °C)  
  Evidence: p. 6, IV. CONCLUSION [d_texts_376]

## Reported results: role unspecified

- **temperature_coefficient** 16.28 ppm/°C (conditions: -40 °C to 130 °C)  
  Evidence: p. 1, Harshith Reddy [d_texts_5]
- **reference_voltage** 205 mV  
  Evidence: p. 1, Harshith Reddy [d_texts_5]
- **line_sensitivity** 1.65 %/V  
  Evidence: p. 1, Harshith Reddy [d_texts_5]
- **psrr** -50 dB (conditions: 10 kHz)  
  Evidence: p. 1, Harshith Reddy [d_texts_5]
- **power_consumption** 0.67 µW  
  Evidence: p. 1, Harshith Reddy [d_texts_5]

## Missing information

- output_voltage: not stated. No supported statement of output_voltage was extracted from the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
