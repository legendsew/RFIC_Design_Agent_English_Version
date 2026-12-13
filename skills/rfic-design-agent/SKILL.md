---
name: rfic-design-agent
description: Use RFIC-GPT and Cadence Virtuoso to automate PA circuit design, matching-network design, simulation verification, and iterative optimization according to the user's requirements. Do not use for theory-only requests or when automated design is not requested.
---

# RFIC-Design-Agent

Terminology: the PA active core is the active circuit without input or output matching networks. The complete PA circuit includes both matching networks. State clearly which circuit a simulation, performance result, or acceptance claim refers to.

Understand the user's circuit specifications and call the existing programs for overseas website candidate generation, Virtuoso import, EMX extraction, complete PA simulation, and optimization. Read the relevant references below.

## Reference routing

| Current task | Required reference |
| --- | --- |
| First use or host/virtual-machine setup | [first_run.md](references/first_run.md) |
| Overseas login, initial PA design, passive devices, input/output matching design | [web_calculate.md](references/web_calculate.md) |
| Deployment configuration, layer mapping, Cadence function calls | [use_of_func.md](references/use_of_func.md) |
| Diagnose unmet specifications, sweep parameters, redesign matching networks | [optimization.md](references/optimization.md) |

## Overall workflow

1. Parse the user's performance requirements. Complete environment setup first on a new installation.
2. Ask RFIC-GPT to calculate initial active-circuit parameters. Adjust submission parameters and iterate if results do not meet requirements.
3. Design input and output matching networks using the accepted input and load impedances.
4. Import the schematic and matching layouts through RFIC-GPT_Wizard in Virtuoso.
5. Run EMX on the matching networks, construct the complete schematic, and simulate the complete PA for baseline data.
6. Analyze unmet specifications and decide whether to change matching networks, transistor dimensions, or bias.
7. For matching changes, first vary compensation capacitors; redesign the layout if still inadequate.
8. For dimension changes, first adjust amplification transistors to meet the non-stability specifications, then adjust neutralization transistors to meet stability conditions.
9. After each converged iteration, resimulate the complete PA and check every requirement.

## Execution rules

- The Agent reads website metrics, Smith charts, and insertion-loss plots, decides whether to accept candidates, and answers the program's confirmation prompt. Iterate according to web_calculate.md without delegating each candidate decision to the user or asking for approval every round.
- Submit only one website task at a time. Do not submit another before resolving the original task's status. If funds are insufficient, ask the user to recharge and continue after funds are available. Do not apply the domestic 100-point threshold to the overseas site.
- Use https://rfic-gpt.com and only rfic_certify.py for website login. Show a visible terminal for entering account credentials; close it after a valid token and verified user information are obtained. Other website clients remain invisible. This does not restrict Cadence windows when show_gui=true. If authentication expires in the main program, stop it and run the authentication script.
- Before a new circuit design, the user must specify whether Cadence windows should be visible; ask if unspecified. Set deploy.json show_gui=false for script-managed Xvfb or true for the real graphical desktop. Do not change this option anywhere within the same circuit's generation, simulation, or optimization, including by closing and reopening. Choose again only before a new circuit design.
- Use RFIC.py's persistent Virtuoso session. Do not wrap every function in xvfb-run or start another Virtuoso instance. At the end, call close_virtuoso() to close this project's session and owned virtual display; see use_of_func.md Section 9.
- **Create or modify only run.py among program scripts.** Use it to call existing functions and set parameters. Do not modify other scripts directly or indirectly through run.py. Fill in param.json, deploy.json, and layertrans.csv as documented.
- Input-power sampling is fixed: complete PA ADE Parametric Analysis uses -30 to 30 dBm, equal 2 dB increments, 31 points. No public argument changes this. Analyze the actual rows; do not request denser sampling or modify underlying/generated scripts.
- Record Cp/Cs immediately with units and input/output ownership. Legacy single-frequency matching does not save them automatically; newer passive-task result JSON does, but selected-candidate records are still required.

## Complete PA simulation and optimization

### Optimization decisions

- Change strategy dynamically. Continuously assess improvement, side effects, and the current bottleneck. After repeated negligible gains or clear trade-offs, re-examine matching, stability, and bias coupling, update the diagnosis, and change direction rather than mechanically sweeping one parameter. This is the Agent's responsibility and must not depend on user reminders.
- After changing amplification dimensions, bias, or neutralization, recheck matching. Do not reject an active candidate solely from a complete-circuit result with new active parameters and old networks. Run a few controlled single-parameter comparisons, restore matching step by step, and recheck the complete PA; see optimization.md.
- Distinguish single-frequency and broadband designs. Single-frequency acceptance concerns the specified frequency, without adding unrequested bandwidth, band-edge, or flatness constraints; stability checks remain required. For broadband designs, check lower edge, center, and upper edge early, select by worst in-band performance, and add intermediate frequencies and flatness checks near acceptance. Use frequency-dependent Zin/load-pull data and multi-frequency matching as described in optimization.md Section 8.
- A candidate includes active parameters, bias, matching capacitors, and corresponding S4P versions. Retain a recoverable baseline. Distinguish website predictions, ideal-load results, complete-PA center-frequency results, and complete-PA full-band verification. Do not claim compliance before completing the appropriate checks.

### Metrics and execution

Read raw data under output, calculate circuit metrics, report them, and determine compliance. For band requirements, change the frequency field in the generation code passed to existing simulation functions and verify different in-band frequencies.

If amplification specifications are unmet, first inspect S11/S22; -10 dB or below is a diagnostic reference. Prioritize matching if poor, transistor dimensions if matching is reasonable. Prioritize gain/compression power before power consumption and efficiency; follow the exact default priority and methods in optimization.md.

Adjust bias or output matching for inadequate efficiency. Respect the user's supply constraint; lowering total supply voltage requires restarting from website design. Change dimensions, bias, and simulation frequency through generation-code arguments. Recheck the complete PA after each converged iteration.

The repository/project folder is RFIC_Design_Agent_Foreign. The display name is RFIC-Design-Agent; the lowercase installable identifier and invocation are rfic-design-agent and $rfic-design-agent. Existing lowercase runtime directories and library identifiers are retained where required by the supplied Cadence assets.
