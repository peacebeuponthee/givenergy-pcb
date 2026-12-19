# Generates ctrl_board.kicad_sym (usage: gen_ctrl_sym.py OUT.kicad_sym):
# ISO1050DW added for the CTRL board recreation.
# TMS320F28069PZT (pin map from TI SPRS698J Figure 6-2, 100-pin PZ) and AT24C08B-SSH.
import re,sys
P={1:'GPIO42/EPWM8A/TZ1/COMP1OUT',2:'GPIO23/EQEP1I/MFSXA/SCIRXDB',3:'VDD',4:'VSS',5:'VDDIO',
6:'GPIO20/EQEP1A/MDXA/COMP1OUT',7:'GPIO21/EQEP1B/MDRA/COMP2OUT',8:'GPIO43/EPWM8B/TZ2/COMP2OUT',9:'GPIO4/EPWM3A',
10:'GPIO5/EPWM3B/SPISIMOA/ECAP1',11:'XRS',12:'TRST',13:'VDDIO',14:'VDD',15:'VSS',16:'ADCINA7',17:'ADCINA6/COMP3A/AIO6',
18:'ADCINA5',19:'ADCINA4/COMP2A/AIO4',20:'ADCINA3',21:'ADCINA2/COMP1A/AIO2',22:'ADCINA1',23:'ADCINA0',24:'VREFHI',25:'VDDA',
26:'VSSA',27:'VREFLO',28:'ADCINB0',29:'ADCINB1',30:'ADCINB2/COMP1B/AIO10',31:'ADCINB3',32:'ADCINB4/COMP2B/AIO12',33:'ADCINB5',
34:'ADCINB6/COMP3B/AIO14',35:'ADCINB7',36:'VSS',37:'VDD',38:'VDDIO',39:'GPIO25/ECAP2/EQEP2B/SPISOMIB',40:'GPIO31/CANTXA/EQEP2S/EPWM8A',
41:'GPIO30/CANRXA/EQEP2I/EPWM7A',42:'GPIO50/EQEP1A/MDXA/TZ1',43:'GPIO29/SCITXDA/SCLA/TZ3',44:'GPIO12/TZ1/SCITXDA/SPISIMOB',45:'TEST2',
46:'VDD3VFL',47:'VSS',48:'GPIO51/EQEP1B/MDRA/TZ2',49:'GPIO9/EPWM5B/SCITXDB/ECAP3',50:'GPIO28/SCIRXDA/SDAA/TZ2',
51:'GPIO18/SPICLKA/SCITXDB/XCLKOUT',52:'GPIO17/SPISOMIA/TZ3',53:'GPIO52/EQEP1S/MCLKXA/TZ3',54:'GPIO8/EPWM5A/ADCSOCAO',55:'GPIO16/SPISIMOA/TZ2',
56:'GPIO44/MFSRA/SCIRXDB/EPWM7B',57:'GPIO7/EPWM4B/SCIRXDA/ECAP2',58:'GPIO6/EPWM4A/EPWMSYNCI/EPWMSYNCO',59:'X2',60:'X1',61:'VDDIO',62:'VSS',63:'VDD',
64:'GPIO19/XCLKIN/SPISTEA/SCIRXDB/ECAP1',65:'GPIO53/EQEP1I/MFSXA',66:'GPIO39',67:'GPIO38/XCLKIN/TCK',68:'GPIO34/COMP2OUT/COMP3OUT',
69:'GPIO54/SPISIMOA/EQEP2A/HRCAP1',70:'GPIO37/TDO',71:'GPIO35/TDI',72:'GPIO36/TMS',73:'GPIO11/EPWM6B/SCIRXDB/ECAP1',74:'GPIO10/EPWM6A/ADCSOCBO',
75:'GPIO55/SPISOMIA/EQEP2B/HRCAP2',76:'GPIO41/EPWM7B/SCIRXDB',77:'GPIO27/HRCAP2/EQEP2S/SPISTEB/USB0DM',78:'GPIO26/ECAP3/EQEP2I/SPICLKB/USB0DP',
79:'VDDIO',80:'VSS',81:'VDD',82:'GPIO40/EPWM7A/SCITXDB',83:'GPIO3/EPWM2B/SPISOMIA/COMP2OUT',84:'GPIO2/EPWM2A',85:'GPIO56/SPICLKA/EQEP2I/HRCAP3',
86:'GPIO1/EPWM1B/COMP1OUT',87:'GPIO0/EPWM1A',88:'GPIO15/ECAP2/SCIRXDB/SPISTEB',89:'GPIO57/SPISTEA/EQEP2S/HRCAP4',90:'VREGENZ',91:'VDD',
92:'VSS',93:'VDDIO',94:'GPIO58/MCLKRA/SCITXDB/EPWM7A',95:'GPIO13/TZ2/SPISOMIB',96:'GPIO14/TZ3/SCITXDB/SPICLKB',97:'GPIO24/ECAP1/EQEP2A/SPISIMOB',
98:'GPIO22/EQEP1S/MCLKXA/SCITXDB',99:'GPIO32/SDAA/EPWMSYNCI/ADCSOCAO',100:'GPIO33/SCLA/EPWMSYNCO/ADCSOCBO'}
assert sorted(P)==list(range(1,101))
g=lambda n:int(re.match(r'GPIO(\d+)',n).group(1))
gpio=sorted([k for k,v in P.items() if v.startswith('GPIO')],key=lambda k:g(P[k]))
assert len(gpio)==54 and len({g(P[k]) for k in gpio})==54
def typ(n):
    if n.startswith('GPIO'): return 'bidirectional'
    if n in('VDD','VDDIO','VSS','VDDA','VSSA','VDD3VFL'): return 'power_in'
    return {'XRS':'open_collector','X2':'output','TEST2':'passive','VREFHI':'input','VREFLO':'input'}.get(n,'input')
def pin(t,x,y,rot,name,num,hide=False):
    return (f'\t\t\t(pin {t} line\n\t\t\t\t(at {x:.2f} {y:.2f} {rot})\n\t\t\t\t(length 5.08)\n'+('\t\t\t\t(hide yes)\n' if hide else '')+
            f'\t\t\t\t(name "{name}"\n\t\t\t\t\t(effects (font (size 1.27 1.27)))\n\t\t\t\t)\n'
            f'\t\t\t\t(number "{num}"\n\t\t\t\t\t(effects (font (size 1.27 1.27)))\n\t\t\t\t)\n\t\t\t)\n')
def prop(k,v,x,y,hide=True,justify=None):
    return (f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x:.2f} {y:.2f} 0)\n'+('\t\t\t(hide yes)\n' if hide else '')+
            '\t\t\t(effects (font (size 1.27 1.27))'+(f' (justify {justify})' if justify else '')+')\n\t\t)\n')
W=38.1  # half width
pitch=2.54
right_y0=(len(gpio)-1)*pitch/2
pins=[]
for i,k in enumerate(gpio): pins.append(pin('bidirectional',W+5.08,right_y0-i*pitch,180,P[k],k))
# left side: groups in order, stacked power pins
left=[['VDD'],['VDDIO'],['VDD3VFL'],['VDDA'],['VREFHI'],None,['XRS'],['TRST'],['VREGENZ'],['X1'],['X2'],['TEST2'],None]+[[P[k]] for k in list(range(16,24))+list(range(28,36))]+[None,['VREFLO'],['VSSA'],['VSS']]
ly=right_y0
for grp in left:
    if grp is None: ly-=pitch; continue
    nums=[k for k,v in P.items() if v==grp[0]]
    for j,k in enumerate(sorted(nums)):
        t=typ(grp[0])
        if j>0: t='passive' if t=='power_in' else t
        pins.append(pin(t,-W-5.08,ly,0,grp[0],k,hide=j>0))
    ly-=pitch
assert ly>-right_y0-pitch, ly
cnt=sum(1 for p in pins); assert cnt==100,cnt
top=right_y0+pitch; bot=-right_y0-pitch
F=('\t(symbol "TMS320F28069PZT"\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
 +prop('Reference','U',-W,top+1.27,False,'left')+prop('Value','TMS320F28069PZT',W,top+1.27,False,'right')
 +prop('Footprint','Package_QFP:LQFP-100_14x14mm_P0.5mm',0,0)+prop('Datasheet','https://www.ti.com/lit/ds/symlink/tms320f28069.pdf',0,0)
 +prop('Description','TI C2000 Piccolo real-time MCU, 90 MHz C28x + CLA, 256 KB flash, 100 KB RAM, LQFP-100 (PZ); pinout per SPRS698J Fig. 6-2',0,0)
 +prop('ki_keywords','C2000 Piccolo DSP F2806x TMS320',0,0)+prop('ki_fp_filters','LQFP*14x14mm*P0.5mm*',0,0)
 +f'\t\t(symbol "TMS320F28069PZT_0_1"\n\t\t\t(rectangle\n\t\t\t\t(start {-W:.2f} {top:.2f})\n\t\t\t\t(end {W:.2f} {bot:.2f})\n\t\t\t\t(stroke (width 0.254) (type default))\n\t\t\t\t(fill (type background))\n\t\t\t)\n\t\t)\n'
 +'\t\t(symbol "TMS320F28069PZT_1_1"\n'+''.join(pins)+'\t\t)\n\t\t(embedded_fonts no)\n\t)\n')
# AT24C08B from the stock AT24CS08-SSHM (same SOIC-8 pinout: 1 NC, 2 NC, 3 A2, 4 GND, 5 SDA, 6 SCL, 7 WP, 8 VCC)
src=open('/home/server/tools/kicad-10.0.8/AppDir/share/kicad/symbols/Memory_EEPROM.kicad_symdir/AT24CS08-SSHM.kicad_sym').read()
body=src[src.index('\t(symbol "AT24CS08-SSHM"'):src.rindex(')')]
body=body.replace('AT24CS08-SSHM','AT24C08B-SSH')
body=re.sub(r'\(property "Datasheet" "[^"]*"','(property "Datasheet" "https://www.microchip.com/en-us/product/AT24C08C"',body)
body=re.sub(r'\(property "Description" "[^"]*"','(property "Description" "I2C Serial EEPROM, 8Kb (1024x8), 4x256-byte blocks at 0x54-0x57 when A2 high, SO8 (Atmel AT24C08B, marked 08B; obsolete, successor AT24C08C)"',body)

# ISO1050DW: TI isolated CAN transceiver, SOIC-16 wide. Pinout from TI SLLS983 Table 5-1 (DW column).
ISO={1:'VCC1',2:'GND1',3:'RXD',4:'NC',5:'NC',6:'TXD',7:'GND1',8:'GND1',9:'GND2',10:'GND2',11:'NC',12:'CANL',13:'CANH',14:'NC',15:'GND2',16:'VCC2'}
IT={'VCC1':'power_in','VCC2':'power_in','GND1':'power_in','GND2':'power_in','RXD':'output','TXD':'input','CANL':'bidirectional','CANH':'bidirectional','NC':'no_connect'}
L=[('VCC1',[1]),('TXD',[6]),('RXD',[3]),None,('GND1',[2,7,8]),None,('NC',[4]),('NC',[5])]
R=[('VCC2',[16]),('CANH',[13]),('CANL',[12]),None,('GND2',[9,10,15]),None,('NC',[11]),('NC',[14])]
ip=[]
for side,x,rot in ((L,-15.24,0),(R,15.24,180)):
    y=8.89
    for g in side:
        if g is None: y-=2.54; continue
        nm,nums=g
        for j,k in enumerate(nums):
            t=IT[nm]
            if j>0 and t=='power_in': t='passive'
            ip.append(pin(t,x,y,rot,nm,k,hide=j>0))
        y-=2.54
assert len(ip)==16
ISOF=('\t(symbol "ISO1050DW"\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
 +prop('Reference','U',-10.16,11.43,False,'left')+prop('Value','ISO1050DW',10.16,11.43,False,'right')
 +prop('Footprint','Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm',0,0)+prop('Datasheet','https://www.ti.com/lit/ds/symlink/iso1050.pdf',0,0)
 +prop('Description','Isolated 5 V CAN transceiver, 5 kVrms, SOIC-16 wide (DW); pinout per TI SLLS983 Table 5-1',0,0)
 +prop('ki_keywords','CAN isolated transceiver ISO1050',0,0)+prop('ki_fp_filters','SOIC*7.5x10.3mm*P1.27mm*',0,0)
 +'\t\t(symbol "ISO1050DW_0_1"\n\t\t\t(rectangle\n\t\t\t\t(start -10.16 10.16)\n\t\t\t\t(end 10.16 -12.7)\n\t\t\t\t(stroke (width 0.254) (type default))\n\t\t\t\t(fill (type background))\n\t\t\t)\n'
 +'\t\t\t(polyline\n\t\t\t\t(pts (xy 0 10.16) (xy 0 -12.7))\n\t\t\t\t(stroke (width 0) (type dash))\n\t\t\t\t(fill (type none))\n\t\t\t)\n\t\t)\n'
 +'\t\t(symbol "ISO1050DW_1_1"\n'+''.join(ip)+'\t\t)\n\t\t(embedded_fonts no)\n\t)\n')
out='(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n'+F+ISOF+body.rstrip()+'\n)\n'
open(sys.argv[1],'w').write(out)
