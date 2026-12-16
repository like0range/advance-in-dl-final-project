# Design brief: amp_2406_17779

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: biopotential amplifier (amplifier)
- Function: low-power, low-noise biopotential amplifier for multi-channel electrode arrays
- Topology: two single-ended operational transconductance amplifiers (OTA) with active Miller integrator in feedback network (Fig. 3)

## Design objectives (stated requirements)

- **dc_offset_elimination** 2 V  
  Evidence: p. 2, A. System requirements [d_texts_24]
- **attenuation_factor** 100 (conditions: source voltage of 100 mV)  
  Evidence: p. 4, A. Frequency Bandwidth and Mid-Band Gain [d_texts_74]
- substantial input impedance  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- minimal power usage  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- compact area  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- low-level of input-referred noise  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- substantial common-mode rejection ratio  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]
- elimination of DC voltage  
  Evidence: p. 1, I. INTRODUCTION [d_texts_9]

## Fixed constraints / implementation

- **process_node** 28 nm  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]; p. 3, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_44]; p. 7, VI. RESULTS [d_texts_123]; p. 9, A. Neural Signal Recording Using 28 nm CMOS Techno [d_texts_162]; p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **supply_voltage** 1.2 V  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]; p. 7, VI. RESULTS [d_texts_123]; p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_158]; p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **load_capacitance** 150 fF **[ambiguous: ]**  
  Evidence: p. 2, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_38]
- **resistor_value_r1** < 100 Ω (conditions: thermal noise reduction) **[ambiguous: ]**  
  Evidence: p. 4, A. Frequency Bandwidth and Mid-Band Gain [d_texts_74]
- **signal_generator_min_signal** ~ 100 mV (conditions: most signal generators) **[ambiguous: ]**  
  Evidence: p. 4, A. Frequency Bandwidth and Mid-Band Gain [d_texts_71]
- **channel_pitch** 100 µm  
  Evidence: p. 9, VIII. CONCLUSION [d_texts_169]

## Test conditions

- **sampling_points_per_frequency_decade** >= 10 (conditions: AC analysis)  
  Evidence: p. 4, A. Frequency Bandwidth and Mid-Band Gain [d_texts_74]
- AC open-loop response with 150 fF load **[ambiguous]**  
  Evidence: p. 7, A. Frequency Bandwidth and Mid-Band Gain, Fig. 11 [d_pictures_10]
- temperature sweep **[ambiguous]**  
  Evidence: p. 8, A. Frequency Bandwidth and Mid-Band Gain, Fig. 13 [d_pictures_12]
- process corner simulations  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_158]
- DC offset cancellation performance **[ambiguous]**  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU, Fig. 16 [d_tables_0]

## Design variables

- transistor W/L ratios  
  Evidence: p. 3, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_44]
- bias current  
  Evidence: p. 3, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_44]
- resistance Req  
  Evidence: p. 3, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_44]
- capacitor CI  
  Evidence: p. 3, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_43]

## Design assets

- TSMC 28 nm CMOS technology  
  Evidence: p. 1, I. INTRODUCTION [d_texts_12]

## Ports

- VIN  
  Evidence: p. 2, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_38]
- VOUT  
  Evidence: p. 2, III. BIOAMPLIFIER CIRCUIT DESIGN [d_texts_38]

## Reported results: measured

- **voltage_noise_rms** < 10 µV (conditions: analog measurement instrument)  
  Evidence: p. 6, D. Input-Referred Noise [d_texts_102]
- **mid_band_gain** 58 dB  
  Evidence: p. 7, A. Frequency Bandwidth and Mid-Band Gain [d_texts_130]
- **high_pass_3db_frequency** 150 Hz  
  Evidence: p. 7, A. Frequency Bandwidth and Mid-Band Gain [d_texts_130]
- **low_pass_3db_frequency** 7.1 kHz  
  Evidence: p. 7, A. Frequency Bandwidth and Mid-Band Gain [d_texts_130]
- **mid_band_gain_variation** < 1 dB (conditions: across 5 LNAs on different chips)  
  Evidence: p. 7, A. Frequency Bandwidth and Mid-Band Gain [d_texts_130]
- **cmrr** 22 dB  
  Evidence: p. 8, B. CMRR [d_texts_136]
- **psrr** 50 dB (conditions: 150 Hz to 7.1 kHz bandwidth)  
  Evidence: p. 8, C. PSRR [d_texts_139]
- **output_noise_measured** 13.4 mVrms (conditions: measured noise, 600 Hz to 7 kHz bandwidth)  
  Evidence: p. 8, D. Noise Analysis [d_texts_143]
- **input_noise** 15.8 µVrms (conditions: measured noise, 600 Hz to 7 kHz bandwidth)  
  Evidence: p. 8, D. Noise Analysis [d_texts_143]
- **dc_offset_variation** 0 to 910 mV (conditions: DC input voltage bias ranging from 0 to 1.2 volts)  
  Evidence: p. 8, E. DC Offset Cancellation [d_texts_147]
- **dc_cancellation_gain** -22 dB  
  Evidence: p. 8, E. DC Offset Cancellation [d_texts_147]
- **gain_compression_point** 1.4 mV (conditions: -1 dB gain compression point)  
  Evidence: p. 8, F. Linearity [d_texts_149]
- **lna_current_average** 4.9 µA (conditions: LNA-comparator combination, 5 ASICs)  
  Evidence: p. 8, G. Efficiency [d_texts_151]
- **quiescent_current** 2.8 µA (conditions: after deducting comparator current)  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_157]
- **input_noise** 15.8 µVrms  
  Evidence: p. 9, COMPARISON TABLE FOR DIFFERENT PROCESS CORNER SIMU [d_texts_158]
- **power_consumption** 3.4 µW  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **input_impedance** 280 MΩ (conditions: @1 kHz)  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **electrode_offset_tolerance** 910 mV  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **gain** 58 dB  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]
- **psrr** 48 dB  
  Evidence: p. 10, COMPARISON TABLE WITH PRIOR ARTS. [d_tables_1]

## Reported results: simulated

- **mid_band_gain_range** 55.8 to 58.2 dB (conditions: VDD changes by 10%)  
  Evidence: p. 7, A. Frequency Bandwidth and Mid-Band Gain [d_texts_127]
- **psrr** 39 dB  
  Evidence: p. 8, C. PSRR [d_texts_138]
- **input_noise** 8.4 µVrms (conditions: TT process corner, midband gain 57 dB, 600 Hz to 7 kHz bandwidth)  
  Evidence: p. 8, D. Noise Analysis [d_texts_142]

## Reported results: role unspecified

- **mid_band_gain** 58 dB  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **bandwidth** 7 kHz  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **input_noise** 15.8 µV_rms  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **nef** 12 unknown  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **power_efficiency_factor** 175 unknown  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]
- **area_efficiency_factor** 0.43 unknown  
  Evidence: p. 1, Design and Implementation of a Low-Power Low-Noise [d_texts_5]

## Missing information

- none recorded

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
