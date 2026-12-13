# First-run checks

Follow this document when using the skill on a computer for the first time or when the user requests environment setup. After basic deployment, configure the specific technology and function calls using [use_of_func.md](use_of_func.md).

## 1 Check Python on the host and virtual machine

Check the interpreter and pip separately on the Windows host and Linux virtual machine that will actually execute the tasks.

```text
python --version
python -m pip --version
```

On Linux, python3 is also acceptable, but package installation and script execution must use the same interpreter.

- On the host, verify that requests can be imported by the actual interpreter.
- RFIC.py on the virtual machine itself uses only the standard library. Check numpy and matplotlib when reading data or plotting.
- If packages are missing, run python -m pip install -r requirements.txt in the corresponding project directory. Recheck imports and run python -m pip check afterward.
- Prefer a writable virtual environment over changing system Python. Confirm network access and permissions before installing.
- Do not test the environment by directly importing project modules that trigger login or file-writing side effects.

## 2 Connect to the virtual machine

Ask the user to start the virtual machine, assist with SSH keys and SSH configuration, and connect over SSH. Perform virtual-machine environment checks after connecting.

## 3 Deploy the Cadence working copy

Find the actual working directory from which Virtuoso is launched: the directory containing .cdsinit and cds.lib. Copy the entire assets/rfic_codex_project package directly beneath that directory.

For example, if the launch directory is /home/example, deploy to /home/example/rfic_codex_project.

- Set virtuoso_dir to /home/example.
- Set project_name to rfic_codex_project.

Use the supplied deploy.example.json as the configuration template. The host and virtual machine use separate working copies. Existing lowercase filesystem and library identifiers such as rfic_codex_project and rfic_codex_symbol are retained for compatibility; they are not names of the agent or this skill.

## 4 Install RFIC-GPT_Wizard

Check whether Wizard is already installed on the virtual machine. Otherwise use the supplied RFIC-GPT_Wizard_v1.251126_CN.zip in rfic_codex_project.

1. Extract the installation archive inside Linux into the current directory, not on Windows, to avoid extraction errors.
2. Enter the extracted RFIC-GPT Wizard directory and run install.sh.
3. When prompted, enter the virtual machine's cds.lib and .cdsinit file paths in sequence.
4. Choose y at the final step to complete installation.

Keep the archive's actual filename, including _CN; translating these instructions does not provide an English Wizard binary or change its compatibility.

## 5 Collect and fill in configuration

Before scanning virtual-machine directories for the paths required by deploy.json, inform the user and obtain consent. See [use_of_func.md](use_of_func.md) for fields and layertrans.csv instructions.

Verify:

- cds.lib and initialization settings in virtuoso_dir.
- tech, mos_name, model_path, and model_type against the actual PDK, model file, and valid model section.
- lib_name identifies a separate design working library.
- setup_file_path points to the correct Wizard layer mapping.
- emx_addr, emx_work_addr, and proc_file_addr identify the tools, working directory, and process file for this environment.
- Replace example paths with actual environment paths.

At first setup, technology-dependent fields may remain unfilled if the user has not selected a technology library. Determine all other paths; report any that cannot be found. Complete technology fields before simulation.

Unfilled values are allowed only in a configuration draft. Copy deploy.example.json to json/deploy.json and provide actual values before use. RFIC.py reads required fields and creates runtime directories at import time; do not import it to test an incomplete configuration.

Separate configurations may be saved for different technologies, for example deploy.tsmcN65.json. Copy the selected configuration to deploy.json before executing that technology's task.

## 6 Check Cadence and the graphics session

In a terminal with the Cadence environment loaded, verify virtuoso, strmout, ocean, and EMX.

Both display modes require xdotool for Wizard and ADE confirmation dialogs. show_gui=false additionally requires Xvfb supporting -displayfd. These are Linux system tools, not pip or Python requirements.txt packages; install missing tools through the system package manager with the required permission.

Wizard, ADE, and graphical EMX need a usable graphics session. Before starting a design, confirm whether the user wants visible windows, set show_gui accordingly, and keep it unchanged throughout that circuit design. Ask before starting if unspecified. Do not temporarily change it or close and reopen the session to bypass this restriction during troubleshooting.

- show_gui=false: verify Xvfb and xdotool on Linux. RFIC.py allocates an independent virtual display and starts persistent Virtuoso; every window created by that process uses this display. No outer xvfb-run is needed, and SSH DISPLAY need not be forced to :0.
- show_gui=true: check the real desktop's X display and access permissions. gui_display may specify it, for example :0. If absent, use environment DISPLAY first, otherwise :0. This option neither creates a desktop nor bypasses X access controls.
- Both modes use graphical Virtuoso. false places the graphics environment on an invisible virtual display; it does not use -nograph. Verify virtuoso_ui/emxinterface/emxskill/emxconfig.il under the EMX installation root derived from emx_addr.
- Deploy RFIC.py and RFIC.il as a matched pair. RFIC.il contains command polling, status reporting, and window cleanup. Replacing only Python while retaining an old batch-mode RFIC.il leaves required session interfaces missing.
- emxconfig.il belongs to the user's local EMX installation, not this package. It loads resources such as emxform.ils in the same interface directory. Install the complete, version-matched graphical EMX interface; copying only that configuration file is insufficient. If the actual layout differs from the path derived from emx_addr, report the mismatch rather than copying vendor interfaces or editing scripts to bypass checks.
- First-run validation must check that consecutive calls reuse the same PID. Finally call close_virtuoso() and confirm that both that Virtuoso process and the script-owned Xvfb exit. Do not close the user's desktop display service or unrelated project sessions.

Adapt the environment only through existing configuration and run.py calls. Report incompatible paths rather than editing other program scripts.

## 7 Register the symbol library

Check whether rfic_codex_symbol is registered in Virtuoso. If not, call RFIC.py's register_symbolLib().

This library supplies the symbols required for circuit simulation; missing registration prevents correct schematic generation. See use_of_func.md for creating a new technology working library.

## Script modification boundary

Create or modify only run.py to call existing functions. Fill in param.json, deploy.json, and layertrans.csv for the task. Do not modify other program scripts.

## 8 Overseas website authentication

Use the overseas website working copy and https://rfic-gpt.com. Authenticate separately with its rfic_certify.py; do not copy domestic tokens or assume the two sites share an account or balance. Site-tagged token validation and the separate authentication entry point are described in [web_calculate.md](web_calculate.md). No paid design is submitted as part of an environment-only check.
