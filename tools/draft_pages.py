#!/usr/bin/env python3
"""First-draft schematic pages for sampler_rev1 (stage 1, one board), generated with hw-agent-kit/schgen.

Only parts with closure are drawn; open items are left as notes / labels on the pages.
A page is written only while it holds no symbols (once edited in KiCad it is never overwritten):
    python3 tools/draft_pages.py d1 a1 p2      [--force to redraw a page from scratch]

Facts used (sources in each function): Raspberry Pi HAT+ spec (RP-008281-DS-2), TI ISO7740 / ISO1541 /
TCA9534 / LMK1C1104 / TPS7A20, NDK NZ2520SDA, onsemi CAT24C32 datasheets (ij-kicad-library/temp/sampler_rev1/ds).
"""
import math
import os
import sys

sys.path.insert(0, '/home/igor/Public/kicad/hw-agent-kit')
from schgen import Page, grid  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hardware', 'sampler_rev1.kicad_sch')
FORCE = '--force' in sys.argv

POWER = ['+16V_A', '-16V_A', '+7V_A', '+5V_D', 'GND', '+3V3_ISO', '+3V3_CLK', '+3V3_PI', 'GND_PI']
GLOBAL = (['BCLK', 'LRCK', 'MCLK_HOST', 'SDA', 'SCL', 'nMUTE', 'PGOOD']
          + [f'{d}{i}' for d in ('OUT', 'IN') for i in range(4)]
          + [f'{p}_{s}' for p in ('PA', 'PB') for s in ('MCLK', 'BCLK', 'LRCK', 'DATA0', 'nRESET')])

C100N = 'CL10B104KB8NNNC'     # 100n 50V X7R 0603
C10N = 'GRM1885C1H103JA01D'   # 10n 50V C0G 0603
C1U = 'CL10B105KA8NNNC'       # 1u 25V X7R 0603
R = {'33R': 'RC0603FR-0733RL', '1K': 'RC0603FR-071KL', '2.2K': 'RC0603FR-072K2L', '3.9K': 'RC0603FR-073K9L',
     '10K': 'RC0603FR-0710KL'}


def setup_project():
    """Schematic look borrowed from mayfield_rev_1 (the user's own board): rails drawn red and thick (net class
    Power), clocks purple (net class Clock), page references next to global labels. PCB values of the classes
    stay at Default until constraints/module-template.md is turned into board rules."""
    import json
    pro = ROOT.replace('.kicad_sch', '.kicad_pro')
    d = json.load(open(pro, encoding='utf-8'))
    ns = d['net_settings']
    base = next(c for c in ns['classes'] if c['name'] == 'Default')
    want = {'Power': ('rgb(194, 0, 0)', 12, ['+*', '-*']),
            'Clock': ('rgb(132, 0, 132)', 6, ['*MCLK*', '*BCLK*', '*LRCK*', 'XO*_OUT'])}
    ns['classes'] = [c for c in ns['classes'] if c['name'] not in want]
    for i, (name, (color, width, pats)) in enumerate(want.items()):
        ns['classes'].append(dict(base, name=name, schematic_color=color, wire_width=width, priority=i))
    ns['netclass_patterns'] = [p for p in ns.get('netclass_patterns', []) if p['netclass'] not in want]
    ns['netclass_patterns'] += [{'netclass': n, 'pattern': p} for n, (_, _, pats) in want.items() for p in pats]
    d['schematic'].setdefault('drawing', {})['intersheets_ref_show'] = True
    open(pro, 'w', encoding='utf-8').write(json.dumps(d, indent=2) + '\n')


def root_toc():
    """Root page as a table of contents, the way the user's mayfield_rev_1 does it: one 99 x 10 mm sheet box per
    page, stacked in page order, the page name in 8 mm black text inside the box, file name hidden."""
    import re
    from iface import block
    s = open(ROOT, encoding='utf-8').read()
    blocks = []
    for m in re.finditer(r'\n\t\(sheet\b', s):
        b = block(s, m.start() + 2)
        page = int(re.search(r'\(page "(\d+)"\)', b).group(1))
        blocks.append((page, b))
    names = [re.search(r'\(property "Sheetname" "([^"]*)"', b).group(1) for _, b in blocks]
    W = max(99.06, math.ceil((max(len(n) for n in names) * 7.0 + 5) / 2.54) * 2.54)   # 8 mm text ~7 mm/char
    for k, (page, b) in enumerate(sorted(blocks)):
        y = 27.94 + 10.16 * k
        nb = re.sub(r'\(at [-\d.]+ [-\d.]+\)\s*\(size [-\d.]+ [-\d.]+\)', f'(at 22.86 {y:g}) (size {W:g} 10.16)', b, count=1)
        nb = re.sub(r'\(stroke\s*\(width [-\d.]+\)\s*\(type \w+\)\s*(\(color[^)]*\)\s*)?\)',
                    '(stroke (width 0.1524) (type solid) (color 0 0 0 1))', nb, count=1)
        def prop(name, at, font, hide):
            return lambda m: (f'(property "{name}" {m.group(1)} (at {at}) (show_name no) (do_not_autoplace no)'
                              f'{" (hide yes)" if hide else ""} (effects (font {font}) (justify left {"bottom" if not hide else "top"})))')
        for name, at, font, hide in (('Sheetname', f'22.86 {y + 10.16:g} 0', '(size 8 8) (color 0 0 0 1)', False),
                                     ('Sheetfile', f'22.86 {y + 11:g} 0', '(size 1.27 1.27)', True)):
            i = nb.find(f'(property "{name}"')
            pb = block(nb, i)
            val = re.match(r'\(property "[^"]*" ("(?:\\.|[^"\\])*")', pb).group(1)
            nb = nb.replace(pb, prop(name, at, font, hide)(type('M', (), {'group': lambda self, i: val})()), 1)
        nb = nb.replace('(fields_autoplaced yes)', '')
        s = s.replace(b, nb, 1)
    # overview note to the right of the table of contents
    s = re.sub(r'\(text "Stage 1: all rev1 modules on one board(.*?)\(at [-\d.]+ ([-\d.]+) 0\)',
               lambda m: m.group(0).replace(m.group(0)[m.group(0).rfind('(at '):], f'(at 22.86 {27.94 + 10.16 * len(blocks) + 12.7:g} 0)'), s, flags=re.S)
    for i, l in enumerate(('power symbols) using the interface-spec names', 'Signal flow: Pi 5', 'inputs -> A6 preamp')):
        s = re.sub(r'(\(text "' + re.escape(l) + r'[^"]*"\s*\(exclude_from_sim no\)\s*)\(at [-\d.]+ [-\d.]+ 0\)',
                   lambda m: m.group(1) + f'(at 22.86 {27.94 + 10.16 * len(blocks) + 16.51 + 3.81 * i:g} 0)', s)
    open(ROOT, 'w', encoding='utf-8').write(s)


def page(file, base):
    return Page(ROOT, file, POWER, GLOBAL, base, force=FORCE)


def caps(pg, row, x0, y, ref0, step=10.16):
    """Row of vertical capacitors: [(mpn, top net, bottom net), ...]."""
    for k, (mpn, top, bot) in enumerate(row):
        pg.two('Capacitors', mpn, (x0 + k * step, y), f'C{ref0 + k}', top, bot)


def res(pg, row, x0, y, ref0, step=10.16):
    for k, (val, top, bot) in enumerate(row):
        pg.two('Resistors', R[val], (x0 + k * step, y), f'R{ref0 + k}', top, bot)


# ---------------------------------------------------------------------------------------------- D1
def d1():
    """D1 host adapter: Pi 5 40-pin socket, isolators, HAT+ ID EEPROM.

    HAT+ spec: ID_SD/ID_SC only to the ID EEPROM + 3.9k pull-ups to 3V3; CAT24C32 (16-bit addressing, WP
    protects the whole array), WP pulled up with 1k to 3V3 + test point; address 0x50 (Standard HAT+:
    A2..A0 = 0). No power source on the 3V3 pins; this board does not power the Pi (5V pins unused).
    The Pi side of every isolator runs from the Pi's own 3V3 (+3V3_PI / GND_PI) - when the Pi is off,
    nothing drives its GPIOs. GPIO2/3 have ~2k pull-ups on the Pi.
    ISO7740: EN2 high or open = outputs on; 0.1 uF per side. Lanes 1-3 per interface spec 4.1 (directions
    inferred, [VERIFY RP1]); stage 1 uses lane 0 only. Undriven isolator inputs get 10k pull-downs.
    """
    pg = Page(ROOT, 'd1_host.kicad_sch', POWER, GLOBAL, 200, force=FORCE, paper='A3')
    pg.note('D1 HOST ADAPTER - Raspberry Pi 5 40-pin header, HAT+ ID EEPROM, digital isolators (interface spec 4).\n'
            'Isolated side, to A1: BCLK, LRCK, OUT0-OUT3, IN0-IN3, SDA, SCL; +3V3_ISO (from A1) powers it.', (15.24, 22.86), 1.5)
    TOP = 35.56

    pg.begin()
    j = pg.part('db', 'Connector_THT', 'SSW-120-01-G-D', (101.6, 101.6), 'J201')
    gpio = {3: 'PI_SDA', 5: 'PI_SCL', 27: 'ID_SD', 28: 'ID_SC', 12: 'PI_BCLK', 35: 'PI_LRCK',
            38: 'PI_DIN0', 40: 'PI_DOUT0', 15: 'PI_DIN1', 16: 'PI_DOUT1', 18: 'PI_DIN2', 22: 'PI_DOUT2',
            37: 'PI_DIN3', 13: 'PI_DOUT3'}
    nets = {n: ('+3V3_PI' if n in (1, 17) else 'GND_PI' if n in (6, 9, 14, 20, 25, 30, 34, 39) else gpio.get(n))
            for n in range(1, 41)}
    pg.connect(j, nets, flags=('+3V3_PI', 'GND_PI'))
    fa = pg.end_block('Raspberry Pi 5 header', 15.24, TOP,
                      note='+3V3_PI / GND_PI are the Pi\'s own rails.\n5V pins unused: this board never powers the Pi.')

    def iso(ref, at, v1, g1, v2, g2, ins, outs, pulls=()):
        u = pg.part('sym', 'asic-smd', 'ISO7740DWR', at, ref)
        nets = {'VCC1': v1, 'GND1': g1, 'VCC2': v2, 'GND2': g2, 'EN2': v2, 'NC': None}
        nets.update(zip(('INA', 'INB', 'INC', 'IND'), ins))
        nets.update(zip(('OUTA', 'OUTB', 'OUTC', 'OUTD'), outs))
        pg.connect(u, nets, decouple={v1: [C100N], v2: [C100N]})
        if pulls:
            pg.pulls(u, [(R['10K'], n, 'GND') for n in pulls])
        return u
    xb = fa[2] + 5.08
    pg.begin()
    iso('U201', (101.6, 101.6), '+3V3_PI', 'GND_PI', '+3V3_ISO', 'GND',
        ['PI_DOUT0', 'PI_DOUT1', 'PI_DOUT2', 'PI_DOUT3'], ['OUT0', 'OUT1', 'OUT2', 'OUT3'])
    f1 = pg.end_block('Isolators: host -> audio', xb, TOP, note='Pi side from the Pi\'s 3V3; EN2 tied high = outputs on.')
    pg.begin()
    iso('U202', (101.6, 101.6), '+3V3_ISO', 'GND', '+3V3_PI', 'GND_PI',
        ['BCLK', 'LRCK', 'IN0', 'IN1'], ['PI_BCLK', 'PI_LRCK', 'PI_DIN0', 'PI_DIN1'], pulls=('BCLK', 'LRCK', 'IN1'))
    f2 = pg.end_block('Isolators: audio -> host (clocks, lanes 0-1)', xb, f1[3] + 5.08,
                      note='10k pull-downs: inputs defined while A1 does not drive them.')
    xc = max(f1[2], f2[2]) + 5.08
    pg.begin()
    iso('U203', (101.6, 101.6), '+3V3_ISO', 'GND', '+3V3_PI', 'GND_PI',
        ['IN2', 'IN3', 'GND', 'GND'], ['PI_DIN2', 'PI_DIN3', None, None], pulls=('IN2', 'IN3'))
    f3 = pg.end_block('Isolators: audio -> host (lanes 2-3)', xc, TOP, note='Unused in stage 1 (lane 0 only).')

    pg.begin()
    i2c = pg.part('sym', 'asic-smd', 'ISO1541DR', (101.6, 101.6), 'U204')
    pg.connect(i2c, {'VCC1': '+3V3_PI', 'GND1': 'GND_PI', 'SDA1': 'PI_SDA', 'SCL1': 'PI_SCL',
                     'VCC2': '+3V3_ISO', 'GND2': 'GND', 'SDA2': 'SDA', 'SCL2': 'SCL'},
               decouple={'+3V3_PI': [C100N], '+3V3_ISO': [C100N]})
    f4 = pg.end_block('I2C isolator', xc, f3[3] + 5.08,
                      note='Pi I2C1 (2k pull-ups on the Pi) <-> audio-side bus\n(pull-ups on A1).')

    pg.begin()
    ee = pg.part('db', 'Memory_EEPROM', 'CAT24C32WI-GT3', (101.6, 101.6), 'U205')
    pg.connect(ee, {'VCC': '+3V3_PI', 'GND': 'GND_PI', 'A0': 'GND_PI', 'A1': 'GND_PI', 'A2': 'GND_PI',
                    'SDA': 'ID_SD', 'SCL': 'ID_SC', 'WP': 'ID_WP'}, decouple={'+3V3_PI': [C100N]})
    pg.pulls(ee, [(R['3.9K'], 'ID_SD', '+3V3_PI'), (R['3.9K'], 'ID_SC', '+3V3_PI'),
                  (R['1K'], 'ID_WP', '+3V3_PI', 'TP201')])
    pg.end_block('HAT+ ID EEPROM', 15.24, fa[3] + 5.08,
                 note='Address 0x50 (HAT+ spec).\n3.9k pull-ups, WP 1k pull-up.\nDrive TP201 low to program.')
    pg.write()
    return pg.path


# ---------------------------------------------------------------------------------------------- A1
def a1():
    """A1 clock and audio hub - parts with closure only (framer / BCLK-LRCK generation is open).

    NZ2520SDA (NSC5083D): ST high or open = run, low = standby with three-state output -> the two XOs share
    one line (MCLK_SRC), only one enabled at a time; 33R at each output limits current if software ever
    enables both. 0.01 uF bypass per NDK + 100n.
    LMK1C1104: 1G has an internal 300k pull-down, datasheet: pull up to VDD; CLKIN has a 300k pull-down.
    TCA9534: no internal I/O pull-ups (unlike TCA9554) - all I/O float as inputs after power-up, so the
    defaults come from external resistors: 48 kHz XO on, 44.1 kHz XO off, both converters held in reset.
    Address 0x20 (A2..A0 = 0). INT unused.
    TPS7A2033 (from +5V_D): one for the clock rail (XOs + buffer), one for +3V3_ISO (expander, I2C
    pull-ups, audio side of D1's isolators). 1 uF in / out.
    """
    pg = Page(ROOT, 'a1_clock.kicad_sch', POWER, GLOBAL, 300, force=FORCE, paper='A3')
    pg.note('A1 CLOCK AND AUDIO HUB - master clock, MCLK fan-out, GPIO expander 0x20, 3.3 V rails (spec 5-7).\n'
            'To A2: PA_MCLK, PA_BCLK, PA_LRCK, PA_DATA0, PA_nRESET.  To A5: PB_*.  Host side: BCLK, LRCK, OUT0-3, IN0-3.',
            (15.24, 22.86), 1.5)
    TOP = 35.56

    pg.begin()
    y = 101.6
    for ref, rail, fl in (('U301', '+3V3_CLK', ('+5V_D', 'GND')), ('U302', '+3V3_ISO', ())):
        if ref == 'U302':
            y = grid(pg.bottom() + 25.4)
        u = pg.part('db', 'Power_LDO', 'TPS7A2033PDBVR', (101.6, y), ref)
        pg.connect(u, {'VIN': '+5V_D', 'EN': '+5V_D', 'GND': 'GND', 'NC': None, 'VOUT': rail}, flags=fl,
                   decouple={'+5V_D': [C1U], rail: [C1U]})
    fa = pg.end_block('3.3 V rails', 15.24, TOP, note='TPS7A2033 from +5V_D.\nU301: TEMPORARY PWR_FLAGs until P2 is drawn.')

    pg.begin()
    pg.inline(R['33R'], 'OUT0', 'PA_DATA0', (101.6, 101.6))
    pg.inline(R['33R'], 'PB_DATA0', 'IN0', (101.6, 111.76))
    fl = pg.end_block('Lane 0 data routing', 15.24, fa[3] + 5.08, note='OUT0 -> A2, A5 -> IN0.')

    pg.begin()
    y = 101.6
    for ref, mpn, en, pull in (('Y301', 'NSC5083D-24.576M', 'XO48_EN', ('+3V3_CLK', 'XO48_EN')),
                               ('Y302', 'NSC5083D-22.5792M', 'XO44_EN', ('XO44_EN', 'GND'))):
        if ref == 'Y302':
            y = grid(pg.bottom() + 25.4)
        y_ = pg.part('db', 'Crystals', mpn, (101.6, y), ref)
        pg.connect(y_, {'~{ST}': en, 'VCC': '+3V3_CLK', 'GND': 'GND', 'OUT': 'MCLK_SRC'},
                   series={'OUT': (R['33R'], 'MCLK_SRC')}, decouple={'+3V3_CLK': [C10N, C100N]})
        up = pull[0] != en
        pg.pulls(y_, [(R['10K'], en, pull[0] if up else pull[1])])
    xb = max(fa[2], fl[2]) + 5.08
    fb = pg.end_block('Master clock oscillators', xb, TOP,
                      note='Share MCLK_SRC (three-state in standby): never enable both.\nDefaults: 48 kHz XO on, 44.1 kHz off.')

    pg.begin()
    b = pg.part('sym', 'asic-smd', 'LMK1C1104PWR', (101.6, 101.6), 'U303')
    pg.connect(b, {'VDD': '+3V3_CLK', 'GND': 'GND', 'CLKIN': 'MCLK_SRC', '1G': 'CLK_OE', 'Y3': None,
                   'Y0': 'PA_MCLK', 'Y1': 'PB_MCLK', 'Y2': 'MCLK_FR'},
               series={'Y0': (R['33R'], 'PA_MCLK'), 'Y1': (R['33R'], 'PB_MCLK'), 'Y2': (R['33R'], 'MCLK_FR')},
               decouple={'+3V3_CLK': [C100N]})
    pg.pulls(b, [(R['10K'], 'CLK_OE', '+3V3_CLK')])
    fc = pg.end_block('MCLK fan-out', fb[2] + 5.08, TOP, note='33R at the source. Y0 -> A2, Y1 -> A5, Y2 -> framer.')

    pg.begin()
    x = pg.part('sym', 'asic-smd', 'TCA9534PWR', (101.6, 101.6), 'U304')
    pg.connect(x, {'VCC': '+3V3_ISO', 'GND': 'GND', 'A0': 'GND', 'A1': 'GND', 'A2': 'GND', 'SDA': 'SDA',
                   'SCL': 'SCL', '~{INT}': None, 'P0': 'XO48_EN', 'P1': 'XO44_EN', 'P2': 'PA_nRESET',
                   'P3': 'PB_nRESET', 'P4': 'nMUTE', 'P5': 'FR_MODE', 'P6': None, 'P7': None},
               decouple={'+3V3_ISO': [C100N]})
    pg.pulls(x, [(R['2.2K'], 'SDA', '+3V3_ISO'), (R['2.2K'], 'SCL', '+3V3_ISO'),
                 (R['10K'], 'PA_nRESET', 'GND'), (R['10K'], 'PB_nRESET', 'GND')])
    pg.end_block('GPIO expander', fb[2] + 5.08, fc[3] + 5.08,
                 note='Address 0x20. nRESET pulled low = converters held in reset.\nP4 nMUTE: drive low or input, never high.')
    pg.note('OPEN: framer\nMCLK_FR, FR_MODE -> BCLK, LRCK,\nPA_BCLK, PA_LRCK, PB_BCLK, PB_LRCK', (xb, fb[3] + 10.16), 1.5)
    pg.write()
    return pg.path


# ---------------------------------------------------------------------------------------------- P2
def p2():
    """P2 power: regulators are open (bench supply details pending) - page left with its notes only.
    Until then A1 carries TEMPORARY PWR_FLAGs on +5V_D and GND (at U301); remove them when P2 is drawn."""
    return None

DRAW = {'d1': d1, 'a1': a1, 'p2': p2}

if __name__ == '__main__':
    setup_project()
    if '--toc' in sys.argv:
        root_toc()
    for name in [a for a in sys.argv[1:] if not a.startswith('--')] or DRAW:
        r = DRAW[name]()
        print('drew', r) if r else print(name, ': nothing to draw yet')
