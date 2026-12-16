# EDES301 Project #2 – Etch-a-Sketch PCB

A KiCad printed circuit board that carries a PocketBeagle and the hardware for an "Etch-a-Sketch" style drawing toy: an SPI TFT screen, two potentiometers (X and Y), two buttons, three color LEDs and a USB host port.

## Hardware

| Block | Part | Connection |
|---|---|---|
| Controller | PocketBeagle (mounted on the back of the board) | 3.3 V logic, 1.8 V analog reference, 5 V from VOUT |
| Display | Adafruit 2.8" TFT LCD (product 1770, ILI9341) | SPI + GPIO for D/C and RESET |
| Potentiometers (x2) | Through-hole pots | Analog inputs, powered from 1.8 V / AGND |
| Buttons (x2) | Reset the game, change color | GPIO with 1 kΩ pull-ups to 3.3 V |
| LEDs (x3) | Red, green, blue (0603) | GPIO through a current-limiting resistor |
| USB | USB-A host connector (Molex 67643) | USB1 pins of the PocketBeagle |

## Repository layout

```
project_02/
  README.md
  EDES301_project_02_schematic.pdf   schematic printout
  docs/        mechanical block diagram (.pptx), top and bottom board screenshots
  hardware/    KiCad project, schematic, layout, symbol library (.kicad_sym), footprint library (.pretty)
  mfg/         gerbers, drill files, position file, bill of materials
```

## Custom library parts

- `ADAFRUIT_TFT_2.8` symbol and footprint: built from Adafruit's open-source design files (`adafruit/2.8-TFT-Breakout-PCB`). The footprint is the 20-pin SPI header (JP2, pad 1 = GND) with the module outline on the silkscreen. Pin names match the silkscreen on Adafruit's board.
- USB-A connector: `USB_A_Molex_67643_Horizontal`, copied from the KiCad libraries into `project_02`.
- Other parts (PocketBeagle, potentiometer, button, LED, 0603 resistor, fiducial) come from the EDES301 class library, copied into `project_02`.

## Board specifications

- Size: 5.0 in x 4.0 in (within the 4 in x 5 in limit)
- Design rules: 10 mil trace / 10 mil space (signals), 15 mil trace / 15 mil space (power and ground), 12 mil drill / 24 mil vias
- Output: Gerber and Excellon drill files in `mfg/`

## Notes

- The PocketBeagle sits on the back of the board; the screen and controls are on the front.
- Touch-screen and microSD pins on the display header are left unconnected.
- Bill of materials and MacroFab quotes are in `mfg/` and were submitted with the assignment.
