# AH Coil

Desktop software for sizing cooling coils on the psychrometric chart. It works with chilled-water and DX coils, has design-city presets for Saudi Arabia, the Middle East and the USA, and exports PDF and Excel reports that include the psychrometric chart.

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
