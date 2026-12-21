# Hardware

**Stage 1: one board.** All rev1 modules are pages of a single project, `sampler_rev1.kicad_pro`
(4 layers; the 160 x 100 mm outline is a placeholder until placement is known).

| Page | File | Shares with other pages |
|---|---|---|
| P2 Power | `p2_power.kicad_sch` | drives +16V_A, -16V_A, +7V_A, +5V_D, GND; nMUTE, PGOOD |
| D1 Host adapter | `d1_host.kicad_sch` | BCLK, LRCK, MCLK_HOST, OUT0-3, IN0-3, SDA, SCL; +3V3_ISO (from A1) |
| A1 Clock and audio hub | `a1_clock.kicad_sch` | host nets above; PA_* to A2, PB_* to A5; nMUTE |
| A2 Main DAC | `a2_dac.kicad_sch` | PA_MCLK/BCLK/LRCK/DATA0/nRESET, SDA, SCL -> DAC_CH1+/-, DAC_CH2+/- |
| A4 Headphone amp | `a4_headphone.kicad_sch` | DAC_CH1+/-, DAC_CH2+/-, PRE_AUX, nMUTE |
| A6 Input preamp | `a6_preamp.kicad_sch` | PRE_CH1+/-, PRE_CH2+/-, PRE_AUX |
| A5 ADC | `a5_adc.kicad_sch` | PRE_CH1+/-, PRE_CH2+/-, PB_MCLK/BCLK/LRCK/DATA0/nRESET, SDA, SCL |

- Pages connect by net name: global labels for signals, power symbols for rails, names from
  `constraints/interface-spec.md`. Keep each page self-contained (its own local regulators and
  decoupling), so it can later become a 50 x 50 module behind the connectors in `constraints/interfaces.toml`.
- `hwkit check` = ERC + DRC; the pre-commit hook runs the same.
