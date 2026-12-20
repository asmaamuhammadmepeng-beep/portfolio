# AH Coil

Desktop software for sizing cooling coils on the psychrometric chart. It works with chilled-water and DX coils, has design-city presets for Saudi Arabia, the Middle East and the USA, and exports PDF and Excel reports that include the psychrometric chart.

## Two modes

- **Size a coil from room loads**: the design workflow below.
- **Check a unit's rating (catalogue data)**: you enter the entering-air DB/WB, the airflow, the manufacturer's gross total and sensible capacities, the fan heat, the power input and the coil face area. AH Coil plots the coil process, calculates the leaving air, ADP, bypass factor, condensate, net capacity and EER, and checks that the published figures are psychrometrically consistent.

Built-in examples (Design inputs → Examples, or Settings):

| Example | Source | Result |
|---|---|---|
| LG AK-Q320LC00, 46 °C outdoor, 9,200 CFM, 80/67 °F entering | LG engineering data book, capacity table (266.4 MBH gross / 196.6 MBH sensible / 39.38 kW) | 22.20 TR gross, 21.42 TR net of 9.39 MBH fan heat; leaving 59.9/57.5 °F; ADP 54.9 °F; BF 0.20; EER 6.76; condensate 29 L/h (LG lists 30.1 L/h) |
| LG AK-Q320LC00, TÜV T3 test, 29/19 °C entering, 46 °C | TÜV Rheinland report KR232JQ4 001 (251,569 / 231,214 BTU/h, 37.2 kW) | 20.96 TR net; ADP 12.5 °C; BF 0.20; EER 6.76 |

The two LG data sets give the same ADP and bypass factor, which confirms the catalogue and the test describe the same coil. The saturated suction temperature in these examples (7 °C, 44.6 °F) is an assumption, because LG does not publish it. The example reports are in `examples/`.

## What it does

1. **Design states.** Pick a city, which fills in elevation and the outdoor design dry-bulb and wet-bulb, or enter a custom site. The air pressure and the chart are corrected for elevation.
2. **Process on the chart.** It plots the outdoor, room, return, mixed (on-coil), off-coil, reheat and supply points. It also draws the room SHR line and extends the coil line to the apparatus dew point (ADP). Hover over the chart to read any state.
3. **Coil load.** Total capacity is ṁ·Δh, split into sensible and latent, shown in kW or MBH and in tons. The 1.2·V·Δh and 4.5·CFM·Δh rules of thumb are shown alongside for comparison.
4. **Coil type.**
   - Chilled water: water flow in L/s or GPM, and the ADP compared with the entering water temperature.
   - DX: refrigerant, saturated suction and condensing temperatures, the ADP-to-suction approach (about 3 K minimum), and estimated compressor power and condenser heat rejection.
5. **Checks.**
   - coil SHR against room SHR (±0.05)
   - lowest practical ADP
   - bypass factor
   - off-coil RH, with automatic reheat when it's needed
   - face velocity (2.5 m/s, 500 fpm)
   - water ΔT, altitude and condenser approach
6. **Reports.**
   - PDF: headline figures, the chart, state points, inputs, selection data, load breakdown and checks.
   - Excel: Summary (with the chart), a full-size chart sheet, numeric state points, load breakdown with a native bar chart, and checks.

The city design values are approximate 0.4% conditions. Confirm them against ASHRAE climatic data or your local code (for example SBC 601) before final selection. The DX compressor figures are estimates: confirm coil and compressor performance with the manufacturer's selection software.

## Run from source

```
pip install -r requirements.txt
python -m ah_coil
```

## Build the Windows installer

You need Python 3.10 or newer and [Inno Setup 6](https://jrsoftware.org/isinfo.php). From this folder, run:

```
build_windows.bat
```

This produces `dist\installer\AH-Coil-Setup-1.0.0.exe`. The installer adds Start-menu and optional desktop shortcuts and an uninstaller, and it can install for one user without administrator rights.

GitHub Actions also builds the installer on every push that changes `ah-coil/`: see the workflow **AH Coil installer**, artifact `AH-Coil-Setup-windows`.

## Build on Linux

```
./build_linux.sh
```

This produces `dist/AH-Coil-linux-x64.tar.gz`.

## Tests

```
python -m pytest tests
```
