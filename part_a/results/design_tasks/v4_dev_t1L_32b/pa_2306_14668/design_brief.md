# Design brief: pa_2306_14668

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: dual-band 28/38-GHz power amplifier (PA) (pa)
- Function: dual-band 28/38-GHz power amplifier with inter-band suppression
- Topology: center-tapped transformer network with an extra resonator for dual-band operation and inter-band suppression (Fig. 1(a))

## Design objectives (stated requirements)

- **lower_frequency** 28 GHz  
  Evidence: p. 3, B. Design Approach [d_texts_69]
- **supply_voltage** 1.6 V (conditions: in stacked amplifier)  
  Evidence: p. 5, B. Stacked Power Cell [d_texts_92]
- **inductor_quality_factor** >= 40 (conditions: to achieve 10 dB suppression)  
  Evidence: p. 5, D. Impact of Resonator Loss [d_texts_85]
- high output power at 28/38 GHz  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]
- inter-band suppression at 33 GHz **[ambiguous]**  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]
- unconditionally stable operation  
  Evidence: p. 8, A. Small-Signal Simulations [d_texts_139]

## Fixed constraints / implementation

- **process_node** 22 nm  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]; p. 5, A. FD-SOI CMOS Process [d_texts_89]; p. 9, V. CONCLUSION [d_texts_157]
- **upper_frequency** 38 GHz **[ambiguous: ]**  
  Evidence: p. 3, B. Design Approach [d_texts_69]
- **short_circuit_frequency** 33 GHz **[ambiguous: ]**  
  Evidence: p. 3, B. Design Approach [d_texts_69]
- **transformer_coupling_coefficient** 1 unitless (conditions: ideal lossless elements and perfect transformer coupling) **[ambiguous: ]**  
  Evidence: p. 3, B. Design Approach [d_texts_69]
- **coupling_coefficient** 1 dimensionless (conditions: to focus on the effects of the transformer quality factor) **[ambiguous: ]**  
  Evidence: p. 4, C. Impact of Transformer Loss [d_texts_79]
- **gate_length** 20 nm  
  Evidence: p. 5, C. Size of Transistors [d_texts_95]
- **supply_voltage** 0.8 V (conditions: for SLVT NMOS transistor) **[ambiguous: ]**  
  Evidence: p. 5, A. FD-SOI CMOS Process [d_texts_90]
- **threshold_voltage** 0.25 V (conditions: for SLVT NMOS transistor) **[ambiguous: ]**  
  Evidence: p. 5, A. FD-SOI CMOS Process [d_texts_90]
- **unity_gain_bandwidth** 350 GHz (conditions: for SLVT NMOS transistor) **[ambiguous: ]**  
  Evidence: p. 5, A. FD-SOI CMOS Process [d_texts_90]
- **maximum_frequency** 370 GHz (conditions: for SLVT NMOS transistor) **[ambiguous: ]**  
  Evidence: p. 5, A. FD-SOI CMOS Process [d_texts_90]
- **optimum_load_impedance_real_part** 50 Ω **[ambiguous: ]**  
  Evidence: p. 5, D. Output Power Combiner [d_texts_97]
- **operating_frequency** 28 to 38 GHz **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 9, V. CONCLUSION [d_texts_157]

## Test conditions

- load-pull simulations for power cell output power **[ambiguous]**  
  Evidence: p. 6, D. Output Power Combiner, Fig. 11 [d_pictures_10]

## Design variables

- transformer turn ratio  
  Evidence: p. 2, A. Proposed Network [d_texts_24]

## Design assets

- 22-nm fully-depleted silicon-on-insulator (FD-SOI) CMOS process  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]

## Ports

- input terminals (VIN)  
  Evidence: p. 5, III. POWER AMPLIFIER CIRCUIT DESIGN [d_texts_87]
- output terminals (VOUT)  
  Evidence: p. 5, III. POWER AMPLIFIER CIRCUIT DESIGN [d_texts_87]

## Reported results: measured

- **quiescent_drain_current** 80 mA (conditions: quiescent condition)  
  Evidence: p. 7, IV. POWER AMPLIFIER SIMULATION RESULTS [d_texts_125]

## Reported results: simulated

- **saturated_output_power** 22.6 to 22.0 dBm (conditions: at 28/38 GHz) **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]
- **p1db** 19.8 to 20.0 dBm (conditions: at 28/38 GHz) **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]
- **power_added_efficiency** 33 to 32 % (conditions: at 28/38 GHz) **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]
- **inter_band_suppression** 6 dB (conditions: at 33 GHz)  
  Evidence: p. 1, A Dual-Band 28/38-GHz Power Amplifier With Inter-B [d_texts_4]; p. 7, D. Output Power Combiner [d_texts_117]
- **output_power** 14.8 to 14.4 dBm (conditions: at 28/38 GHz) **[ambiguous: interval_operator_needs_review]**  
  Evidence: p. 5, C. Size of Transistors [d_texts_95]
- **inductance** 200 pH  
  Evidence: p. 7, D. Output Power Combiner [d_texts_117]
- **quality_factor** 22 to 25 unknown  
  Evidence: p. 7, D. Output Power Combiner [d_texts_117]
- **insertion_loss** 1 dB  
  Evidence: p. 7, D. Output Power Combiner [d_texts_117]
- **s11** <= -15 dB **[ambiguous: ]**  
  Evidence: p. 7, D. Output Power Combiner [d_texts_117]
- **s22** <= -15 dB **[ambiguous: ]**  
  Evidence: p. 7, D. Output Power Combiner [d_texts_117]
- **gain** 16.0 dB (conditions: 28 GHz)  
  Evidence: p. 7, A. Small-Signal Simulations [d_texts_127]
- **inter_band_suppression_small_signal** 6 dB  
  Evidence: p. 7, A. Small-Signal Simulations [d_texts_127]
- **saturated_output_power** 22.6 to 22.0 dBm (conditions: at 28 GHz and 38 GHz)  
  Evidence: p. 8, B. Large-Signal Simulations [d_texts_141]
- **p1db** 19.8 to 20.0 dBm (conditions: at 28/38 GHz)  
  Evidence: p. 8, B. Large-Signal Simulations [d_texts_141]
- **s11** <= -10 dB (conditions: in both bands) **[ambiguous: ]**  
  Evidence: p. 8, A. Small-Signal Simulations [d_texts_139]
- **s22** -13 dB (conditions: at the lower band) **[ambiguous: ]**  
  Evidence: p. 8, A. Small-Signal Simulations [d_texts_139]
- **s22** -8 dB (conditions: at the higher band) **[ambiguous: ]**  
  Evidence: p. 8, A. Small-Signal Simulations [d_texts_139]

## Reported results: role unspecified

- **quality_factor_transformer** 20 to 25 dimensionless (conditions: physical structure is an hexagonal spiral)  
  Evidence: p. 4, C. Impact of Transformer Loss [d_texts_79]

## Missing information

- none recorded

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
