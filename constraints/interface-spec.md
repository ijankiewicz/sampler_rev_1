# Sampler rev1 — Interface Specification

Status: **draft v0.1** (2026-12-12). Items marked **[VERIFY]** need checking against datasheets or on hardware before layout.
Scope: the contract between all modules so that every board stays host-agnostic (Pi 5 now; CM5, i.MX 8M, STM32MP1, RK3328, STM32H7 later).

---

## 1. Design principles

1. **Single audio clock domain, mastered by A1.** Every converter and the host are clock **slaves**.
2. **Host-agnostic boards.** Only the host adapter (D1) is host-specific. Audio, power and panel modules never change when the CPU changes.
3. **Both audio formats supported:** multi-lane I2S (Pi 5, RK3328) and TDM (STM32 SAI, i.MX SAI). Rev1 A1 implements I2S; TDM framing is added in a later A1 revision without touching converter modules.
4. **All converters run in I2C register-control mode** (needed for TDM on the AK4493S, and gives filter/volume control).
5. **Galvanic isolation between host and audio side** (on D1).
6. **Analog between modules is balanced/differential.** Every audio module regulates its own final rails locally.
7. **Every signal wire in a ribbon is next to a ground wire** (odd pins = signals, even pins = GND), unless noted.

---

## 2. Module list (reference)

| ID | Module | Rev1 batch |
|---|---|---|
| D1 | Host adapter (Pi 5): 40-pin header, digital isolators, HAT ID EEPROM | ✔ |
| A1 | Clock & audio hub: oscillators, clock framer, MCLK/BCLK/LRCK fan-out, audio ports, I2C GPIO expander | ✔ |
| A2 | Main stereo DAC (AK4493S) + I/V + reconstruction filter, differential out | ✔ |
| A4 | Headphone amp (TPA6120A2), volume pot, direct-monitor blend, protection relay | ✔ |
| A5 | Stereo ADC (AK5572) + differential driver / anti-alias filter | ✔ |
| A6 | Input preamp (line / instrument / mic), pad, clip LEDs, direct-monitor feed | ✔ |
| P2 | Analog/digital pre-regulation and distribution (fed from bench PSU in rev1) | ✔ |
| A3 | Main balanced line out (THAT1646), mute relays | later |
| A7/A8 | 8-ch DAC (AK4458) + assignable output stages | later |
| P1, P3 | Noisy pre-regulator, digital 5 V for host/panel | later |
| D2–D4 | MIDI, USB isolator, display adapter | later |
| F1–F4, J1–J2 | Front panel, jack tiles | later |

---

## 3. Mechanical rules (all modules)

- Outline **50 × 50 mm** (decided 2026-12-20; the 45 mm option is dropped). D1 is the exception (Pi HAT format). Details: `module-template.md`.
- 4 × M3 mounting holes on a common **44 × 44 mm** grid for all modules.
- **SMT on top side only**; THT connectors inserted from top.
- Audio, clock and power modules: **4 layers** (L2 solid GND). Panel/MIDI/jack tiles: 2 layers allowed.
- Passives 0603 minimum; C0G in signal paths; thin-film resistors in gain/filter positions.
- Exposed-pad packages: windowpane paste 50–70 %, tented/filled thermal vias.
- Connectors: 2.54 mm **shrouded, keyed** box headers + IDC ribbon (unshrouded pin headers allowed only where space forces it).

---

## 4. Host link (D1 ⇄ A1) — 2×13 IDC, 26 pins

Isolated (audio) side of D1's isolators. All signals 3.3 V LVCMOS.

| Pin | Signal | Direction (A1 view) | Notes |
|---|---|---|---|
| 1 | BCLK | out → host | bit clock |
| 3 | LRCK / FSYNC | out → host | frame clock (I2S) or frame sync (TDM) |
| 5 | MCLK_HOST | out → host | optional; only for hosts that want MCLK in slave mode |
| 7 | OUT0 | in ← host | host playback lane 0 (main DAC; in TDM: all playback slots) |
| 9 | OUT1 | in ← host | playback lane 1 |
| 11 | OUT2 | in ← host | playback lane 2 |
| 13 | OUT3 | in ← host | playback lane 3 |
| 15 | IN0 | out → host | capture lane 0 (main ADC; in TDM: all capture slots) |
| 17 | IN1 | out → host | capture lane 1 |
| 19 | IN2 | out → host | capture lane 2 |
| 21 | IN3 | out → host | capture lane 3 |
| 23 | SDA | bidir | isolated I2C (needs a **bidirectional** I2C isolator, e.g. ISO1541 / ADuM1250 class) |
| 25 | SCL | in ← host | |
| 2–24 even | GND | | audio-side ground |
| 26 | +3V3_ISO | out → D1 | powers the audio side of D1's isolators (from A1) |

### 4.1 Pi 5 mapping on D1 (I2S1 = clock consumer)

| Host link | Pi GPIO | Header pin | Status |
|---|---|---|---|
| BCLK | 18 | 12 | confirmed |
| LRCK | 19 | 35 | confirmed |
| IN0 (Pi DIN0) | 20 | 38 | confirmed |
| OUT0 (Pi DOUT0) | 21 | 40 | confirmed |
| IN1 | 22 | 15 | **[VERIFY RP1 datasheet]** |
| OUT1 | 23 | 16 | **[VERIFY]** |
| IN2 | 24 | 18 | **[VERIFY]** |
| OUT2 | 25 | 22 | **[VERIFY]** |
| IN3 | 26 | 37 | **[VERIFY]** |
| OUT3 | 27 | 13 | **[VERIFY]** |
| SDA / SCL (I2C1) | 2 / 3 | 3 / 5 | standard |
| HAT EEPROM ID_SD / ID_SC | 0 / 1 | 27 / 28 | for automatic overlay loading |

Source: raspberrypi/linux `rpi-6.18.y` — `rp1.dtsi`, `bcm2712-rpi.dtsi`, overlays `ezsound-6x8iso` and `hifiberry-studio-dac8x-pro` (I2S1 on GPIO18–27, 4 lanes each way, 2/4/6/8 channels per direction in `dwc-i2s.c`). Pi 5 has **no TDM**. Lanes 1–3 directions inferred from overlay pin grouping.

### 4.2 Isolator timing budget **[VERIFY at design time]**

The host is a clock slave behind the isolator, so host playback data makes a round trip: BCLK → isolator → host → OUTn → isolator → converter.
Budget ≈ 2 × t_pd(isolator) + host clock-to-out, which must fit in half a BCLK period:

| Mode | fs | BCLK | half period | OK with ~10–15 ns isolators? |
|---|---|---|---|---|
| I2S 64fs | 48 kHz | 3.072 MHz | 163 ns | yes, large margin |
| I2S 64fs | 96 kHz | 6.144 MHz | 81 ns | yes |
| TDM256 | 48 kHz | 12.288 MHz | 41 ns | **marginal** |
| TDM256 | 96 kHz | 24.576 MHz | 20 ns | **no** |

Rule: rev1 (I2S) is fine. For TDM hosts, the D1-equivalent adapter must use low-delay isolators and/or A1 must retime host OUT data. Decide when the first TDM host is chosen.

---

## 5. Audio port (A1 → converter module) — 2×10 IDC, 20 pins

Point-to-point, one per converter module. A1 drives **dedicated buffered, series-terminated (22–33 Ω at source)** clocks per port — no multi-drop clock ribbons.

| Pin | Signal | Notes |
|---|---|---|
| 1 | MCLK | buffered per port |
| 3 | BCLK | buffered per port |
| 5 | LRCK / FSYNC | buffered per port |
| 7 | DATA0 | direction fixed by port (see 5.1) |
| 9 | DATA1 | |
| 11 | DATA2 | |
| 13 | DATA3 | |
| 15 | SDA | converter I2C (audio side) |
| 17 | SCL | |
| 19 | nRESET | from A1 GPIO expander, active low, drives converter PDN |
| 2–20 even | GND | |

Module digital power (+5V_D) comes from the power bus, not this connector.

### 5.1 A1 port assignment

| Port | Module | I2S mode (rev1, Pi 5) | TDM mode (later) |
|---|---|---|---|
| A | A2 main DAC | DATA0 = OUT0 | DATA0 = OUT0 (slots 1–2) |
| B | A5 main ADC | DATA0 = IN0 | DATA0 = IN0 (slots 1–2) |
| C | A7 8-ch DAC | DATA0–2 = OUT1–3 (6 ch) | DATA0 = OUT0 (slots 3–8) |
| D | expansion inputs | DATA0–2 = IN1–3 | DATA0 = IN0 (cascade) |

TDM lane routing (OUT0 shared by ports A and C) means **A1 rev2 needs routing logic** — likely a small FPGA/CPLD (e.g. iCE40) doing both TDM framing and lane routing. Rev1 A1 uses fixed buffer routing for I2S. Rev1 populates ports **A and B**; C/D footprints optional.

---

## 6. Audio formats and clocks

### 6.1 Clock sources (on A1)

- 24.576 MHz low-jitter XO (48 kHz family) and 22.5792 MHz XO (44.1 kHz family); one enabled at a time, selected via the A1 GPIO expander.
- MCLK = **512 fs** at 44.1/48 kHz, **256 fs** at 88.2/96 kHz.
- A1 framer derives BCLK and LRCK/FSYNC from MCLK.

| fs | MCLK | BCLK, I2S 64fs | BCLK, TDM256 |
|---|---|---|---|
| 44.1 kHz | 22.5792 MHz | 2.8224 MHz | 11.2896 MHz |
| 48 kHz | 24.576 MHz | 3.072 MHz | 12.288 MHz |
| 88.2 kHz | 22.5792 MHz | 5.6448 MHz | 22.5792 MHz |
| 96 kHz | 24.576 MHz | 6.144 MHz | 24.576 MHz |

Rev1 target rates: 44.1 / 48 kHz (88.2 / 96 kHz optional).

### 6.2 I2S mode (rev1)

- 2 channels per lane, 32-bit slots, BCLK = 64 fs, LRCK 50 % duty, standard I2S (1-bit delay).
- Converter setting: 32-bit I2S compatible (AK4493S DIF2-0 = 111).

### 6.3 TDM mode (later)

- TDM256: 8 × 32-bit slots, BCLK = 256 fs; supported up to 96 kHz by AK5572 (cascade TDM256 at 48/96 kHz). TDM512 (16 slots) only at 48 kHz.
- Frame-sync shape (50 % LRCK vs. 1-BCLK pulse) and data alignment must match all converters — **[VERIFY against AK4493S figs. 35–39, AK4458 and AK5572 TDM timing]**. A1 framer must support both shapes.
- Slot plan (proposed): playback slots 1–2 main DAC (AK4493S SDS = L1/R1), slots 3–8 AK4458; capture slots 1–2 main ADC.

---

## 7. Converter configuration

All parts are slaves (MCLK, BCLK, LRCK inputs) and in I2C register-control mode.

| Module | Part | Control-mode pins | I2C address (7-bit) | Notes |
|---|---|---|---|---|
| A2 | AK4493S | PSN = L (register), I2C = H (I2C), CAD1/CAD0 = 0/0 | **0x10** | TDM128/256/512 in register mode only; slave only; 6 digital filters selectable |
| A5 | AK5572 | PSN/CAD0_SPI = L, I2C = H, CAD1/CAD0_I2C = 0/1, slave | **0x11** | TDM + cascade TDM; master or slave capable (keep slave) |
| A7 | AK4458 | PS/CAD0_SPI = L (I2C), CAD1/CAD0 = 1/0 | **0x12** | TDM128/256/512; daisy-chain mode available |
| (exp.) | 2nd AK5572 / AK5552 | | **0x13** | spare |

- All three AKM parts share the base address `00100xx` (0x10–0x13). **Fit CAD solder jumpers on every converter module**, defaulted per this table.
- Exact pin names/polarities per datasheet **[VERIFY at schematic time]**.

### 7.1 Other I2C devices on the audio-side bus

| Device | Location | Address | Use |
|---|---|---|---|
| TCA9534-class GPIO expander | A1 | 0x20 | oscillator select, converter nRESETs, global nMUTE, framer mode, LEDs |
| Module ID EEPROM (24C02-class, optional) | any module | 0x50–0x57 (A2-A0 straps) | module identification |

Pi HAT EEPROM sits on D1 on the separate ID bus (GPIO0/1), not on this bus.

### 7.2 Linux driver status (rpi-6.18.y)

- In-tree: AK4458 / AK4497 (`ak4458.c`), AK5558 / AK5552 (`ak5558.c`), PCM179x, CS42448 (`cs42xx8`), PCM3168A.
- **No driver for AK4493S or AK5572.** Rev1 plan: dummy codec + `simple-audio-card` in a custom overlay (modelled on `ezsound-6x8iso`), converters configured from userspace over I2C. Proper ASoC drivers later, derived from `ak4458.c` / `ak5558.c`.

---

## 8. Power bus — 2×8 IDC, 16 pins, keyed (NOT Eurorack-compatible)

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | −16V_A | 2 | −16V_A |
| 3 | GND | 4 | GND |
| 5 | GND | 6 | GND |
| 7 | +16V_A | 8 | +16V_A |
| 9 | +7V_A | 10 | +7V_A |
| 11 | +5V_D | 12 | +5V_D |
| 13 | GND | 14 | GND |
| 15 | nMUTE (open-drain, active low) | 16 | PGOOD |

- Rails are **pre-regulated** by P2. Each module makes its own final rails with local low-noise LDOs: ±15 V (LT3045/LT3094 class) from ±16 V, +5 V analog from +7 V, +3.3 V digital from +5V_D.
- **nMUTE**: wired-OR; asserted by P2 during power-up/down and by A1 (GPIO expander). Output modules (A3, A4, A8) hold their mute/protection relays open while low.
- Single ground on the audio side; star point at P2. Converter modules join AGND/DGND under the converter.
- Rev1: P2 fed from a bench supply (±18 V, +9 V, +7 V or similar); P1 (switching pre-regulator) comes later.
- Shrouded keyed headers are **mandatory** (reverse insertion destroys op-amps).

---

## 9. Analog signal link — 2×5 IDC, 10 pins

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | CH1+ | 2 | CH1− |
| 3 | GND | 4 | GND |
| 5 | CH2+ | 6 | CH2− |
| 7 | GND | 8 | GND |
| 9 | AUX (e.g. direct-monitor sum) | 10 | GND |

- Balanced/differential between modules.
- **Proposed reference level: 0 dBFS = +18 dBu** at balanced line I/O (EBU R68); internal links at the same level. Final gain staging computed per converter at schematic time **[TODO: AK4493S output and AK5572 input full-scale]**.

Rev1 links: A6 → A5 (input to ADC), A2 → A4 (main mix to headphones), A6 → A4 AUX (direct monitor).

---

## 10. Other host interfaces (later batches, reserved)

| Function | Interface | Pi 5 (proposed, **[VERIFY pin conflicts]**) |
|---|---|---|
| Front panel (F1, RP2350) | USB full-speed: USB-MIDI + vendor interface (timestamped events) | any USB-A port |
| MIDI 1 / 2 | UART 31250 baud, opto-isolated in, buffered out | UART0 GPIO14/15; second UART per Pi overlay docs |
| Display OLED (SSD1322 256×64) | SPI | SPI0, CE0 (GPIO8), DC/RST on free GPIOs |
| Display TFT / EVE (BT817) | SPI (QSPI optional) | SPI0, CE1 (GPIO7), backlight PWM, touch IRQ |
| USB device to computer | via D3 isolator | Pi 5 USB-C gadget mode **[VERIFY]**; proper on CM5 |

GPIO18–27 are reserved for audio. Produce a full Pi pin budget before designing D1.

---

## 11. Open items

1. RP1 datasheet: confirm GPIO22–27 lane directions.
2. TDM frame-sync shape and alignment common to AK4493S / AK4458 / AK5572.
3. A1 rev1 framer implementation (logic dividers vs. small programmable logic); A1 rev2 TDM framer and lane router.
4. Isolator part selection and timing budget (section 4.2).
5. Gain staging and reference levels per converter (section 9).
6. ~~Mounting grid and outline~~ - decided: 50 × 50 mm, 44 × 44 mm grid. Module template constraints (JLCPCB) in `module-template.md`, awaiting verification.
7. Pi 5 GPIO budget (MIDI UARTs, SPI display, control GPIOs).

## 12. Sources

- AKM AK4493S datasheet (211100143-E-02, 2022/03): TDM modes (Table 22/23), I2C address `00100 CAD1 CAD0`, register vs. pin control.
- AKM AK5572 datasheet (015016766-E-04, 2022/02): TDM / cascade TDM, master & slave, I2C address `00100 CAD1 CAD0`.
- AKM AK4458 datasheet: TDM128/256/512, daisy chain, I2C address `00100 CAD1 CAD0`.
- raspberrypi/linux `rpi-6.18.y`: `arch/arm64/boot/dts/broadcom/rp1.dtsi`, `bcm2712-rpi.dtsi`, `arch/arm/boot/dts/overlays/ezsound-6x8iso-overlay.dts`, `hifiberry-studio-dac8x-pro-overlay.dts`, `sound/soc/dwc/dwc-i2s.c`.
