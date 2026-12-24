# giv-ctrl-gen2: GivEnergy Gen2 hybrid control board (recreation)

Board: **CTRL V1.0(D) G00A.14S.B019**, "BJ", label S/N QX21124901700006 (the G233 inverter's board).
Recreated from 12 photos (both sides) plus the firmware work in `giv-wifi-to-uart`
(Part 5d U31/U32, Part 5e U53, Part 5f the Gen3 V1.0(H) board).

## Files
The hand-drawn project (`giv-ctrl-gen2.kicad_pro`, sheets MAIN MCU / DSP / MONITOR MCU) is the real recreation.
Next to it:

| File | What |
|---|---|
| `BOM.csv` | Every part group seen: ref, marking, identified part, function, side of the isolation barrier, confidence |
| `block_diagram.svg` | All ICs, connectors and the two power supplies, placed roughly as on the PCB, with colour-coded interfaces (solid = confirmed, dashed = inferred) |
| `../ctrl_board.kicad_sym` | Symbols: TMS320F28069PZT, AT24C08B-SSH, ISO1050DW (SOIC-16W) |
| `gen/gen_block_diagram.py`, `gen/gen_ctrl_sym.py` | Generators for the block diagram and the symbol library |

## Known connections
Only these are established, from firmware RE or strong inference. The board appears to be 4-layer, so photo
tracing stops at the vias; everything else needs a continuity check.

| Net(s) | Pins | Source |
|---|---|---|
| EE_SCL / EE_SDA | U31 PB6/PB7 ↔ U32 SCL/SDA; U32 A2 = +3.3V | firmware (bit-banged I²C, blocks 0x54-0x57) |
| ARM_USART1_TX/RX/DE | U31 PA9/PA10, DE on PA4 | firmware (922) |
| ARM_USART2_TX/RX, ARM_USART3_TX/RX | U31 PA2/PA3, PB10/PB11 | firmware |
| ARM_UART4_TX/RX_DSP | U31 PC10/PC11 | firmware (318 sends DSP settings frames on UART4); DSP-side pins unknown |
| USB_DM / USB_DP | U31 PA11/PA12 ↔ U47 UD-/UD+ | inferred: only USB pins on the F105; the comms MCU talks USB to this board |
| ARM_HSE, ARM_LSE, ISO_HSE, DSP_X1/X2 | XL1, XL2, XL4, XL3 on the oscillator pins | inferred from placement |
| VBAT_RTC | U31 VBAT ↔ C90 1 F supercap | inferred (RTC scheduler in firmware); a series diode/resistor is likely |
| SWD / JTAG / reset / BOOT0 labels | U31, U53, U30 | fixed by silicon; which header carries them is not traced |
| +3.3V, GND, +1.8V_DSP | U30, U31, U32 supply pins | inferred (U30 and U31 share a domain) |
| +3.3V_ISO, GND_ISO | U53 supply pins (VBAT tied to VDD) | inferred from Part 5e (U53 sits across the barrier) |

## Board-level observations
- **Connectors (user, 2026-12-19):** CN1 → main power board (PV, battery, grid, EPS: power switches, big caps,
  relays, current sensors). CN2 → battery power board (high/low-side switch drives). CN11 ← comms board, all RJ45
  signals (5 ports, incl. meter and battery RS-485). CN12 ← comms board, USB (4 wires) + 3.3 V + GND + comms-MCU lines.
- **The isolation barrier** is the vertical row U34-U47 (11 optos, 2 ISO1050, ADuM3160). Left: U30/U31 and the
  analog front end. Right: U53, three RS-485 transceivers U49-U51, CN8-CN12, TX1's isolated supply.
- **Three RS-485 ports and two isolated CAN ports.** U31 has no CAN driver in firmware 922 or 318, so the
  ISO1050s are driven by U30 (eCAN-A on GPIO30/31) or U53 (bxCAN on PA11/PA12), or are unused on this build.
- **USB isolation (ADuM3160):** fits the comms-board MCU reaching U31 over USB.
- **RTC backup:** C90 is a 1 F 5.5 V supercap (someone drew an X on it).
- **Not located:** U18 and U20. U19, U22, U26, U28, U29, U33, U48, U54-U57 markings were not legible enough to identify.

## Next checks that would settle the open items (continuity, board unpowered)
1. Each SN65176B (U49-U51) R/D/DE pins → which 6N137 → which U31 USART. This settles the open UART-to-port mapping.
2. CN6 / CN8 pinouts → the SWD for U31 and U53. (CN7 = DSP JTAG is now drawn in the hand-drawn DSP sheet.)
3. U45/U46 TXD/RXD → U30 GPIO30/31 or U53 PA11/PA12.
4. CN12 pins: which ones are USB, 3.3 V, GND, and where the comms-MCU lines go (U53?).
5. XL3 frequency (read the can, or probe X2 with the board powered).
