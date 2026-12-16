# Design brief: bgr_1807_06242

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: Op-amp-less Bandgap Reference (bandgap)
- Function: High-Order Compensated Op-amp-less Bandgap Reference with improved temperature stability and PSRR
- Topology: not stated

## Design objectives (stated requirements)

- none stated

## Fixed constraints / implementation

- **process_node** 0.18 μm  
  Evidence: p. 2, III. TEMPERATURE DEPENDENCE OF BETA [d_texts_106]

## Test conditions

- Measured output and TC results over -260~125°C **[ambiguous]**  
  Evidence: p. 1, II. LIMITATION OF FIRST ORDER COMPENSATION, Fig. 2 [d_pictures_1]
- Simulated mobility vs. temperature for different doping levels **[ambiguous]**  
  Evidence: p. 2, II. LIMITATION OF FIRST ORDER COMPENSATION, Fig. 3 [d_pictures_2]
- Si BJT current gain β versus 1/temperature **[ambiguous]**  
  Evidence: p. 3, III. TEMPERATURE DEPENDENCE OF BETA, Fig. 4 [d_pictures_3]
- SiGe HBT current gain β versus 1/temperature **[ambiguous]**  
  Evidence: p. 3, III. TEMPERATURE DEPENDENCE OF BETA, Fig. 5 [d_pictures_4]
- Measured SiGe HBT based BGR output and TC curves **[ambiguous]**  
  Evidence: p. 4, VI. MEASUREMENT RESULTS, Fig. 10 [d_pictures_9]
- Measured SiGe HBT based BGR output PSRR **[ambiguous]**  
  Evidence: p. 4, VI. MEASUREMENT RESULTS, Fig. 11 [d_pictures_10]
- Die photo of three different BGR circuits **[ambiguous]**  
  Evidence: p. 5, VI. MEASUREMENT RESULTS, Fig. 12 [d_pictures_11]

## Design variables

- Transistor sizes (e.g., Q1, Q2, etc.)  
  Evidence: p. 1, II. LIMITATION OF FIRST ORDER COMPENSATION [d_texts_56]
- Scaling factor λ  
  Evidence: p. 1, II. LIMITATION OF FIRST ORDER COMPENSATION [d_texts_11]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **psrr** -50 dB  
  Evidence: p. 1, A High-Order Compensated Op-amp-less Bandgap Refer [d_texts_2]
- **psrr** -38 dB  
  Evidence: p. 1, A High-Order Compensated Op-amp-less Bandgap Refer [d_texts_2]
- **psrr** -64 dB (conditions: 3.0 volt supply voltage at 1 MHz)  
  Evidence: p. 4, VI. MEASUREMENT RESULTS [d_texts_269]
- **phase_noise** -64 dB (conditions: at 1 MHz)  
  Evidence: p. 5, VI. MEASUREMENT RESULTS [d_texts_297]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- **psrr** > 15 dB  
  Evidence: p. 4, VI. MEASUREMENT RESULTS [d_texts_269]

## Missing information

- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- output_voltage: not stated. No supported statement of output_voltage was extracted from the processed pages.
- temperature_coefficient: not stated. No supported statement of temperature_coefficient was extracted from the processed pages.
- power_consumption: not stated. No supported statement of power_consumption was extracted from the processed pages.
- topology_ref: not stated. No topology statement with evidence.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
