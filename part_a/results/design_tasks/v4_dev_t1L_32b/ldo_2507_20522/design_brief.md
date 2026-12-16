# Design brief: ldo_2507_20522

Extracted from the source paper. Every item cites its page, section and figure/table where available. Items not stated in the paper are listed under "Missing information" and must not be assumed.

- Circuit type: wide-input linear regulator (ldo)
- Function: low-dropout regulator (LDO) with high PSRR and fast transient response
- Topology: dual-stage error amplifier with active ripple cancellation and adaptive fast feedback branch

## Design objectives (stated requirements)

- **supply_voltage** 5 to 48 V **[ambiguous: reported_capability_labeled_requirement_review]**  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]
- high PSRR across frequency  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- fast transient response without compromising stability  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- low quiescent current  
  Evidence: p. 2, I. INTRODUCTION [d_texts_24]

## Fixed constraints / implementation

- **process_node** 0.25 μm  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]; p. 2, I. INTRODUCTION [d_texts_23]; p. 7, IV. CIRCUIT AND SIMULATION RESULTS [d_texts_94]
- **output_voltage** 14 V  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]; p. 2, I. INTRODUCTION [d_texts_23]
- **supply_voltage** 48 V  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- **supply_voltage** 4.5 to 60 V  
  Evidence: p. 7, IV. CIRCUIT AND SIMULATION RESULTS [d_texts_94]

## Test conditions

- **load_step_min** 50 μA (conditions: load step)  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- AC open-loop response with 10 pF load  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]
- process corners (TT, SS, FF)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]
- temperature sweep at 25°C  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]

## Design variables

- dual-stage error amplifier architecture  
  Evidence: p. 2, I. INTRODUCTION [d_texts_20]
- active ripple cancellation  
  Evidence: p. 2, I. INTRODUCTION [d_texts_21]
- adaptive fast feedback branch  
  Evidence: p. 2, I. INTRODUCTION [d_texts_22]

## Design assets

- Cadence Spectre simulator  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]

## Ports

- VDD **[ambiguous]**  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]
- VOUT **[ambiguous]**  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]

## Reported results: measured

- none stated

## Reported results: simulated

- **psrr** -75 dB (conditions: low frequency)  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- **undershoot** < 0.65 V (conditions: 50 μA--4 mA load step)  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- **settling_time** 16 μs (conditions: 50 μA--4 mA load step)  
  Evidence: p. 1, A Wide-Input 0.25-μm BCD LDO with Dual-Stage Ampli [d_texts_4]
- **psrr** -75 dB (conditions: DC (low frequency))  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]
- **psrr** >= -30 dB (conditions: hundreds of kHz frequencies)  
  Evidence: p. 2, I. INTRODUCTION [d_texts_23]
- **output_voltagedeviation** 0.65 V (conditions: load current step of 50 μA to 4 mA)  
  Evidence: p. 2, I. INTRODUCTION [d_texts_24]
- **psrr** -75 dB (conditions: TT process corner, T = 25°C, VCC = 48 V)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]
- **psrr** -73 dB (conditions: TT process corner, T = 25°C, VCC = 48 V, frequency = 75 Hz)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]
- **psrr** -10 dB (conditions: TT process corner, T = 25°C, VCC = 48 V, frequency = 150 kHz)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]
- **psrr** -20 dB (conditions: TT process corner, T = 25°C, VCC = 48 V, frequency = 250 kHz)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]
- **psrr** -30 dB (conditions: TT process corner, T = 25°C, VCC = 48 V, frequency = 400 kHz)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_111]
- **overshoot_voltage_input_jump** 4 V (conditions: TT process corner, T = 25°C, VCC = 48 V, input voltage jump from 16 V to 26 V)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_114]
- **overshoot_voltage_load_change_heavy_to_light** 4 V (conditions: TT process corner, T = 25°C, VCC = 48 V, load current change from 4 mA to 50 μA)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_116]
- **dropout_voltage** 0.65 V (conditions: TT process corner, T = 25°C, VCC = 48 V, load current change from 50 μA to 4 mA)  
  Evidence: p. 8, b. LDO Circuit PSRR Simulation [d_texts_116]

## Reported results: role unspecified

- none stated

## Missing information

- load_current: not stated. No supported statement of load_current was extracted from the processed pages.
- quiescent_current: not stated. No supported statement of quiescent_current was extracted from the processed pages.
- load_capacitance: not stated. No supported statement of load_capacitance was extracted from the processed pages.

## Provenance

Pipeline parta-v4.1, model Qwen/Qwen2.5-VL-32B-Instruct @ 7cfb30d71a1f4f49a57592323337a4a4727301da, evidence: structured. Reported results are outcomes of the published design, not targets, unless listed as objectives.
