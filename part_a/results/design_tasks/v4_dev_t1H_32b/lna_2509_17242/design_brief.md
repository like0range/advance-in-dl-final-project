# Design brief: lna_2509_17242

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: low-noise amplifier (LNA) (lna)
- Function: wideband noise and power matching LNA for radio astronomy
- Topology: two-stage LNA with series feedback, Miller effect manipulation, and input matching network

## Design objectives (stated requirements)

- wideband noise and power matching  
  Evidence: p. 1, 0.3-to-1.5-GHz LNA with Wideband Noise and Power M [d_texts_3]
- sub-20K noise temperatures between 0.5 to 1.4 GHz  
  Evidence: p. 3, IV. CONCLUSION [d_texts_198]
- 8-dB return loss between 0.32 and 1.5 GHz  
  Evidence: p. 3, IV. CONCLUSION [d_texts_198]

## Fixed constraints / implementation

- **transistor_finger_count** 6 fingers  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]
- **transistor_width** 0.4 mm  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]
- **minimum_noise_temperature** 2.3 to 4 K **[ambiguous: ]**  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]

## Test conditions

- S-parameters measurement  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- linearity metrics (IP1dB, IIP3) measurement  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- noise parameters (T_LNA_min, R_n, Z_LNA_opt) measurement  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_190]
- system noise temperature (T_sys) measurement  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_196]

## Design variables

- series feedback elements (L3, L4, C3)  
  Evidence: p. 1, I. INTRODUCTION [d_texts_59]
- input matching network components (C1, C2, L1, L2)  
  Evidence: p. 1, I. INTRODUCTION [d_texts_59]
- transistor load (L5, R1)  
  Evidence: p. 1, I. INTRODUCTION [d_texts_59]

## Design assets

- Rogers 4003C PCB  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]
- Diramic's low-noise 6-finger 0.4-mm wide pHEMT InP transistor for M1  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]
- MiniCircuits SAV-541+ pHEMT transistor for M2  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]

## Ports

- v_in **[ambiguous]**  
  Evidence: p. 1, I. INTRODUCTION, Fig. 1 [d_pictures_0]
- v_out **[ambiguous]**  
  Evidence: p. 1, I. INTRODUCTION, Fig. 1 [d_pictures_0]

## Reported results: measured

- **s11** < -8 dB (conditions: 50Ω system, 0.32 to 1.5 GHz) **[ambiguous: ]**  
  Evidence: p. 1, 0.3-to-1.5-GHz LNA with Wideband Noise and Power M [d_texts_3]
- **gain** 32 dB (conditions: 50Ω system, ±1.2 dB tolerance)  
  Evidence: p. 1, 0.3-to-1.5-GHz LNA with Wideband Noise and Power M [d_texts_3]
- **input_p1db** > -37 dBm (conditions: 50Ω system)  
  Evidence: p. 1, 0.3-to-1.5-GHz LNA with Wideband Noise and Power M [d_texts_3]
- **iip3** > -20 dBm (conditions: 50Ω system)  
  Evidence: p. 1, 0.3-to-1.5-GHz LNA with Wideband Noise and Power M [d_texts_3]; p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- **power_consumption** 90 mA (conditions: from a 5-V supply)  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]
- **power_consumption** 255 mW (conditions: from a 4-V supply)  
  Evidence: p. 2, III. MEASUREMENT RESULTS [d_texts_112]
- **s11** < -8 dB (conditions: from 0.32 to 1.5 GHz) **[ambiguous: ]**  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- **s22** < -12 dB (conditions: across the whole band) **[ambiguous: ]**  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- **group_delay** < 2 ns (conditions: from 0.4 to 1.5 GHz)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- **group_delay_peak** 6.5 ns (conditions: below 0.4 GHz)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- **input_p1db** >= -37 dBm  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_189]
- **system_noise_temperature** <= 30 K (conditions: preliminary results)  
  Evidence: p. 3, III. MEASUREMENT RESULTS [d_texts_196]

## Reported results: simulated

- none stated

## Reported results: role unspecified

- none stated

## Missing information

- process_node: not stated. No supported statement of process_node was extracted from the processed pages.
- supply_voltage: not stated. No supported statement of supply_voltage was extracted from the processed pages.
- operating_frequency: not stated. No supported statement of operating_frequency was extracted from the processed pages.
- noise_figure: not stated. No supported statement of noise_figure was extracted from the processed pages.
- design_objectives: reported only no target. No numeric design target is stated as a requirement; values in reported_results are outcomes, not targets.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
