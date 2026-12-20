# Module template constraints - PROPOSAL (to verify)

Status: **proposal 2026-12-20.** Fab: **JLCPCB** (bare boards + stencil); assembly by hand + own reflow oven.
JLC figures were read from <https://jlcpcb.com/capabilities/pcb-capabilities> and
<https://jlcpcb.com/impedance> on 2026-12-20 (multilayer FR-4, 1 oz outer / 0.5 oz inner). Items the pages
do not state (mostly prices) are marked **[NOT ON PAGE]**: check them in the JLC order form.
Once verified, these values become the `hwkit kicad --module` defaults (board setup, net classes, outline,
holes), so every module starts identical.

## 1. Mechanical

| Item | Proposal | Why |
|---|---|---|
| Outline | **50 x 50 mm**, corner radius 1 mm | Decided 2026-12-20 (45 mm option dropped). |
| Mounting | **4 x M3, NPTH 3.2 mm** on a **44 x 44 mm** grid (centres 3 mm from each edge) | Common grid (interface spec section 3). JLC NPTH min 0.5 mm. |
| Hole keepout | No copper within **3.5 mm radius** of a hole centre (all layers); no parts within 3.5 mm on top | Isolated holes keep chassis/standoffs out of the audio ground (single ground, star point at P2); room for an M3 head / 5.5 mm standoff. |
| Board thickness | 1.6 mm | JLC standard (0.4-2.0 mm standard range). |
| Parts | **Top side only**, SMT + THT connectors | Single-sided reflow (spec section 3). |
| Min passive size | **0603** preferred, 0402 where space forces it, **no 0201** | Hand placement before reflow (not a fab limit). |
| Fiducials | None | Manual placement. |
| Exception: **D1** | Raspberry Pi HAT footprint (65 x 56.5 mm, holes 58 x 49 mm) instead of 50 x 50 | Mounts on the Pi 40-pin header. **[VERIFY against the Pi HAT mechanical spec]** |

## 2. Stackup - JLCPCB 4 layers, 1.6 mm: **JLC04161H-3313**

From the JLC impedance page (copper 0.035 mm outer, 0.0152 mm inner on all 4-layer stackups):

| Layer | Thickness | Use |
|---|---|---|
| L1 (top) | 0.035 mm Cu | Components, signals, clocks |
| prepreg 3313 | **0.0994 mm, Dk 4.1** | |
| L2 | 0.0152 mm Cu | **Solid GND, no splits, no traces** |
| core | 1.265 mm, Dk 4.6 | |
| L3 | 0.0152 mm Cu | Power pours + low-speed routing |
| prepreg 3313 | 0.0994 mm | |
| L4 (bottom) | 0.035 mm Cu | Routing + GND fill stitched to L2 |

- Versus the default 7628 stackup (0.2104 mm prepreg, Dk 4.4) the L1-L2 gap is **half**: tighter clock return
  paths, less crosstalk and radiation, narrower 50-ohm traces. JLC04161H-1080 is thinner still (0.0764 mm,
  Dk 3.91) - also fine.
- Whether choosing a named stackup costs extra: **[NOT ON PAGE]** - check the order form.
- Ground stitching vias every 5-10 mm along the edges and next to every layer change of a clock.

## 3. Design rules (KiCad board setup) - pushed to JLC standard-price limits

| Rule | KiCad minimum (DRC) | Net class default | JLC (page) |
|---|---|---|---|
| Track width | **0.10 mm** | 0.15 mm | 0.09 mm (1 oz multilayer); 3 mil in BGA fan-out |
| Clearance | **0.10 mm** | 0.15 mm | 0.09 mm track/track; pad-track 0.10 mm |
| Via drill / diameter | **0.20 / 0.45 mm** | 0.30 / 0.60 mm (power, stitching) | Min 0.15/0.25 mm. **Extra cost below 0.2 mm drill, or 0.2-0.25 mm drill with diameter < 0.45 mm** - so 0.20/0.45 is the smallest standard-price via. Preferred min drill 0.2 mm. |
| PTH annular ring | 0.15 mm | 0.20 mm | Recommended 0.20, absolute min 0.15 mm |
| Hole to hole | 0.20 mm (vias), 0.45 mm (pad holes) | | Same |
| Via hole to track | 0.20 mm | | 0.20 mm (inner layers via hole to copper 0.20, PTH 0.30) |
| Copper to board edge | **0.25 mm** | | 0.20 mm routed edge (0.40 mm V-cut) |
| Min SMD pad | 0.25 x 0.25 mm | | Same; SMD pad-pad 0.15 mm |
| Silkscreen line / text / to pad | 0.15 / 1.0 / 0.15 mm | | Same (our FP-14 already uses 0.15 mm) |
| Solder mask | expansion 0, min web 0.10 mm | | 1:1 opening; mask bridge 0.10 mm green (0.13 mm black/white) |
| Thermal vias in exposed pads | 0.20/0.45 mm, **tented from the bottom** + 50-70 % windowpane paste | | Filled-and-capped via-in-pad is "default for 6+ layers"; for 4 layers availability/price **[NOT ON PAGE]** - avoid it |
| Min PTH for component leads | 0.5 mm | | Recommended >= 0.5 mm |

Pushing further without extra cost would only mean 0.09 mm tracks; 0.10 mm keeps a margin against the +-20 %
track-width tolerance and is still plenty for 0.5 mm pitch QFN/LQFP fan-out.

## 4. Interface connectors on a 50 mm board

Free edge span between hole keepouts: 50 - 2 x 6.5 = **37 mm**.

| Connector | Box header length | Placement |
|---|---|---|
| Power bus 2x8 | **27.9 mm** | Fits along an edge |
| Audio port 2x10 | **33.0 mm** | Fits along an edge |
| Analog link 2x5 | **20.3 mm** | Fits along an edge |
| Host link 2x13 | **40.6 mm** | **Does not fit between the holes**: inset, inside the hole row (A1 and D1 only) |

Proposed fixed edges so modules line up: **power bus bottom**, inputs (audio port / analog in) **left**, outputs
**right**. **[decide]**

## 5. Net classes

| Class | Nets | Track | Clearance | Notes |
|---|---|---|---|---|
| Default | everything else | 0.15 | 0.15 | KiCad DRC floor 0.10 / 0.10 for tight spots |
| Clock | MCLK, BCLK, LRCK, TDM frame | **50-ohm microstrip, L1 over L2: about 0.15 mm** on 3313 (IPC-2141 estimate from h 0.0994 mm, Dk 4.1, 35 um Cu; **confirm in the JLC impedance calculator**) | **0.45** (3W) | 22-33 ohm series resistor at the source (spec section 5); no vias if possible, otherwise a GND via next to each. Impedance tolerance +-10 % standard. |
| Audio | analog signal nets | 0.25 | 0.30 | Away from clocks and switchers; balanced pairs routed together |
| Power | rails | 0.50 (pour where possible) | 0.20 | Up to +-16 V: clearance is not voltage-limited |
| GND | GND / AGND / DGND | pours | 0.20 | Converter modules join AGND and DGND under the converter (spec section 8) |

## 6. Fab order defaults

| Option | Proposal | Note |
|---|---|---|
| Surface finish | **ENIG** | Flat pads for 0.5 mm QFN/LQFP and the stencil. JLC offers HASL (leaded / lead-free), ENIG, OSP - **no immersion silver** (fab notes need updating). ENIG price on 4 layers **[NOT ON PAGE]**. |
| Mask / silkscreen | Green / white | Green gives the smallest mask bridge (0.10 mm). |
| Stencil | Framework-less, **0.12 mm** | Suits 0.5 mm pitch and 0603. **[stencil options not checked]** |
| Order number on silkscreen | Specify a location, or pay to remove | **[not checked]** |
| Panel | Single boards, 5 pcs per module | |

## 7. Fab notes (template) - align with JLC

`igorjankiewicz_kicad_template/fab_notes.txt` is generic. For JLC orders:
- note 4: immersion silver -> **ENIG** (JLC has no immersion silver);
- note 7: min width/space 4/4 mil -> design minimum 0.10/0.10 mm (4/4 mil) - matches;
- note 9: via-in-pad filled -> not used (tented thermal vias);
- note 10: mask 1:1 -> matches JLC;
- note 19: impedance -> clock nets 50 ohm single-ended on L1 (reference L2), if impedance control is ordered.
Keep the generic file and add a JLC variant? **[decide]**
