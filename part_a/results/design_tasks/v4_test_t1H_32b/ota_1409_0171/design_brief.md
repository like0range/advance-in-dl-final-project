# Design brief: ota_1409_0171

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: low-transconductance operational transconductance amplifier (OTA) (ota)
- Function: low-transconductance OTA for generating exponentially decaying voltage traces in neuromorphic applications
- Topology: series-parallel current mirrors, current splitting, and source degeneration (Fig. 1)

## Design objectives (stated requirements)

- **transconductance** ~ 10 pS  
  Evidence: p. 1, 1. Introduction [d_texts_8]
- **transconductance_max** 10 pS  
  Evidence: p. 5, 4. Results [d_texts_121]
- very low transconductance (5 pS) in a small area (700 µm²)  
  Evidence: p. 1, Abstract [d_texts_4]
- wide voltage swing at input and output  
  Evidence: p. 2, 2. Circuit [d_texts_26]

## Fixed constraints / implementation

- **process_node** 180 nm  
  Evidence: p. 1, 1. Introduction [d_texts_20]; p. 4, 4. Results [d_texts_64]
- **transconductance** 5 pS **[ambiguous: ]**  
  Evidence: p. 1, Abstract [d_texts_4]
- **area_reduction_factor** 10 to 100 **[ambiguous: ]**  
  Evidence: p. 1, 1. Introduction [d_texts_21]
- **supply_voltage** 1.8 V  
  Evidence: p. 4, 4. Results [d_texts_64]
- **core_transistor_supply_voltage** 1.8 V  
  Evidence: p. 4, 4. Results [d_texts_64]
- **gm_total** 5 pS (conditions: N_CScale = 1900) **[ambiguous: ]**  
  Evidence: p. 4, 4. Results [d_texts_64]

## Test conditions

- Monte Carlo analysis of transconductance and offset variations  
  Evidence: p. 5, 4. Results [d_texts_121]
- Exponential decay waveform generation with square wave input  
  Evidence: p. 4, 4. Results [d_texts_116]

## Design variables

- bias current (Ibias)  
  Evidence: p. 2, 2. Circuit [d_texts_31]
- current scaling factor (NCScale)  
  Evidence: p. 2, 2. Circuit [d_texts_29]

## Design assets

- 180 nm CMOS process  
  Evidence: p. 4, 4. Results [d_texts_64]

## Ports

- VIN  
  Evidence: p. 2, 2. Circuit [d_texts_29]
- VOUT  
  Evidence: p. 2, 2. Circuit [d_texts_33]

## Reported results: measured

- **rms_noise_measured** 950 µV  
  Evidence: p. 3, 3. Noise [d_texts_43]
- **load_capacitance** 250 fF (conditions: exponential decay waveform generation)  
  Evidence: p. 4, 4. Results [d_texts_116]
- **time_constant** 50 ms (conditions: gm = 5 pS)  
  Evidence: p. 4, 4. Results [d_texts_116]
- **output_noise** 950 µV_RMS (conditions: frequency band of 1 Hz to 1 kHz)  
  Evidence: p. 5, 4. Results [d_texts_120]
- **ota_noise_level** 950 µV_RMS  
  Evidence: p. 6, 4. Results [d_texts_159]
- **power_consumption** 2.7 µW  
  Evidence: p. 6, 4. Results [d_texts_159]

## Reported results: simulated

- **rms_noise_simulated_room_temperature** 391 µV (conditions: 300 K)  
  Evidence: p. 3, 3. Noise [d_texts_42]
- **rms_noise_simulated_operating_temperature** 925 µV (conditions: 353 K)  
  Evidence: p. 3, 3. Noise [d_texts_42]

## Reported results: role unspecified

- **transconductance** 5 pS  
  Evidence: p. 6, 5. Conclusion [d_texts_162]

## Missing information

- dc_gain: not stated. No supported statement of dc_gain was extracted from the processed pages.
- unity_gain_bandwidth: not stated. No supported statement of unity_gain_bandwidth was extracted from the processed pages.
- phase_margin: not stated. No supported statement of phase_margin was extracted from the processed pages.
- slew_rate: not stated. No supported statement of slew_rate was extracted from the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
