# Design brief: ota_1409_0171

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: Operational Transconductance Amplifier (OTA) (ota)
- Function: Low-power four-stage OTA for a wide load-capacitance range
- Topology: Folded-cascode input stage with single Miller capacitor and feed-forward stage (Fig. 1)

## Design objectives (stated requirements)

- **bias_current** 10 µA  
  Evidence: p. 2, 2. Circuit [d_texts_31]
- High PSRR at high frequency  
  Evidence: p. 4, 4. Results [d_texts_64]

## Fixed constraints / implementation

- **transconductance** 5 pS **[ambiguous: ]**  
  Evidence: p. 1, Abstract [d_texts_4]
- **circuit_area** 700 µm^2 **[ambiguous: ]**  
  Evidence: p. 1, Abstract [d_texts_4]
- **transconductance_range** 5 to 50 pS **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 2, 2. Circuit [d_texts_31]
- **area** 700 µm^2  
  Evidence: p. 2, 2. Circuit [d_texts_34]
- **gm_total** 5 pS  
  Evidence: p. 4, 4. Results [d_texts_64]
- **load_capacitance** 250 fF  
  Evidence: p. 4, 4. Results [d_texts_116]
- **area_additional** 130 µm^2  
  Evidence: p. 5, 4. Results [d_texts_154]
- **process_node** 0.18 µm  
  Evidence: p. 7, References [d_texts_171]

## Test conditions

- Load transient from 50 uA to 4 mA  
  Evidence: p. 5, 4. Results [d_texts_120]

## Design variables

- bias current  
  Evidence: p. 2, 2. Circuit [d_texts_31]

## Design assets

- none stated

## Ports

- none stated

## Reported results: measured

- **flicker_noise_rms** 950 µV  
  Evidence: p. 3, 3. Noise [d_texts_43]
- **output_noise_rms** 950 µV (conditions: frequency band of 1 Hz to 1 kHz)  
  Evidence: p. 5, 4. Results [d_texts_120]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- **transconductance** 5 pS  
  Evidence: p. 6, 5. Conclusion [d_texts_162]

## Missing information

- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- dc_gain: not stated. No supported statement of dc_gain was extracted from the processed pages.
- unity_gain_bandwidth: not stated. No supported statement of unity_gain_bandwidth was extracted from the processed pages.
- phase_margin: not stated. No supported statement of phase_margin was extracted from the processed pages.
- slew_rate: not stated. No supported statement of slew_rate was extracted from the processed pages.
- power_consumption: not stated. No supported statement of power_consumption was extracted from the processed pages.
- design_assets: not stated. No PDK, device models or netlist stated in the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-7B-Instruct @ cc594898137f460bfe9f0759e9844b3ce807cfb5, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
