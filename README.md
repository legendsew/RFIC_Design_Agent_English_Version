# RFIC Design Agent

Combine an Agent with RFIC-GPT and Cadence Virtuoso to turn natural-language specifications into circuit designs: obtain generation codes for the active core and matching networks, generate schematics and layouts in Virtuoso, verify them using EMX and Spectre, and iteratively optimize the design based on simulation results.

## Project Overview

### RFIC-GPT

Developed by Ranpu, [RFIC-GPT](https://rfic-gpt.com) is an intelligent generative design platform. Using specialized AI models and agents tailored to process characteristics, it generates passive networks and schematics/layouts for end-to-end RF and analog circuit blocks within seconds, targeting specified electrical performance and area constraints.

RFIC-GPT provides RF and high-speed analog IC designers with an efficient design tool. It is a pioneering AI design platform developed in China and is also positioned among international leaders. Its key strengths are helping designers converge quickly toward optimal design points, substantially reducing iterations, and simplifying and accelerating complex design workflows.

### RFIC-Agent

This project integrates RFIC-GPT with Cadence Virtuoso. It imports schematics and layouts based on RFIC-GPT results and autonomously optimizes circuit designs using actual simulation feedback.

With this Skill, users describe their requirements in natural language, and the Agent carries out the circuit simulation and optimization workflow.

The Skill currently supports schematic design for single-stage differential common-source PAs. Full PA post-layout simulation and support for other RF circuits are under development.

## Usage

The project was developed and validated with a Windows 10 host, a Linux CentOS 7 virtual machine, and Cadence Virtuoso 6.1.8. Other environments have not yet been validated.

### Install the Skill

Run the following command in PowerShell:

```powershell
python "$env:USERPROFILE\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py" --repo legendsew/RFIC_Design_Agent_English_Version --path skills/rfic-design-agent --method git
```

### Use the Skill

1. Enter the following in your Agent to invoke the Skill:

   ```text
   $rfic-design-agent
   ```

2. For first-time setup, use:

   ```text
   $rfic-design-agent First run: check and configure the required environment. Do not submit any website design tasks yet.
   ```

3. To design a circuit, append your specifications and state whether Cadence windows should be visible. For example:

   ```text
   $rfic-design-agent Design a PA using the TSMC 65nm process, operating over 23–25 GHz with a center frequency of 24 GHz. Across the entire band, require small-signal gain of at least 18 dB, gain variation below 1 dB, output power at the 1 dB compression point above 16 dBm, and drain efficiency at the 1 dB compression point above 25%. The circuit must satisfy the stability conditions. Keep the Cadence interface hidden.
   ```

4. Specify a folder on the host as the project working directory. The Agent will deploy the required files there.

5. Keep the Cadence visualization setting unchanged throughout a circuit design. Do not switch modes during generation, simulation, or optimization.

6. If your Agent supports `Goal` mode, it is recommended for design tasks requiring sustained iterative optimization.

## Repository Contents

- [SKILL.md](skills/rfic-design-agent/SKILL.md): Task recognition, workflow selection, and execution rules for the Agent.
- [references](skills/rfic-design-agent/references/): Environment setup, website calculations, function usage, optimization strategies, and result acceptance criteria.
- `skills/rfic-design-agent/assets/rfic_codex_project_web/`: Windows online-design client and parameter examples for PA, single-frequency matching, multi-frequency matching, inductors, T-Coils, and transformers.
- `skills/rfic-design-agent/assets/rfic_codex_project/`: Cadence Python/SKILL interfaces, deployment configuration examples, and matching-port symbol libraries.

## Updates

- `2026-11-21`: Added optional visualization.
- `2026-12-13`: Added passive-device and multi-frequency matching-network design support.
