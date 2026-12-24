#!/usr/bin/env python3
"""Block diagram of CTRL V1.0(D) G00A.14S.B019 -> ../block_diagram.svg

Block positions are estimated from the top-side photo (component side, board edge with CN1 on the left),
in photo pixels of the portrait view (about 1450 x 1630 px of board). Links are colour-coded per interface:
solid = confirmed (firmware RE or traced), dashed = inferred, label with '?' = guess.
"""
import os
from html import escape

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'block_diagram.svg')

# ------------------------------------------------------------------ styles
FILL = {'mcu': '#fff3b0', 'iso': '#ffd6d6', 'if': '#d6e8ff', 'logic': '#e3f1dc', 'opamp': '#eef2e6',
        'conn': '#ffffff', 'power': '#ffe2c2', 'misc': '#f2f2f2', 'unk': '#e6e6e6'}
COL = {'uart': '#1f5fd1', 'i2c': '#1a9e3f', 'usb': '#7b2cbf', 'rs485': '#e07b00', 'can': '#d62828',
       'pwm': '#c2187a', 'sense': '#8a5a2b', 'fault': '#b00020', 'debug': '#555555', 'power': '#222222',
       'iso': '#008b8b', 'misc': '#888888'}
LEGEND = [('uart', 'UART (ARM <-> DSP, UART4 9600)'), ('i2c', 'I2C (EEPROM)'), ('usb', 'USB full speed'),
          ('rs485', 'RS-485 (USART1-3 via optos)'), ('iso', 'U31 <-> U53 link, comms-MCU signals'),
          ('can', 'CAN (isolated)'), ('pwm', 'PWM / gate + relay drive to power boards'),
          ('sense', 'Analog sensing to DSP ADC'), ('fault', 'Hardware fault / trip'),
          ('debug', 'SWD / JTAG'), ('power', 'Power'), ('misc', 'Other (clock, RTC backup, buzzer)')]

B = {}   # name -> (x, y, w, h)
svg = []      # background
BLK = []      # blocks
LNK = []      # link paths
LAB = []      # link labels (drawn last, on white)

def block(name, x, y, w, h, kind, lines, title=None):
    B[name] = (x, y, w, h)
    dash = ' stroke-dasharray="6 4"' if kind == 'unk' else ''
    sw = 2.5 if kind == 'conn' else 1.5
    BLK.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{FILL[kind]}" stroke="#333" stroke-width="{sw}"{dash}/>')
    t = [title or name] + lines
    fs = [15 if w >= 90 else 13] + [12 if w >= 90 else 11] * len(lines)
    total = sum(f + 2 for f in fs)
    cy = y + h / 2 - total / 2 + fs[0] - 2
    for i, (s, f) in enumerate(zip(t, fs)):
        wt = ' font-weight="bold"' if i == 0 else ''
        BLK.append(f'<text x="{x + w / 2}" y="{cy:.1f}" font-size="{f}" text-anchor="middle"{wt}>{escape(s)}</text>')
        cy += f + 2

def anchor(name, side, frac=0.5):
    x, y, w, h = B[name]
    return {'l': (x, y + h * frac), 'r': (x + w, y + h * frac), 't': (x + w * frac, y), 'b': (x + w * frac, y + h)}[side]

def link(a, b, kind, label='', dashed=False, both=True, via=None, lpos=0.5, loff=(0, -6), width=3):
    pts = [a] + (via or []) + [b]
    d = 'M ' + ' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in pts)
    da = ' stroke-dasharray="9 6"' if dashed else ''
    ms = f' marker-start="url(#s_{kind})"' if both else ''
    LNK.append(f'<path d="{d}" fill="none" stroke="{COL[kind]}" stroke-width="{width}"{da}{ms} marker-end="url(#e_{kind})"/>')
    if label:
        # label at lpos along the longest segment
        segs = list(zip(pts, pts[1:]))
        (x1, y1), (x2, y2) = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
        lx, ly = x1 + (x2 - x1) * lpos + loff[0], y1 + (y2 - y1) * lpos + loff[1]
        tag(lx, ly, label, COL[kind])

def tag(lx, ly, label, colour):
    w = 7.2 * len(label) + 6
    LAB.append(f'<rect x="{lx - w / 2:.1f}" y="{ly - 12:.1f}" width="{w:.1f}" height="16" rx="3" fill="#ffffff" fill-opacity="0.92"/>'
               f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="12" fill="{colour}" text-anchor="middle" font-weight="bold">{escape(label)}</text>')

# ------------------------------------------------------------------ board + regions
BX, BY, BW, BH = 10, 160, 1460, 1640
svg.append(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="14" fill="#f7fbff" stroke="#1d3b6e" stroke-width="4"/>')
svg.append(f'<text x="{BX + 20}" y="{BY + BH - 14}" font-size="14" fill="#1d3b6e">CTRL V1.0(D) G00A.14S.B019, top (component) side. Positions approximate, from the photo.</text>')
# analog front-end region
svg.append('<rect x="85" y="330" width="490" height="1340" rx="18" fill="#f3f7ec" stroke="#8a5a2b" stroke-width="1.5" stroke-dasharray="4 4"/>')
svg.append('<text x="95" y="324" font-size="14" fill="#8a5a2b" font-weight="bold">Analog front end + protection logic</text>')
# isolated side region
svg.append('<rect x="1172" y="168" width="292" height="1410" rx="18" fill="#eefafa" stroke="#008b8b" stroke-width="1.5" stroke-dasharray="4 4"/>')
svg.append('<text x="1318" y="1568" font-size="14" fill="#008b8b" font-weight="bold" text-anchor="middle">Isolated side</text>')

# ------------------------------------------------------------------ blocks (x, y from the photo)
block('CN1', 18, 520, 66, 660, 'conn', ['50-pin', 'MAIN', 'power', 'board', '', 'PV, battery,', 'grid, EPS:', 'switches,', 'relays,', 'current', 'sensors'])
block('CN2', 150, 1700, 430, 66, 'conn', ['26-pin to BATTERY power board', '(high/low-side switch drives, battery sensing)'])
block('?', 22, 285, 56, 120, 'unk', ['black', 'part'], title='?')
block('SMPS', 400, 185, 290, 280, 'power', ['Switching + linear regs', 'U22 buck + L1 2.2 uH', 'U19, U26, U28 (SOT-89/223)',
                                            '220 uF bulk caps', '2-pin CN? (top edge)'], title='POWER (main)')
# analog front end ICs
for r, x, y, part in [('U10', 150, 350, 'TL074'), ('U15', 262, 350, 'TL074'), ('U7', 150, 505, 'TL074'), ('U14', 290, 530, 'LM239'),
                      ('U6', 150, 665, 'TL074'), ('U5', 150, 975, 'LM239'), ('U12', 440, 975, 'LM239'),
                      ('U3', 95, 1180, 'TL074'), ('U2', 95, 1300, 'TL074'), ('U9', 215, 1350, 'LM239'), ('U1', 95, 1420, 'TL074'),
                      ('U4', 95, 1540, 'TL074'), ('U8', 205, 1540, 'TL074'), ('U11', 330, 1580, 'TL074'), ('U27', 620, 1660, 'TL074')]:
    block(r, x, y, 92, 58, 'opamp' if part == 'TL074' else 'logic', [part])
block('U17', 295, 975, 100, 58, 'logic', ['MC14071B OR'])
block('U21', 455, 1590, 100, 58, 'logic', ['MC14081B AND'])
block('U13', 270, 655, 120, 70, 'if', ['74HCT244'])
block('U23', 200, 1205, 118, 74, 'if', ['74HCT240'])
block('U16', 425, 1315, 118, 74, 'if', ['74HCT240'])
block('U25', 280, 860, 100, 56, 'if', ['x245A'])
block('U24', 440, 820, 100, 56, 'if', ['x245A'])
# ARM area
block('BUZ1', 715, 175, 110, 80, 'misc', ['buzzer'])
BLK.append('<circle cx="905" cy="330" r="78" fill="#f2f2f2" stroke="#333" stroke-width="1.5"/>')
BLK.append('<text x="905" y="322" font-size="15" text-anchor="middle" font-weight="bold">C90</text>'
           '<text x="905" y="340" font-size="12" text-anchor="middle">1 F 5.5 V supercap</text>')
B['C90'] = (827, 252, 156, 156)
block('U29', 770, 440, 50, 34, 'unk', ['?'])
block('XL1', 612, 590, 62, 36, 'misc', ['8 MHz'])
block('XL2', 612, 545, 62, 36, 'misc', ['32 kHz'])
block('U32', 880, 545, 92, 62, 'logic', ['AT24C08B', 'EEPROM'])
block('U31', 690, 625, 170, 150, 'mcu', ['STM32F105RCT6', 'main ARM', 'Modbus, settings,', 'RTC scheduler'])
block('CN6', 890, 645, 64, 145, 'conn', ['2x4', 'SWD?'])
block('CN4', 590, 830, 280, 58, 'conn', ['11-pin wire-to-board, function unknown'])
block('CN5', 890, 840, 64, 64, 'conn', ['2-pin'])
# DSP area
block('CN7', 920, 1150, 72, 170, 'conn', ['2x4', 'JTAG', '(traced)'])
block('U30', 660, 1260, 190, 190, 'mcu', ['TMS320F28069PZT', 'C2000 DSP', 'PWM, grid protection,', 'ADC sensing'])
block('XL3', 905, 1370, 70, 80, 'misc', ['crystal', '(freq ?)'])
# isolation barrier column
block('U47', 1052, 175, 116, 72, 'iso', ['ADuM3160', 'USB isolator'])
block('U46', 1052, 282, 116, 72, 'iso', ['ISO1050', 'isol. CAN'])
block('U45', 1052, 389, 116, 72, 'iso', ['ISO1050', 'isol. CAN'])
for i in range(11):
    r = f'U{44 - i}'
    block(r, 1060, 500 + i * 94, 100, 78, 'iso', ['6N137'])
svg.append('<line x1="1110" y1="165" x2="1110" y2="1600" stroke="#d62828" stroke-width="2" stroke-dasharray="3 5"/>')
svg.append('<text x="1110" y="1622" font-size="13" fill="#d62828" text-anchor="middle" font-weight="bold">isolation barrier</text>')
# isolated side
block('CN12', 1385, 195, 70, 250, 'conn', ['8-pin', 'comms', 'board', '', 'USB (4)', '3.3 V', 'GND', 'comms', 'MCU', 'signals'])
block('U49', 1190, 495, 96, 56, 'if', ['SN65176B', 'RS-485'])
block('U50', 1190, 585, 96, 56, 'if', ['SN65176B', 'RS-485'])
block('U51', 1190, 675, 96, 56, 'if', ['SN65176B', 'RS-485'])
block('CN11', 1385, 480, 70, 350, 'conn', ['16-pin', 'comms', 'board', '', 'all RJ45', 'signals', '(5 ports:', 'meter +', 'battery', 'RS-485,', '...)'])
block('U52', 1200, 915, 92, 58, 'opamp', ['TL074'])
block('CN10', 1385, 860, 70, 64, 'conn', ['2-pin'])
block('U54', 1395, 950, 54, 44, 'unk', ['reg?'])
block('CN9', 1385, 1050, 70, 64, 'conn', ['2-pin'])
block('CN8', 1195, 1020, 64, 150, 'conn', ['2x5', 'SWD?'])
block('U53', 1275, 1170, 140, 110, 'mcu', ['STM32F103C8T6', 'isolated', 'monitor'])
block('XL4', 1275, 1330, 140, 40, 'misc', ['8 MHz'])
block('ISOPWR', 990, 1625, 470, 140, 'power', ['U33 controller?, L3 CM choke, U48, TX1 flyback,', 'U55: isolated auxiliary supply'],
      title='POWER (isolated flyback)')

# ------------------------------------------------------------------ links
# power
link(anchor('CN1', 'r', 0.08), anchor('SMPS', 'l', 0.6), 'power', 'supply in?', dashed=True, both=False, via=[(250, 573), (250, 353)], lpos=0.5, loff=(0, -8))
link(anchor('SMPS', 'r', 0.75), anchor('U31', 't', 0.25), 'power', '3.3 / 5 V rails', dashed=True, both=False, via=[(732, 395)], lpos=0.55, loff=(-55, 0))
link(anchor('ISOPWR', 't', 0.98), anchor('U53', 'r', 0.5), 'power', 'isolated rails', dashed=True, both=False, via=[(1462, 1225)], lpos=0.5, loff=(-50, 0))
# ARM <-> DSP UART4 (confirmed in Gen3 fw 318)
link(anchor('U31', 'b', 0.35), anchor('U30', 't', 0.35), 'uart', 'UART4 (PC10/PC11)', via=[(749, 1000), (726, 1000)], lpos=0.6, loff=(0, 0))
# I2C
link(anchor('U31', 'r', 0.05), anchor('U32', 'b', 0.5), 'i2c', 'I2C', via=[(926, 632)], lpos=0.5, loff=(0, -8))
# USB
link(anchor('U31', 't', 0.6), anchor('U47', 'l', 0.5), 'usb', '', dashed=True, via=[(792, 500), (1000, 500), (1000, 211)])
tag(1000, 440, 'USB PA11/12', COL['usb'])
link(anchor('U47', 'r', 0.5), (1385, 211), 'usb', 'USB to comms board')
# RS-485 chain: U31 USART1-3 -> optos -> SN65176B -> connectors
link(anchor('U31', 'b', 0.65), anchor('U42', 'l', 0.5), 'rs485', 'USART1-3 + DE', dashed=True, via=[(800, 802), (1047, 802), (1047, 727)], lpos=0.62, loff=(0, -6))
for r, o in [('U49', 'U44'), ('U50', 'U43'), ('U51', 'U42')]:
    link(anchor(o, 'r', 0.5), anchor(r, 'l', 0.5), 'rs485', '', dashed=True, via=[(1175, anchor(o, 'r')[1]), (1175, anchor(r, 'l')[1])])
for r in ['U49', 'U50', 'U51']:
    link(anchor(r, 'r', 0.5), (1385, anchor(r, 'r')[1]), 'rs485', '', dashed=True)
tag(1336, 760, 'A/B to RJ45 via CN11', COL['rs485'])
# U31 <-> U53 via optos
link(anchor('U31', 'b', 0.95), anchor('U38', 'l', 0.5), 'iso', 'U31 <-> U53?', dashed=True, via=[(851, 820), (1030, 820), (1030, 1129)], lpos=0.5, loff=(-45, 0))
link(anchor('U38', 'r', 0.5), anchor('U53', 'l', 0.3), 'iso', '', dashed=True, via=[(1268, 1129), (1268, 1203)])
link((1385, 430), anchor('U53', 't', 0.69), 'iso', 'comms-MCU signals?', dashed=True, via=[(1372, 430), (1372, 1170)], lpos=0.81, loff=(0, 0))
# CAN
link(anchor('U30', 't', 0.8), anchor('U45', 'l', 0.6), 'can', 'eCAN-A GPIO30/31?', dashed=True, via=[(812, 1135), (1015, 1135), (1015, 432)], lpos=0.2, loff=(-72, 0))
link(anchor('U45', 'r', 0.5), (1385, 805), 'can', '', dashed=True, via=[(1355, 425), (1355, 805)])
link(anchor('U46', 'r', 0.5), (1385, 780), 'can', '', dashed=True, via=[(1325, 318), (1325, 780)])
tag(1236, 310, 'CANH/L to RJ45?', COL['can'])
link(anchor('U53', 't', 0.8), anchor('U46', 'r', 0.75), 'can', 'or U53 bxCAN?', dashed=True, via=[(1387, 1140), (1305, 1140), (1305, 336)], lpos=0.31, loff=(0, 0))
# DSP PWM / gate enables -> buffers -> CN1
link(anchor('U30', 'l', 0.25), anchor('U16', 'r', 0.5), 'pwm', 'ePWM', dashed=True, both=False, via=[(600, 1307), (600, 1352)], lpos=0.5, loff=(28, 0))
link(anchor('U16', 'b', 0.1), (437, 1700), 'pwm', '', dashed=True, both=False)
tag(437, 1678, 'switch drives', COL['pwm'])
link(anchor('U30', 'l', 0.1), anchor('U23', 't', 0.5), 'pwm', 'battery DC/DC PWM', dashed=True, both=False, via=[(259, 1279)], lpos=0.45, loff=(0, -6))
link(anchor('U23', 'l', 0.5), (196, 1700), 'pwm', '', dashed=True, both=False, via=[(196, 1242)])
link(anchor('U30', 'l', 0.03), anchor('U13', 'b', 0.5), 'pwm', '', dashed=True, both=False, via=[(410, 1266), (410, 790), (330, 790)])
tag(410, 1215, 'gate/relay drive?', COL['pwm'])
link(anchor('U13', 't', 0.5), anchor('CN1', 'r', 0.18), 'pwm', 'inverter / relays?', dashed=True, both=False, via=[(330, 640)], lpos=0.5, loff=(0, -6))
# analog sensing: CN1/CN2 -> AFE -> DSP ADC
link(anchor('CN1', 'r', 0.55), anchor('U5', 'l', 0.5), 'sense', 'V/I sense', dashed=True, both=False, via=[(118, 883), (118, 1004)], lpos=0.5, loff=(0, -8))
link(anchor('CN2', 't', 0.1), anchor('U4', 'b', 0.5), 'sense', 'battery V/I?', dashed=True, both=False, lpos=0.5, loff=(-10, 0))
link(anchor('U1', 'r', 0.5), anchor('U30', 'l', 0.7), 'sense', 'to ADCINA/B', dashed=True, both=False, via=[(620, 1449), (620, 1393)], lpos=0.35, loff=(0, -6))
link(anchor('U27', 't', 0.5), anchor('U30', 'b', 0.25), 'sense', '', dashed=True, both=False, via=[(666, 1550), (707, 1550)])
# fault: comparators -> OR/AND -> DSP trip zone
link(anchor('U5', 'r', 0.5), anchor('U17', 'l', 0.5), 'fault', '', dashed=True, both=False)
link(anchor('U12', 'l', 0.5), anchor('U17', 'r', 0.5), 'fault', '', dashed=True, both=False)
link(anchor('U17', 'b', 0.5), anchor('U21', 't', 0.3), 'fault', '', dashed=True, both=False, via=[(345, 1160), (580, 1160), (580, 1565), (485, 1565)])
tag(580, 1520, 'trip', COL['fault'])
link(anchor('U21', 'r', 0.5), anchor('U30', 'b', 0.7), 'fault', 'TZ?', dashed=True, both=False, via=[(793, 1619)], lpos=0.6, loff=(0, -6))
# debug
link(anchor('CN7', 'l', 0.6), anchor('U30', 'r', 0.15), 'debug', 'JTAG', both=False, via=[(890, 1252), (890, 1288)], lpos=0.5, loff=(-16, 0))
link(anchor('CN6', 'l', 0.6), anchor('U31', 'r', 0.6), 'debug', '', dashed=True, both=False)
link(anchor('CN8', 'r', 0.8), anchor('U53', 'l', 0.7), 'debug', '', dashed=True, both=False)
# misc
link(anchor('C90', 'b', 0.3), anchor('U31', 't', 0.85), 'misc', 'VBAT', dashed=True, both=False, via=[(874, 470), (834, 470)], lpos=0.5, loff=(0, -6))
link(anchor('U29', 't', 0.5), anchor('BUZ1', 'b', 0.73), 'misc', '', dashed=True, both=False)
link(anchor('XL1', 'r', 0.5), anchor('U31', 'l', 0.05), 'misc', '', dashed=True, both=False, via=[(682, 608), (682, 632)])
link(anchor('XL2', 'r', 0.5), anchor('U31', 't', 0.05), 'misc', '', dashed=True, both=False, via=[(698, 563)])
link(anchor('U31', 'l', 0.4), anchor('U24', 'r', 0.3), 'misc', 'bus?', dashed=True, via=[(560, 685), (560, 837)], lpos=0.5, loff=(-22, 0))
link(anchor('U24', 'r', 0.8), anchor('CN4', 'l', 0.5), 'misc', '', dashed=True, both=False)

# ------------------------------------------------------------------ legend
LX = 1500
leg = [f'<text x="{LX}" y="40" font-size="24" font-weight="bold">GivEnergy Gen2 control board: block diagram</text>',
       f'<text x="{LX}" y="66" font-size="14">CTRL V1.0(D) G00A.14S.B019, S/N QX21124901700006 (G233)</text>',
       f'<text x="{LX}" y="110" font-size="16" font-weight="bold">Interfaces</text>']
y = 135
for k, txt in LEGEND:
    leg.append(f'<line x1="{LX}" y1="{y - 4}" x2="{LX + 50}" y2="{y - 4}" stroke="{COL[k]}" stroke-width="4"/>'
               f'<text x="{LX + 60}" y="{y}" font-size="14">{escape(txt)}</text>')
    y += 26
y += 10
leg.append(f'<line x1="{LX}" y1="{y - 4}" x2="{LX + 50}" y2="{y - 4}" stroke="#333" stroke-width="3"/>'
           f'<text x="{LX + 60}" y="{y}" font-size="14">solid: confirmed (firmware RE / traced)</text>')
y += 24
leg.append(f'<line x1="{LX}" y1="{y - 4}" x2="{LX + 50}" y2="{y - 4}" stroke="#333" stroke-width="3" stroke-dasharray="9 6"/>'
           f'<text x="{LX + 60}" y="{y}" font-size="14">dashed: inferred from parts / placement</text>')
y += 24
leg.append(f'<text x="{LX + 60}" y="{y}" font-size="14">"?" in a label: a guess, needs continuity</text>')
y += 40
leg.append(f'<text x="{LX}" y="{y}" font-size="16" font-weight="bold">Blocks</text>')
y += 24
for k, txt in [('mcu', 'MCU / DSP'), ('iso', 'Isolator (barrier)'), ('if', 'Interface / buffer / transceiver'),
               ('opamp', 'Op-amp (TL074)'), ('logic', 'Comparator / logic / EEPROM'), ('conn', 'Connector'),
               ('power', 'Power supply (grouped)'), ('misc', 'Crystal / passive / buzzer'), ('unk', 'Unidentified')]:
    dash = ' stroke-dasharray="6 4"' if k == 'unk' else ''
    leg.append(f'<rect x="{LX}" y="{y - 14}" width="50" height="18" fill="{FILL[k]}" stroke="#333"{dash}/>'
               f'<text x="{LX + 60}" y="{y}" font-size="14">{txt}</text>')
    y += 26
y += 14
notes = ['Notes',
         '- U30 <-> U31 UART4: Gen3 fw 318 sends settings to the DSP',
         '  on UART4 (PC10/PC11); assumed the same on this board.',
         '- CN11/CN12 go to the comms board (RJ45 signals; USB +',
         '  3.3 V + comms-MCU lines). CN1 = main power board,',
         '  CN2 = battery power board (user, 2026-12-19).',
         '- Which USART1-3 drives which RS-485 port is still open.',
         '- U31 fw has no CAN driver: the ISO1050s are driven by',
         '  the DSP (eCAN-A) or U53, or unused.',
         '- Not shown: passives, LEDs, U56/U57 (bottom side);',
         '  U18/U20 not found.',
         '- Board looks 4-layer: links are not photo-traced.']
for i, n in enumerate(notes):
    w = ' font-weight="bold" font-size="16"' if i == 0 else ' font-size="13"'
    leg.append(f'<text x="{LX}" y="{y}"{w}>{escape(n)}</text>')
    y += 21

defs = ['<defs>']
for k, c in COL.items():
    defs.append(f'<marker id="e_{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
                f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>')
    defs.append(f'<marker id="s_{k}" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
                f'<path d="M10,0 L0,5 L10,10 z" fill="{c}"/></marker>')
defs.append('</defs>')
W, H = 2130, 1830
doc = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Helvetica, Arial, sans-serif">', f'<rect width="{W}" height="{H}" fill="#ffffff"/>'] + defs + svg + LNK + BLK + LAB + leg + ['</svg>']
open(OUT, 'w').write('\n'.join(doc) + '\n')
print('wrote', OUT)
