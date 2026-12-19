#!/usr/bin/env python3
"""Generate the giv-ctrl-gen2 KiCad schematic skeleton (CTRL V1.0(D) G00A.14S.B019).

Places every identified IC and connector on five sub-sheets and connects ONLY the nets that are
known from firmware reverse engineering (F) or strongly inferred from part function and placement (I).
Everything else is deliberately left unconnected: the board was recreated from photos, not traced.

Writes the reference project ../skeleton/ (overwritten on every run). The hand-drawn project in
giv-ctrl-gen2/ is the real one; this skeleton is a cross-check of placements, markings and known nets.

    python3 gen/gen_sch.py [KICAD_SYMBOL_DIR]
"""
import os, re, sys, uuid, copy

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(os.path.dirname(HERE), 'skeleton')
PROJECT = 'skeleton'
STOCK = sys.argv[1] if len(sys.argv) > 1 else '/home/server/tools/kicad-10.0.8/AppDir/share/kicad/symbols'
OWN = os.path.join(os.path.dirname(os.path.dirname(PRJ)), 'ctrl_board.kicad_sym')
NS = uuid.UUID('6b1f2c1e-5d7a-4c3e-9f00-c7a1b0a2d019')   # deterministic UUIDs -> stable diffs
_uc = [0]
def U(tag=None):
    _uc[0] += 1
    return str(uuid.uuid5(NS, f'{tag}-{_uc[0]}'))

# ---------------------------------------------------------------- s-expression I/O
class Q(str):
    """A quoted string atom."""
def parse(text):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    st = [[]]
    for t in tok:
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop(); st[-1].append(x)
        elif t[0] == '"':
            st[-1].append(Q(re.sub(r'\\(.)', lambda m: {'n': '\n'}.get(m.group(1), m.group(1)), t[1:-1])))
        else:
            st[-1].append(t)
    return st[0]
def dump(x, ind=0):
    if isinstance(x, Q):
        return '"' + x.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(x, (int, float)):
        return fmt(x)
    if not isinstance(x, list):
        return str(x)
    simple = all(not isinstance(e, list) for e in x)
    if simple:
        return '(' + ' '.join(dump(e) for e in x) + ')'
    s = '(' + dump(x[0])
    for e in x[1:]:
        s += '\n' + '\t' * (ind + 1) + dump(e, ind + 1) if isinstance(e, list) else ' ' + dump(e)
    return s + '\n' + '\t' * ind + ')'
def fmt(v):
    v = round(float(v), 4)
    return str(int(v)) if v == int(v) else f'{v:g}'
def find(node, key):
    return [e for e in node if isinstance(e, list) and e and e[0] == key]

# ---------------------------------------------------------------- library access
def _file_syms(path):
    return {e[1]: e for e in find(parse(open(path).read())[0], 'symbol')}
_own = None
def load(lib, name):
    """Return the flattened lib_symbols entry (named lib:name) for a symbol."""
    global _own
    if lib == 'ctrl_board':
        _own = _own or _file_syms(OWN)
        src = copy.deepcopy(_own[name])
    else:
        src = copy.deepcopy(_file_syms(f'{STOCK}/{lib}.kicad_symdir/{name}.kicad_sym')[name])
    ext = find(src, 'extends')
    if ext:
        parent = load(lib, ext[0][1])
        pname = ext[0][1]
        out = parent
        out[1] = Q(f'{lib}:{name}')
        cprops = {p[1]: p for p in find(src, 'property')}
        for i, e in enumerate(out):
            if isinstance(e, list) and e and e[0] == 'property' and e[1] in cprops:
                out[i] = cprops.pop(e[1])
            if isinstance(e, list) and e and e[0] == 'symbol':
                e[1] = Q(re.sub('^' + re.escape(pname.split(':')[-1]) + '_', name + '_', e[1]))
        for p in cprops.values():
            out.insert(2, p)
        return out
    src[1] = Q(f'{lib}:{name}')
    return src

def pins(sym):
    """[(unit, number, name, type, x, y, angle)] in library coordinates (y up)."""
    out = []
    base = sym[1].split(':')[-1]
    for sub in find(sym, 'symbol'):
        m = re.match(re.escape(base) + r'_(\d+)_(\d+)$', sub[1])
        unit = int(m.group(1))
        for p in find(sub, 'pin'):
            at = find(p, 'at')[0]
            out.append((unit, find(p, 'number')[0][1], find(p, 'name')[0][1], p[1],
                        float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0))
    return out
def units(sym):
    us = {p[0] for p in pins(sym)}
    return sorted(u for u in us if u) or [1]
def bbox(sym, unit):
    xs, ys = [], []
    base = sym[1].split(':')[-1]
    for sub in find(sym, 'symbol'):
        u = int(re.match(re.escape(base) + r'_(\d+)_', sub[1]).group(1))
        if u not in (0, unit):
            continue
        for e in sub:
            if not isinstance(e, list):
                continue
            for k in ('start', 'end', 'at', 'center'):
                for pt in find(e, k):
                    xs.append(float(pt[1])); ys.append(float(pt[2]))
            for pts in find(e, 'pts'):
                for xy in find(pts, 'xy'):
                    xs.append(float(xy[1])); ys.append(float(xy[2]))
            if e[0] == 'pin':
                at = find(e, 'at')[0]; ln = float(find(e, 'length')[0][1]); a = int(float(at[3]))
                x, y = float(at[1]), float(at[2])
                dx, dy = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[a]
                xs += [x, x + dx * ln]; ys += [y, y + dy * ln]
    return min(xs), min(ys), max(xs), max(ys)

# ---------------------------------------------------------------- schematic model
G = 2.54
def snap(v):
    return round(v / 1.27) * 1.27

class Sheet:
    def __init__(self, name, fname, paper, title):
        self.name, self.fname, self.paper, self.title = name, fname, paper, title
        self.uuid = U('sheet-' + name)       # sheet file uuid
        self.symuuid = U('sheetsym-' + name)  # sheet symbol uuid in root
        self.items, self.libs, self.placed = [], {}, {}
    def lib(self, lib, name):
        k = f'{lib}:{name}'
        if k not in self.libs:
            self.libs[k] = load(lib, name)
        return self.libs[k]
    def text(self, s, x, y, size=1.8):
        self.items.append(['text', Q(s), ['exclude_from_sim', 'no'], ['at', x, y, 0],
                           ['effects', ['font', ['size', size, size]], ['justify', 'left', 'top']], ['uuid', Q(U())]])
    def place(self, ref, lib, name, x, y, value, unit=1, fields=None, footprint=None):
        sym = self.lib(lib, name)
        x, y = snap(x), snap(y)
        bx0, by0, bx1, by1 = bbox(sym, unit)
        props = {p[1]: p[2] for p in find(sym, 'property')}
        fp = footprint if footprint is not None else props.get('Footprint', '')
        def prop(k, v, px, py, hide):
            eff = ['effects', ['font', ['size', 1.27, 1.27]]]
            if hide:
                eff.append(['hide', 'yes'])
            return ['property', Q(k), Q(v), ['at', px, py, 0], eff]
        node = ['symbol', ['lib_id', Q(f'{lib}:{name}')], ['at', x, y, 0], ['unit', unit],
                ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'],
                ['uuid', Q(U(ref))],
                prop('Reference', ref, x + bx0, y - by1 - 3.81, False),
                prop('Value', value, x + bx0, y - by1 - 1.27, False),
                prop('Footprint', fp, x, y, True),
                prop('Datasheet', props.get('Datasheet', ''), x, y, True),
                prop('Description', props.get('Description', ''), x, y, True)]
        for k, v in (fields or {}).items():
            node.append(prop(k, v, x, y, True))
        node.append(['instances', ['project', Q(PROJECT), ['path', Q(f'/{ROOT_UUID}/{self.symuuid}'),
                                                            ['reference', Q(ref)], ['unit', unit]]]])
        self.items.append(node)
        self.placed[(ref, unit)] = (sym, x, y)
        return (x + bx0, y - by1, x + bx1, y - by0)   # sheet-coordinate bbox
    def pinpos(self, ref, num, unit=None):
        for (r, u), (sym, x, y) in self.placed.items():
            if r != ref or (unit and u != unit):
                continue
            for pu, pn, nm, ty, px, py, a in pins(sym):
                if pn == num and pu in (0, u):
                    return x + px, y - py, a, nm, ty
        raise KeyError(f'{ref}.{num}')
    def net(self, ref, num, label, expect=None, unit=None, shape='bidirectional'):
        px, py, a, nm, ty = self.pinpos(ref, num, unit)
        if expect and not re.search(expect, nm):
            raise SystemExit(f'{ref} pin {num} is {nm!r}, expected {expect!r}')
        dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]   # outward, sheet coords
        ex, ey = px + dx * G, py + dy * G
        self.items.append(['wire', ['pts', ['xy', px, py], ['xy', ex, ey]],
                           ['stroke', ['width', 0], ['type', 'default']], ['uuid', Q(U())]])
        ang, just = {(1, 0): (0, 'left'), (-1, 0): (180, 'right'), (0, -1): (90, 'left'), (0, 1): (270, 'right')}[(dx, dy)]
        self.items.append(['global_label', Q(label), ['shape', shape], ['at', ex, ey, ang], ['fields_autoplaced', 'yes'],
                           ['effects', ['font', ['size', 1.27, 1.27]], ['justify', just]], ['uuid', Q(U())],
                           ['property', Q('Intersheetrefs'), Q('${INTERSHEET_REFS}'), ['at', ex, ey, 0],
                            ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]]])
    def nc(self, ref, num, unit=None):
        px, py, *_ = self.pinpos(ref, num, unit)
        self.items.append(['no_connect', ['at', px, py], ['uuid', Q(U())]])
    def power_by_name(self, ref, rules):
        """Label power pins of ref by regex on pin name: rules = [(regex, net)]."""
        seen = set()
        for (r, u), (sym, x, y) in list(self.placed.items()):
            if r != ref:
                continue
            for pu, pn, nm, ty, px, py, a in pins(sym):
                if pu not in (0, u) or pn in seen:
                    continue
                for rx, netname in rules:
                    if re.fullmatch(rx, nm):
                        # stacked hidden pins share a position: label each visible position once
                        if any(abs(px - q[0]) < .01 and abs(py - q[1]) < .01 for q in seen if isinstance(q, tuple)):
                            seen.add(pn); break
                        self.net(ref, pn, netname, unit=u if pu else None, shape='input')
                        seen.add(pn); seen.add((px, py)); break
    def write(self):
        doc = ['kicad_sch', ['version', 20250114], ['generator', Q('gen_sch.py')], ['generator_version', Q('9.0')],
               ['uuid', Q(self.uuid)], ['paper', Q(self.paper)],
               ['title_block', ['title', Q(self.title)], ['company', Q('GivEnergy CTRL V1.0(D) G00A.14S.B019 (recreated)')],
                ['comment', 1, Q('Recreated from photos + firmware RE. Unconnected pins = NOT TRACED, not "no connection".')]],
               ['lib_symbols'] + list(self.libs.values())] + self.items + [['embedded_fonts', 'no']]
        open(os.path.join(PRJ, self.fname), 'w').write(dump(doc) + '\n')

ROOT_UUID = U('root')

# ---------------------------------------------------------------- footprints
FP = dict(qfp64='Package_QFP:LQFP-64_10x10mm_P0.5mm', qfp48='Package_QFP:LQFP-48_7x7mm_P0.5mm',
          smdip8='Package_DIP:SMDIP-8_W9.53mm', so16w='Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm',
          so8='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', so14='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
          so20w='Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm', tssop20='Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',
          hc49='Crystal:Crystal_SMD_HC49-SD', idc50='Connector_IDC:IDC-Header_2x25_P2.54mm_Latch_Vertical',
          idc26='Connector_IDC:IDC-Header_2x13_P2.54mm_Latch_Vertical',
          idc16='Connector_IDC:IDC-Header_2x08_P2.54mm_Latch_Vertical',
          idc8='Connector_IDC:IDC-Header_2x04_P2.54mm_Vertical', idc10='Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical')

def M(marking, conf, note=''):
    d = {'Marking': marking, 'Confidence': conf}
    if note:
        d['Note'] = note
    return d

sheets = []

# ================================================================ 1. ARM (U31) sheet
s = Sheet('ARM', 'arm.kicad_sch', 'A3', 'Main ARM U31 STM32F105RCT6, EEPROM U32, RTC')
sheets.append(s)
s.place('U31', 'MCU_ST_STM32F1', 'STM32F105RCTx', 120, 150, 'STM32F105RCT6',
        fields=M('ARM STM32F105 RCT6 GQ23R 93 CHN GQ 116', 'high (SWD IDCODE 0x10016418)'))
s.place('U32', 'ctrl_board', 'AT24C08B-SSH', 260, 70, 'AT24C08B',
        fields=M('ATMLH222 08B 1 2U4308A', 'high (dumped)'))
s.place('XL1', 'Device', 'Crystal', 40, 60, '8.000MHz', footprint=FP['hc49'], fields=M('SJK 8.000', 'high'))
s.place('XL2', 'Device', 'Crystal', 40, 85, '32.768kHz', footprint='', fields=M('EATJ (small SMD)', 'medium: frequency inferred (RTC used by fw)'))
s.place('C90', 'Device', 'C_Polarized', 40, 115, '1F 5.5V supercap', footprint='',
        fields=M('silk 5.5V 1.0F; X drawn on it in photo', 'medium: VBAT backup inferred'))
s.place('BUZ1', 'Device', 'Buzzer', 260, 120, 'Buzzer', footprint='', fields=M('', 'high (part); drive not traced'))
s.place('CN4', 'Connector_Generic', 'Conn_01x11', 330, 60, 'CN4 11-pin', footprint='', fields=M('white wire-to-board, next to U31', 'function unknown'))
s.place('CN5', 'Connector_Generic', 'Conn_01x02', 330, 120, 'CN5 2-pin', footprint='', fields=M('', 'function unknown'))
s.place('CN6', 'Connector_Generic', 'Conn_02x04_Odd_Even', 330, 160, 'CN6 2x4', footprint=FP['idc8'],
        fields=M('shrouded 2x4 next to U31/U32', 'unknown; candidate for the U31 SWD plug ("J1" in bench notes)'))
pw = [(r'VDD.*|VDDA', '+3.3V'), (r'VSS.*|VSSA', 'GND'), (r'VBAT', 'VBAT_RTC')]
s.power_by_name('U31', pw)
for num, nm, lab in [('5', 'PD0', 'ARM_HSE_IN'), ('6', 'PD1', 'ARM_HSE_OUT'), ('3', 'PC14', 'ARM_LSE_IN'), ('4', 'PC15', 'ARM_LSE_OUT'),
                     ('58', 'PB6', 'EE_SCL'), ('59', 'PB7', 'EE_SDA'),
                     ('42', 'PA9', 'ARM_USART1_TX'), ('43', 'PA10', 'ARM_USART1_RX'), ('20', 'PA4', 'ARM_USART1_DE'),
                     ('16', 'PA2', 'ARM_USART2_TX'), ('17', 'PA3', 'ARM_USART2_RX'),
                     ('29', 'PB10', 'ARM_USART3_TX'), ('30', 'PB11', 'ARM_USART3_RX'),
                     ('51', 'PC10', 'ARM_UART4_TX_DSP'), ('52', 'PC11', 'ARM_UART4_RX_DSP'),
                     ('44', 'PA11', 'USB_DM'), ('45', 'PA12', 'USB_DP'),
                     ('46', 'PA13', 'ARM_SWDIO'), ('49', 'PA14', 'ARM_SWCLK'), ('7', 'NRST', 'ARM_NRST'), ('60', 'BOOT0', 'ARM_BOOT0')]:
    s.net('U31', num, lab, expect=nm)
s.net('XL1', '1', 'ARM_HSE_IN'); s.net('XL1', '2', 'ARM_HSE_OUT')
s.net('XL2', '1', 'ARM_LSE_IN'); s.net('XL2', '2', 'ARM_LSE_OUT')
s.net('C90', '1', 'VBAT_RTC'); s.net('C90', '2', 'GND')
s.net('U32', '6', 'EE_SCL', expect='SCL'); s.net('U32', '5', 'EE_SDA', expect='SDA')
s.net('U32', '8', '+3.3V', expect='V'); s.net('U32', '4', 'GND', expect='GND'); s.net('U32', '3', '+3.3V', expect='A2')
s.nc('U32', '1'); s.nc('U32', '2')
s.text('Sources:  (F) = firmware RE   (I) = inferred from part function / placement\n'
       'EE_SCL/EE_SDA = PB6/PB7 bit-banged I2C, 4 blocks at 0x54-0x57 so A2 is high (F). WP (pin 7) not traced.\n'
       'USART1 PA9/PA10 + DE on PA4, USART2 PA2/PA3, USART3 PB10/PB11, UART4 PC10/PC11, all 9600 (F, fw 922 and 318).\n'
       'UART4 = DSP link (F, Gen3 fw 318 sends settings frames to the DSP on UART4; assumed same on this board).\n'
       'Which of USART1-3 goes to the comms board / BMS RS-485 / meter RS-485 is NOT known (needs continuity).\n'
       'USB_DM/USB_DP to U47 ADuM3160 (I: only USB pins on F105, comms MCU talks USB EP3 to this board).\n'
       'XL1 8 MHz HSE, XL2 32.768 kHz LSE, C90 1 F supercap on VBAT (I: placement + RTC scheduler in fw); a series diode/R is likely.\n'
       'Rails: +3.3V/GND assumed shared with the DSP (U30). Other U31 pins: not traced.', 20, 230)

# ================================================================ 2. DSP (U30) sheet
s = Sheet('DSP', 'dsp.kicad_sch', 'A2', 'DSP U30 TMS320F28069PZT, PWM buffers, power-board connectors')
sheets.append(s)
s.place('U30', 'ctrl_board', 'TMS320F28069PZT', 150, 170, 'TMS320F28069PZT',
        fields=M('TMS 320F28069PZT 980 G4A-15CC83W G4', 'high'))
s.place('XL3', 'Device', 'Crystal', 40, 60, 'XL3 (freq not read)', footprint=FP['hc49'], fields=M('unreadable in photo', 'high (part)'))
s.place('CN7', 'Connector_Generic', 'Conn_02x04_Odd_Even', 40, 110, 'CN7 2x4', footprint=FP['idc8'],
        fields=M('shrouded 2x4 next to U30', 'unknown; candidate DSP JTAG (not a TI 14-pin header)'))
for i, (r, nm) in enumerate([('U16', '74HCT240'), ('U23', '74HCT240'), ('U13', '74HCT244')]):
    s.place(r, '74xx', nm, 290 + 70 * i, 60, 'SN' + nm, footprint=FP['so20w'],
            fields=M({'U16': 'TI 97CD51K HCT240 G4', 'U23': 'TI 97CD51K HCT240 G4', 'U13': 'TI 12CCGSK HCT244 G4'}[r], 'high'))
for i, r in enumerate(['U24', 'U25']):
    s.place(r, '74xx', '74HC245', 290 + 70 * i, 150, 'x245A (TI, marked LJ245A)', footprint=FP['tssop20'],
            fields=M('TI LJ245A 9CK G4 C88E', 'medium: octal 245 transceiver, logic family not decoded'))
s.place('CN1', 'Connector_Generic', 'Conn_02x25_Odd_Even', 300, 280, 'CN1 50-pin', footprint=FP['idc50'],
        fields=M('latched box header, board edge', 'to power board (inferred)'))
s.place('CN2', 'Connector_Generic', 'Conn_02x13_Odd_Even', 400, 280, 'CN2 26-pin', footprint=FP['idc26'],
        fields=M('latched box header "26P", board edge', 'to power board / sensing (inferred)'))
s.power_by_name('U30', [(r'VDDIO|VDDA|VDD3VFL', '+3.3V'), (r'VDD', '+1.8V_DSP'), (r'VSS|VSSA|VREFLO', 'GND')])
for num, nm, lab in [('60', 'X1', 'DSP_X1'), ('59', 'X2', 'DSP_X2'), ('12', 'TRST', 'DSP_TRST'), ('67', 'TCK', 'DSP_TCK'),
                     ('72', 'TMS', 'DSP_TMS'), ('71', 'TDI', 'DSP_TDI'), ('70', 'TDO', 'DSP_TDO'), ('11', 'XRS', 'DSP_XRS')]:
    s.net('U30', num, lab, expect=nm)
s.net('XL3', '1', 'DSP_X1'); s.net('XL3', '2', 'DSP_X2')
s.text('U30 power: VDDIO/VDDA/VDD3VFL = +3.3V, VSS/VSSA/VREFLO = GND (I). VDD = 1.8 V core; whether it comes from the\n'
       'internal VREG (VREGENZ low) or an external LDO is not traced. VREFHI, VREGENZ, TEST2 not traced.\n'
       'XL3 on X1/X2 (I: placement). JTAG pins labelled only; CN7 is the likely JTAG header but needs a continuity check.\n'
       'The ARM <-> DSP link is U31 UART4 (F); the DSP SCI pins it lands on are not known (SCIA candidates: GPIO28/29).\n'
       'U16/U23 HCT240 + U13 HCT244 sit between U30 and CN1 (I: placement) -> PWM / gate-enable buffering to the power board.\n'
       'U24/U25 245 transceivers: probably 3.3 V <-> 5 V level shifting; not traced.', 20, 330)

# ================================================================ 3. Analog front end
s = Sheet('AFE', 'afe.kicad_sch', 'A2', 'Analog front end: quad op-amps, LM239 comparators, CMOS OR/AND fault logic')
sheets.append(s)
opamps = ['U1', 'U2', 'U3', 'U4', 'U6', 'U7', 'U8', 'U10', 'U11', 'U15', 'U27']
row = 0
for i, r in enumerate(opamps):
    x0, y0 = 30 + (i % 2) * 280, 40 + (i // 2) * 36
    for u in range(1, 6):
        s.place(r, 'Amplifier_Operational', 'TL074', x0 + (u - 1) * 50, y0, 'TL074 (ST "074I")', unit=u, footprint=FP['so14'],
                fields=M('ST D74I/074I MZ87118', 'medium: read as TL074I, ST'))
y0 = 40 + 6 * 36
for i, r in enumerate(['U5', 'U9', 'U12', 'U14']):
    x0, yy = 30 + (i % 2) * 280, y0 + (i // 2) * 36
    for u in range(1, 6):
        s.place(r, 'Comparator', 'LM339', x0 + (u - 1) * 50, yy, 'LM239', unit=u, footprint=FP['so14'],
                fields=M('TI 16P29SA03 LM239', 'high'))
y0 += 2 * 36
for i, (r, nm, val, mk) in enumerate([('U17', '4071', 'MC14071B', 'ON 14071BG AK11K49'), ('U21', '4081', 'MC14081B', 'ON 14081BG AK15M29')]):
    for u in range(1, 6):
        s.place(r, '4xxx', nm, 30 + i * 280 + (u - 1) * 50, y0, val, unit=u, footprint=FP['so14'], fields=M(mk, 'high'))
s.text('Parts placed for the BOM only; no AFE nets are traced. By placement: CN1/CN2 sense lines -> op-amp conditioning ->\n'
       'U30 ADC inputs; LM239 window comparators -> MC14071B OR / MC14081B AND -> hardware trip (likely U30 TZn and the HCT240 enables).\n'
       'Op-amp rails not traced (the TL074 needs a split or >= 7 V supply; check before assuming +3.3V).', 20, 360)

# ================================================================ 4. Isolation barrier
s = Sheet('ISOLATION', 'isolation.kicad_sch', 'A3', 'Isolation barrier: 6N137 x11, ISO1050 x2, ADuM3160')
sheets.append(s)
for i in range(11):
    r = f'U{34 + i}'
    s.place(r, 'Isolator', '6N137', 30 + (i % 4) * 75, 40 + (i // 4) * 45, '6N137', footprint=FP['smdip8'],
            fields=M('T EL 6N137 031 (Everlight)', 'high (part); direction of each channel not traced'))
for i, r in enumerate(['U45', 'U46']):
    s.place(r, 'ctrl_board', 'ISO1050DW', 40 + i * 80, 200, 'ISO1050DW', footprint=FP['so16w'],
            fields=M('TI 95AKNST ISO1050 G4', 'high (part); which MCU drives it not traced'))
s.place('U47', 'Interface_USB', 'ADUM3160', 250, 200, 'ADuM3160BRWZ', fields=M('ADI ADUM3160 BRWZ #2120+ 5344968.1', 'high'))
for p in pins(s.libs['Interface_USB:ADUM3160']):
    if p[2] in ('UD-', 'UD+'):
        s.net('U47', p[1], {'UD-': 'USB_DM', 'UD+': 'USB_DP'}[p[2]])
for r in ['U45', 'U46']:
    for p in pins(s.libs['ctrl_board:ISO1050DW']):
        if p[2] == 'NC':
            s.nc(r, p[1])
s.text('Left/ARM side vs right/isolated side of the barrier is clear from the photos, but the direction and peer of each\n'
       '6N137 channel is not. Expected (I): the three RS-485 transceivers U49-U51 on the isolated side are driven through\n'
       'these optos from U31 USART1-3 (+DE), and U53 talks to U31 the same way.\n'
       'U45/U46 ISO1050: isolated CAN. U31 fw has no CAN driver (922 and 318); the DSP has eCAN-A (GPIO30/31) and U53 has\n'
       'bxCAN on PA11/PA12, so either could drive them. Not traced.\n'
       'U47 ADuM3160: upstream UD-/UD+ = U31 PA11/PA12 (I); downstream side goes to the comms-board connector (not traced).', 20, 245)

# ================================================================ 5. Isolated side
s = Sheet('ISOSIDE', 'isoside.kicad_sch', 'A3', 'Isolated side: U53 STM32F103C8T6, RS-485 x3, external connectors')
sheets.append(s)
s.place('U53', 'MCU_ST_STM32F1', 'STM32F103C8Tx', 110, 140, 'STM32F103C8T6',
        fields=M('ST STM32F103C8T6 GQ25N 93 CHN', 'high (SWD IDCODE 0x20036410)'))
s.place('XL4', 'Device', 'Crystal', 35, 60, '8.000MHz', footprint=FP['hc49'], fields=M('SJK 8.000', 'high'))
s.place('CN8', 'Connector_Generic', 'Conn_02x05_Odd_Even', 35, 110, 'CN8 2x5', footprint=FP['idc10'],
        fields=M('shrouded 2x5 next to U53', 'unknown; candidate U53 SWD'))
for i, r in enumerate(['U49', 'U50', 'U51']):
    s.place(r, 'Interface_UART', 'SN75176AD', 230 + i * 50, 60, 'SN65176BDR', footprint=FP['so8'],
            fields=M('TI 65176B 15M A5E0 G4', 'high'))
for u in range(1, 6):
    s.place('U52', 'Amplifier_Operational', 'TL074', 220 + (u - 1) * 40, 120, 'TL074 (ST "074I")', unit=u, footprint=FP['so14'],
            fields=M('ST D74I MZ87118', 'medium'))
s.place('CN9', 'Connector_Generic', 'Conn_01x02', 230, 170, 'CN9 2-pin', footprint='', fields=M('', 'unknown'))
s.place('CN10', 'Connector_Generic', 'Conn_01x02', 260, 170, 'CN10 2-pin', footprint='', fields=M('', 'unknown'))
s.place('CN11', 'Connector_Generic', 'Conn_02x08_Odd_Even', 300, 170, 'CN11 16-pin', footprint=FP['idc16'],
        fields=M('latched box header, right edge', 'unknown; likely comms board / external ports'))
s.place('CN12', 'Connector_Generic', 'Conn_01x08', 360, 170, 'CN12 8-pin', footprint='',
        fields=M('white wire-to-board, top right', 'unknown; likely external RS-485/CAN ports'))
s.power_by_name('U53', [(r'VDD.*|VDDA|VBAT', '+3.3V_ISO'), (r'VSS.*|VSSA', 'GND_ISO')])
for num, nm, lab in [('5', 'PD0', 'ISO_HSE_IN'), ('6', 'PD1', 'ISO_HSE_OUT'), ('34', 'PA13', 'ISO_SWDIO'),
                     ('37', 'PA14', 'ISO_SWCLK'), ('7', 'NRST', 'ISO_NRST'), ('44', 'BOOT0', 'ISO_BOOT0')]:
    s.net('U53', num, lab, expect=nm)
s.net('XL4', '1', 'ISO_HSE_IN'); s.net('XL4', '2', 'ISO_HSE_OUT')
s.text('U53 is on the isolated side of the barrier (bench notes, Part 5e): +3.3V_ISO / GND_ISO (I). VBAT assumed tied to VDD.\n'
       'XL4 8 MHz on PD0/PD1 (I: placement). SWD pins labelled only; CN8 is the candidate header.\n'
       'U49-U51 SN65176B RS-485: 3 ports, matching the three external 9600 buses (I). Termination/bias parts nearby\n'
       '(R252/R253 "1000" = 100R, "1200" = 120R near U47) not traced. U52 (quad op-amp) function unknown.', 20, 230)

# ================================================================ root sheet + power flags
root_items = []
y = 30
for i, sh in enumerate(sheets):
    x = 30 + (i % 3) * 90; y = 40 + (i // 3) * 60
    root_items.append(['sheet', ['at', x, y], ['size', 70, 35], ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'],
                       ['dnp', 'no'], ['fields_autoplaced', 'yes'], ['stroke', ['width', 0.1524], ['type', 'solid']],
                       ['fill', ['color', 0, 0, 0, 0.0]], ['uuid', Q(sh.symuuid)],
                       ['property', Q('Sheetname'), Q(sh.name), ['at', x, y - .7, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['justify', 'left', 'bottom']]],
                       ['property', Q('Sheetfile'), Q(sh.fname), ['at', x, y + 35.6, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['justify', 'left', 'top']]],
                       ['instances', ['project', Q(PROJECT), ['path', Q(f'/{ROOT_UUID}'), ['page', Q(str(i + 2))]]]]])
# PWR_FLAGs live on the root sheet so ERC knows each rail is driven somewhere off-sheet
root = Sheet('ROOT', PROJECT + '.kicad_sch', 'A4', 'CTRL V1.0(D) G00A.14S.B019 - overview')
root.symuuid = None
for i, rail in enumerate(['+3.3V', 'GND', '+1.8V_DSP', '+3.3V_ISO', 'GND_ISO', 'VBAT_RTC']):
    ref = f'#FLG0{i + 1}'
    sym = root.lib('power', 'PWR_FLAG')
    x, yy = snap(40 + i * 30), snap(170)
    root.items.append(['symbol', ['lib_id', Q('power:PWR_FLAG')], ['at', x, yy, 0], ['unit', 1], ['exclude_from_sim', 'no'],
                       ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', Q(U(ref))],
                       ['property', Q('Reference'), Q(ref), ['at', x, yy - 5, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]],
                       ['property', Q('Value'), Q('PWR_FLAG'), ['at', x, yy - 4, 0], ['effects', ['font', ['size', 1.27, 1.27]]]],
                       ['property', Q('Footprint'), Q(''), ['at', x, yy, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]],
                       ['property', Q('Datasheet'), Q(''), ['at', x, yy, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]],
                       ['property', Q('Description'), Q(''), ['at', x, yy, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]],
                       ['instances', ['project', Q(PROJECT), ['path', Q(f'/{ROOT_UUID}'), ['reference', Q(ref)], ['unit', 1]]]]])
    root.placed[(ref, 1)] = (sym, x, yy)
    root.items.append(['wire', ['pts', ['xy', x, yy], ['xy', x, yy + G]], ['stroke', ['width', 0], ['type', 'default']], ['uuid', Q(U())]])
    root.items.append(['global_label', Q(rail), ['shape', 'input'], ['at', x, yy + G, 270], ['fields_autoplaced', 'yes'],
                       ['effects', ['font', ['size', 1.27, 1.27]], ['justify', 'right']], ['uuid', Q(U())],
                       ['property', Q('Intersheetrefs'), Q('${INTERSHEET_REFS}'), ['at', x, yy, 0], ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]]])
root.text('GivEnergy Gen2 hybrid control board CTRL V1.0(D) G00A.14S.B019 (board S/N QX21124901700006), recreated from photos.\n'
          'Only nets established by firmware RE or strongly inferred are drawn; every other pin is untraced, NOT "no connection".\n'
          'See README.md and BOM.csv in this folder for markings, confidence and the parts not placed (regulators, passives).', 20, 15, 1.5)
root.items[0:0] = root_items
root.uuid = ROOT_UUID
for sh in sheets:
    sh.write()
doc = ['kicad_sch', ['version', 20250114], ['generator', Q('gen_sch.py')], ['generator_version', Q('9.0')], ['uuid', Q(ROOT_UUID)],
       ['paper', Q('A4')], ['title_block', ['title', Q(root.title)]], ['lib_symbols'] + list(root.libs.values())] + root.items + \
      [['sheet_instances', ['path', Q('/'), ['page', Q('1')]]], ['embedded_fonts', 'no']]
open(os.path.join(PRJ, root.fname), 'w').write(dump(doc) + '\n')
print('wrote', PRJ)
