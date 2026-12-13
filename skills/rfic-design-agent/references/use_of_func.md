# Cadence working-copy function reference

Inside the virtual machine, call RFIC.py through run.py, edit json/deploy.json, and fill in RFIC-GPT_Wizard's layertrans.csv. See [first_run.md](first_run.md) for deployment and [optimization.md](optimization.md) for circuit adjustment strategies.

## 1 Fill in deploy.json

After connecting over SSH, inform the user and obtain permission before scanning the virtual-machine disk for configuration information. Follow deploy.example.json.

```json
{
  "virtuoso_dir": "Virtuoso launch directory containing .cdsinit and cds.lib",
  "model_path": "Path to the selected technology model file, such as toplevel.scs",
  "setup_file_path": "Path to RFIC-GPT_Wizard layertrans.csv",
  "simulation_path": "Directory for Virtuoso ADE simulation results",
  "emx_work_addr": "Directory for EMX simulation results",
  "proc_file_addr": "Path to the selected technology proc file",
  "emx_addr": "Path to the EMX executable",
  "tech": "Registered Virtuoso technology library, such as tsmcN65 or tsmcN40",
  "mos_name": "PA NMOS model name, such as nch_lvt",
  "lib_name": "Working library: rfic_codex_<technology>, for example rfic_codex_tsmcN65",
  "project_name": "rfic_codex_project",
  "model_type": "ADE model section; inspect the technology model, for example tt.lib",
  "show_gui": false,
  "gui_display": ":0"
}
```

Configuration must be correct for the functions to work.

- Technology-dependent values may remain unfilled during initial setup; determine all other values.
- Incomplete configurations are drafts only. Copy deploy.example.json to json/deploy.json and complete actual values before importing RFIC.py, which reads required fields immediately. show_gui defaults to false in code if absent, but the Agent must still confirm the user's display choice before design; the default does not replace confirmation.
- Report paths that cannot be found.
- Complete technology-related fields before simulation.
- If the technology is unspecified, ask the user to select one and explain that a usable proc file is required.
- Save separate technology configurations if useful; copy the selected one to deploy.json for execution.
- The user must state whether windows should be visible when requesting design. If unspecified, ask before starting. show_gui=false uses script-owned Xvfb; true uses the real desktop. Use a JSON boolean, not a string.
- Keep show_gui unchanged throughout the same circuit's generation, EMX, complete PA validation, and all optimization. Do not close/reopen midway to switch modes. Choose again only for a new circuit.
- gui_display optionally selects the X display for show_gui=true. Default: environment DISPLAY, otherwise :0. Desktop access is required. show_gui=false allocates its own display, ignores gui_display, and needs no outer xvfb-run.
- The session automatically loads virtuoso_ui/emxinterface/emxskill/emxconfig.il under the installation root derived from emx_addr. Verify that this graphical EMX interface exists and deploy RFIC.py/RFIC.il as a matched pair.
- Optional lib_path, symbol_lib, and symbol_lib_path select the working-library path and symbol-library name/path. The working library defaults to virtuoso_dir/lib_name. The symbol library defaults to rfic_codex_symbol, preferring that directory inside the project, otherwise beneath virtuoso_dir.

Lowercase runtime/library names above are actual identifiers in the supplied assets and remain unchanged despite the skill's display-name change.

## 2 Fill in layertrans.csv

Once the technology library is selected, read its .layermap and update the layertrans.csv pointed to by setup_file_path.

| Physical layer | Read from layermap | CSV fields |
| --- | --- | --- |
| Top metal, for example AP | drawing stream number and datatype | M3_drawing_stream, M3_drawing_datatype |
| Second-highest metal, for example M8 | drawing stream number and datatype | M2_drawing_stream, M2_drawing_datatype |
| Third-highest metal, for example M7 | drawing stream number and datatype | M1_drawing_stream, M1_drawing_datatype |
| Via between M2 and M3 | Corresponding stream number and datatype | Corresponding VIA2 fields |
| Via between M1 and M2 | Corresponding stream number and datatype | Corresponding VIA1 fields |

Enter the actual technology metal names in M1_name, M2_name, and M3_name.

Each technology uses its own layertrans.csv. Create separate CSVs for multiple technologies and point setup_file_path to the selected one. Cross-check against the proc file; report conflicts between layermap and proc.

## 3 Run file and argument formats

Create run.py alongside RFIC.py, import RFIC, and define the required variables. The following is a run-file header example; fill empty strings before actual calls.

```python
import RFIC

cell_name = ""
transformer_in_name = ""
transformer_out_name = ""
R = ""
L = ""
PA_generation_code = ""
transformer_in_generation_code = ""
transformer_out_generation_code = ""
s4p_path_in = ""
s4p_path_out = ""
```

The Agent names cell_name. Use distinct names for different design tasks; keep names unchanged within one task.

Pass generate_schematic's value as an integer and other original function arguments as strings. Retain engineering scale suffixes in capacitor, inductor, and resistor strings; remove physical unit names.

Exceptions: load_pull_parametric_simulation() requires Python integers of at least 2 for both point counts; load_pull_simulation() accepts a Python boolean sweep_pin. No-argument shutdown functions need no string. All other original string conventions remain unchanged.

| Physical value | Argument string |
| --- | --- |
| 10 pF | "10p" |
| 1 nH | "1n" |
| 50 ohm | "50" |
| 1 kohm | "1k" |

p, n, and k are scale suffixes and must remain. Do not pass "10pF", "1nH", or "50ohm".

Only create/modify run.py to organize calls and parameters. Do not modify other scripts, including indirectly through run.py. Fill JSON configuration and layer-mapping CSV as described here.

## 4 Function interfaces

### 4.1 Working and symbol libraries

```python
create_lib()
register_symbolLib()
```

- create_lib() creates a working library bound to the technology specified in deploy.json. Call it for each newly used technology library; otherwise simulation cannot operate correctly.
- register_symbolLib() registers the symbol library; call only if not registered.

### 4.2 Import schematics and layouts

```python
generate_schematic(value, generation_code, transformer_name)
```

| value | Imported content | generation_code | transformer_name |
| --- | --- | --- | --- |
| 3 | Matching-network layout | Layout generation code | Layout name |
| 4 | Active schematic | Schematic generation code | Any string; unused in this branch |

This function uses Wizard forms to import. All operations use the same graphical session selected by deploy.json: invisible on the user's desktop for show_gui=false, visible for true. Virtuoso remains running after return.

### 4.3 EMX extraction

```python
start_emx(transformer_name, Freq_low, Freq_up)
```

transformer_name identifies the layout. Freq_low/Freq_up are the extraction frequency limits. The function returns the extracted s4p path.

Pass only the numeric GHz components as strings: for 3–150 GHz, use "3", "150", without G or GHz. Cover the frequencies actually used downstream. Current HB maxharms=5; check required harmonic coverage to avoid extrapolation above the extraction limit. Check both SP sweep and HB harmonics, not just the fundamental. Wider extraction is not automatically better; select and record the range appropriate to the actual analyses.

Call after every layout update, including first import.

The persistent Virtuoso session opens the layout and EMX form, submits extraction, and waits for actual completion. After success, it waits approximately 5 seconds before closing the corresponding EMX/layout windows; the Virtuoso process stays running.

### 4.4 Copy the core and generate the complete PA testbench

```python
copy_schematic(cell_name)
generate_testbench(cell_name)
```

copy_schematic() copies the initial Wizard schematic into the working library under cell_name.

generate_testbench() places the input/output matching networks needed for complete PA simulation into that schematic.

### 4.5 Complete PA simulation

```python
start_ADE_simulation(
    cell_name, generation_code, R, L,
    Cp_in, Cs_in, Cp_out, Cs_out,
    s4p_path_in, s4p_path_out
)
```

| Argument | Meaning |
| --- | --- |
| cell_name | Schematic name |
| generation_code | PA schematic generation code |
| R, L | AC-isolation resistor/inductor used to model taps; select for operating frequency |
| Cp_in, Cs_in | Input primary/secondary compensation capacitors; initially website values, then current candidate values |
| Cp_out, Cs_out | Output primary/secondary compensation capacitors; initially website values, then current candidate values |
| s4p_path_in, s4p_path_out | Input/output EMX paths returned by the corresponding start_emx() |

Report: output/RFIC_<cell_name>/RFIC_<cell_name>.txt under the project.

### 4.6 Input-impedance measurement

```python
measure_Zin(cell_name)
Zin_ADE_simulation(
    cell_name, generation_code, R, L, ZLoad_real, ZLoad_imag
)
```

measure_Zin() creates the input-impedance testbench.

Zin_ADE_simulation() measures input impedance with the currently selected external output load ZLoad. ZLoad_real/ZLoad_imag are its real/imaginary parts; other arguments follow complete PA simulation. See optimization.md for load selection.

Report: output/RFIC_<cell_name>/RFIC_<cell_name>_Zin.txt.

### 4.7 Load-pull

```python
load_pull(cell_name)
load_pull_simulation(
    cell_name, generation_code, R, L, pin,
    ZLoad_real, ZLoad_imag, Cp_in, Cs_in, s4p_path_in,
    sweep_pin=False
)
```

load_pull() creates the load-pull testbench.

| Argument | Meaning |
| --- | --- |
| ZLoad_real, ZLoad_imag | Real/imaginary parts of the trial load |
| s4p_path_in | Input network redesigned from measured impedance, then EMX-extracted |
| pin | Input power at the 1 dB compression point measured before load-pull in the complete PA simulation |
| Other arguments | Same meaning as complete PA simulation |

With default sweep_pin=False, each call produces one load point. Vary ZLoad across repeated calls for load-pull. Each row has seven columns: real part, imaginary part, Pout, Gain, Iq, Idd, DE. S11/S22 and Kf/B1f are absent; this report alone cannot establish stability.

Report: output/RFIC_<cell_name>/RFIC_<cell_name>_load_pull.txt. Single-point calls append rather than overwrite.

sweep_pin=False is ordinary fixed-Pin load-pull. It returns the report path and retains ADE for subsequent calls; use it for normal load-pull. sweep_pin=True is a separate diagnostic Pin sweep at fixed load, not a real/imaginary load sweep and not a substitute for compression-Pin load-pull. It uses -30–30 dBm, 2 dB increments, writes RFIC_<cell_name>_load_pull_pin.txt, closes the current ADE windows, and returns the report path.

### 4.8 Two-dimensional load parameter sweep

```python
load_pull_parametric_simulation(
    cell_name, generation_code, R, L, pin,
    ZLoad_real_min, ZLoad_real_max, ZLoad_real_points,
    ZLoad_imag_min, ZLoad_imag_max, ZLoad_imag_points,
    Cp_in, Cs_in, s4p_path_in
)
```

First call load_pull(cell_name) to create the testbench. Fix pin at the candidate's measured 1 dB compression input power; do not sweep Pin. ADE Parametric Analysis performs nested uniformly spaced real/imaginary sweeps with real_points×imag_points total points.

| Argument | Requirement |
| --- | --- |
| ZLoad_real_min, ZLoad_real_max | Finite values, 0 < min < max |
| ZLoad_imag_min, ZLoad_imag_max | Finite values, min < max; negative values allowed |
| ZLoad_real_points, ZLoad_imag_points | Python integers, at least 2 per axis; not strings or booleans |
| pin | Finite value, fixed input power |
| Other arguments | Same as single-point load_pull_simulation() |

For coarse/fine searches, change ranges/counts between calls without changing underlying scripts. More than 100 total points may trigger confirmation, which the script accepts automatically. The function overwrites output/RFIC_<cell_name>/RFIC_<cell_name>_load_pull_sweep.txt and returns that path. Each row has real part, imaginary part, Pout, Gain, Iq, Idd, DE. Preserve the previous batch before starting another. After completion, close the current ADE/schematic windows, not persistent Virtuoso.

### 4.9 Close the session

```python
close_virtuoso()
```

Call after completing or deliberately terminating the design. Wait for this project's Virtuoso to exit, then stop only script-owned Xvfb. Visible mode does not close the real desktop display service. Do not repeatedly close/restart after each function or iteration within one circuit.

## 5 Call sequence

| Task or trigger | Sequence |
| --- | --- |
| First use, symbol library not registered | register_symbolLib() |
| Switch to a previously unused technology | create_lib() |
| Import schematic/layout | generate_schematic() |
| First layout import or layout update | start_emx(), obtain a new s4p |
| Generate complete schematic | copy_schematic() |
| Complete PA simulation | generate_testbench() → start_ADE_simulation() |
| Measure input impedance | measure_Zin() → Zin_ADE_simulation() |
| Load-pull | load_pull() → repeated load_pull_simulation() |
| Coarse/fine two-dimensional load sweep | load_pull() → load_pull_parametric_simulation() |
| Design completed or terminated | close_virtuoso() |

## 6 Simulation data and execution limits

Run matching-layout EMX first, then build the complete PA circuit. Read raw data in the corresponding output directory, calculate metrics, report results, and determine compliance.

If EMX reports a label not near an edge, organize the required corrective operations through run.py to resolve the edge/label error. Do not change layout topology.

For band requirements, vary the frequency field in the generation code passed to functions and check different in-band frequencies; see optimization.md.

The current functions expose no Pin-point or step argument. Analyze compression with existing sweep data; do not densify by modifying underlying scripts or generated OCEAN. State accuracy/coverage limitations if data is insufficient.

Complete PA simulation uses ADE Parametric Analysis with Pin=-30–30 dBm, 2 dB increments, 31 points. Its text report has ten columns: Pin, Pout, Gain, Iq, Idd, DE, S11, S22, Kf, B1f. Stability and S-parameter metrics are also ADE outputs. Zin and ordinary load-pull use single-run ADE without automatically sweeping Pin.

## 7 Testbench state, overwrites, and failure recovery

- measure_Zin()/load_pull() modify the selected cell's testbench; they do not merely read the complete PA. Before complete PA validation, restore the core with copy_schematic(cell_name) and rebuild with generate_testbench(cell_name). Do not call complete PA simulation on a Zin/load-pull testbench and label it a complete-circuit result.
- start_ADE_simulation()/Zin_ADE_simulation() rewrite their reports. Preserve needed raw data with complete parameter associations before repeating.
- load_pull() initializes its report and may clear an existing file. Call once to establish each batch, not before every point; preserve old data before a new batch.
- load_pull_simulation() appends one point. Before resuming, check generation code, frequency, fixed Pin, capacitors, and input S4P version. Add only failed/incomplete points, without duplicates or mixed batches.
- start_emx() returns the S4P path on success and raises on failure/timeout. An old S4P may remain at that path. Check this run updated it, readability, frequency coverage, and ports—not mere existence.
- Return conventions: create_lib(), register_symbolLib(), generate_schematic(), copy_schematic(), generate_testbench(), measure_Zin(), load_pull() return 0 on success. start_ADE_simulation(), Zin_ADE_simulation(), close_virtuoso() return None. start_emx() and both load-pull simulation functions return result paths. Failures raise exceptions; do not universally require return value 0. Printed completion is insufficient: verify fresh reports, valid rows/columns, complete numbers, and matching parameters.
- In run.py, retry confirmed simulation failures a bounded number of times and only failed points, not valid ones. After repeated failures inspect processes, logs, testbench, and dependencies instead of retrying indefinitely. Website tasks remain serial; do not resubmit before checking the original order.
- Ensure the previous simulation has ended before retrying so the same cell, report, or shared generated script is not concurrently overwritten. Partial reports from interruption are not complete valid results.

## 8 Interpreting matching metrics

Confirm expression, unit, and frequency range before interpreting S11/S22. ymax(mag(spm('sp 1 1))) and ymax(mag(spm('sp 2 2))) give maximum linear magnitudes over the SP sweep, not directly dB values or necessarily in-band values.

Use 20×log10(|Sij|) for amplitude dB, not 10×log10(|Sij|). -10 dB corresponds to approximately 0.316 magnitude. Do not report an all-SP maximum as the user's in-band maximum. Check actual SP frequencies and sampling density; interpolation does not add original simulation points.

Kf/B1f in the complete PA report are ymin minima over the current fixed 1–80 GHz SP range, not only the working band. Text S11/S22 and Kf/B1f are rounded to two decimal places. Near strict Kf=1 or B1f=0 boundaries, use available raw results or state insufficient precision; rounded boundary values do not prove strict compliance.

Read the required frequency/band through existing functions and available raw data. Do not change restricted underlying/generated scripts for extra sweeps. State limitations when necessary. S11/S22 support matching diagnosis but do not alone decide between dimensions and networks; use the coupled active-parameter/matching workflow in optimization.md.

## 9 Persistent sessions and window management

The first business call starts Virtuoso, loads RFIC.il, and begins command polling. Later calls use the same session; Python waits for command completion, not process exit. Submit serially from one working copy: do not run multiple run.py processes or manually overwrite session state under pcell.

create_lib(), register_symbolLib(), and schematic/ADE calls through _submit_skill() start the session automatically. start_emx() uses the same mechanism but requires the properly installed graphical EMX interface. The internal mechanisms below explain behavior; run.py need not call private functions directly.

| Public call | Internal executor | Sweep/analysis |
| --- | --- | --- |
| start_ADE_simulation() | _run_ade_parametric() | Fixed 31-point Pin sweep |
| load_pull_parametric_simulation() | _run_ade_parametric() | Two-dimensional load grid, fixed Pin |
| load_pull_simulation(sweep_pin=True) | _run_ade_parametric() | Diagnostic Pin sweep, fixed load |
| load_pull_simulation(sweep_pin=False) | _run_ocean_visible() | One run, fixed Pin and load |
| Zin_ADE_simulation() | _run_ocean_visible() | Single Zin measurement with configured SP frequency analysis |

_run_ade_parametric() is not a general public arbitrary-axis interface: setup, extraction, and report checks contain Pin/load-specific logic. Optimize capacitors, dimensions, and bias by changing one argument between calls through run.py. Every complete PA candidate still uses internal ADE Parametric Analysis for Pin. Do not invent arbitrary supported axes or claim each capacitor setting's OP1dB from a fixed-Pin capacitor sweep.

start_ADE_simulation() runs a Pin sweep; Zin_ADE_simulation() runs a single analysis. After success both retain result windows for approximately 5 seconds, then close that ADE, plots, and schematic, while Virtuoso remains. Ordinary load_pull_simulation() retains ADE; the two-dimensional function and sweep_pin=True diagnostic close their windows after completion. run.py need not replace business functions with direct calls to _run_ocean_visible(), _run_ade_parametric(), or _close_ade_windows().

Call close_virtuoso() only after the entire design completes or is deliberately terminated. If run.py contains the whole task, use finally for final shutdown. If a task spans multiple run.py executions, do not close after intermediate steps; close at the last step or termination:

```python
import RFIC

try:
    RFIC.create_lib()
    RFIC.register_symbolLib()
    # Execute this task's complete design, simulation, and optimization here.
finally:
    RFIC.close_virtuoso()
```

On errors, preserve logs, exceptions, and valid data. In virtual mode, windows retained for inspection are still on the virtual display—not the user's real desktop. Do not change show_gui for this reason within the same design. Shut down through the session function when ending the task; do not kill only the display while simulation/database writes continue. If close_virtuoso() times out or raises, inspect this project's processes and save/confirmation state, do not claim closure, and do not bulk-close unrelated users' processes.
