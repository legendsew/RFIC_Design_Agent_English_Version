# Circuit performance optimization

When complete PA simulation misses requirements, identify the unmet metrics and choose a strategy here. Function arguments are described in [use_of_func.md](use_of_func.md).

## 1 Priority and complete PA revalidation

When several specifications fail, address higher-priority ones first. Unless the user specifies otherwise, the order is OP1dB, gain, drain efficiency, then power consumption.

After each adjustment, observe whether other metrics change and remain compliant. After a converged iteration, resimulate the complete PA and check all requirements.

Change one circuit parameter per controlled experiment so the direction of improvement is attributable.

The dedicated two-dimensional load-pull interface is an explicit exception: sweep the load's real/imaginary parts together as defined, keeping other parameters and Pin fixed. This does not authorize indiscriminate simultaneous changes to dimensions, bias, and capacitors.

The rule applies to one comparison, not the entire search direction forever. Check coupling after every experiment; when coordinated changes are needed, make them in single-parameter, traceable steps before evaluating the combined candidate.

Stability is always required, whether or not explicitly requested: Kf_min > 1 and B1f_min > 0. Adjust neutralization-transistor dimensions if these fail.

## 2 Gain or OP1dB below target

First inspect S11/S22; -10 dB or below is a normal diagnostic reference.

Without an explicit matching requirement, -10 dB is not an extra acceptance condition imposed on the user. The stated performance and stability requirements still apply. See use_of_func.md Section 8 for S11/S22 units, frequency coverage, and reading limitations.

- Poor matching: prioritize the matching networks.
- Reasonable matching: consider total transistor width or bias first.
- Address amplification metrics, including gain and compression output power, before consumption/efficiency.

### 2.1 Vary compensation capacitors first

First sweep input/output compensation capacitors through controlled calls. If still inadequate, redesign matching layouts as below.

No public general-purpose capacitor sweep interface exists. Change one Cp or Cs between calls in run.py and call start_ADE_simulation(). Obtain each candidate's Pin/compression curves and compare gain, OP1dB, efficiency, and stability. Do not repurpose the two-dimensional load interface for arbitrary capacitors or claim improved OP1dB from power at one fixed Pin. See use_of_func.md Section 9.

### 2.2 Input matching and load-pull iteration

1. Fix the current external output load at the target impedance used to design the current output network.
2. Measure actual input impedance under that load.
3. Use that measured impedance as the website's load impedance to design input matching.
4. Run EMX on the new input layout to obtain s4p.
5. Use this input network in load-pull to determine an appropriate optimum output load.
6. Since the load changed, remeasure Zin under the new load, redesign input matching, rerun EMX, and repeat load-pull.
7. Repeat until input impedance and optimum load converge.
8. Use the final load as the website's target impedance to design output matching.
9. Resimulate the complete PA with updated networks.

Input matching targets 50 ohm; output matching is terminated in 50 ohm. See web_calculate.md for website arguments.

This is the single-frequency loop. For full-band requirements, use Section 8.3 to measure Zin/optimum ZLoad at multiple frequencies and design multi-frequency networks. Do not apply only center-frequency impedance to the whole band.

### 2.3 Active devices and bias

When matching is reasonable, increase total transistor width or adjust bias. A low supply may be raised where appropriate, but never change an explicit user supply constraint without permission.

When increasing width, first increase amplification-transistor width until the non-stability specifications are satisfied, then adjust neutralization-transistor width to satisfy stability.

This ordering does not waive matching checks. After dimension, bias, or neutralization changes, recheck matching and switch direction as described in Section 7. A final candidate must meet both performance and stability.

## 3 Inadequate drain efficiency

Determine whether the problem is insufficient output power or excessive DC consumption.

- If OP1dB output power meets target but DC current is high, consider reducing gate bias.
- If DC consumption is reasonable but output is low, improve output using the OP1dB workflow.
- Fine-tune output matching when useful for efficiency.

## 4 Quiescent current and power consumption

- Reduce bias for excessive Iq.
- Increase bias or transistor size if Iq is too low.
- Reducing bias can also be considered when output power misses target.
- Reducing total operating voltage requires restarting from website design.

Do not alter explicit user requirements. Recheck other specifications after adjustments.

## 5 Adjust parameters through generation code

The schematic generation code is an argument to simulation functions. Change this string to vary frequency, supply, dimensions, and bias without changing other program scripts.

```text
A/frequency/supply_voltage/.../.../amplification_mul/amplification_nof/neutralization_mul2/neutralization_nof2/bias_voltage/...
```

The omitted fields are not used by this simulation workflow. Preserve them when changing a target field.

```text
A/24/1.2/0.66/123/12/15/4/19/0.75/900
```

This example specifies:

| Parameter | Value |
| --- | --- |
| Frequency | 24 GHz |
| Supply | 1.2 V |
| Amplification mul × nof | 12 × 15 |
| Neutralization mul2 × nof2 | 4 × 19 |
| Bias voltage | 0.75 V |

For a band such as 23–25 GHz, change the simulation frequency field through run.py and repeatedly call complete PA simulation to verify in-band frequencies. Change width and bias through their corresponding fields.

## 6 Script modification boundary

Organize calls, parameter changes, and iterations in run.py only. Do not directly or indirectly rewrite other program scripts.

The existing functions expose no Pin sample-count or step argument. Analyze their existing results; do not densify sampling or extend sweeps by editing underlying/generated OCEAN scripts. State insufficient precision or coverage explicitly.

## 7 Dynamic diagnosis and the active-parameter/matching loop

### 7.1 Decide the next step after each experiment

1. List failed and passed requirements, with corresponding frequencies for band requirements; retain Section 1 priorities.
2. Form a data-based hypothesis: insufficient output capability, mismatch, excessive bias consumption, instability, or response shifted outside the working band. A parameter's adjustability is not evidence that it is the bottleneck.
3. Choose a few controlled single-parameter comparisons that distinguish hypotheses. Record expected observations, held conditions, and actual changes. Screen trends coarsely and refine promising neighborhoods. Select ranges/steps from measured trends, not a universal fixed trial count.
4. Check target metrics and coupled changes in gain, power, efficiency, stability, matching, and frequency response. Do not turn conjecture into a confirmed cause without new evidence.
5. Decide whether to refine, restore matching, adjust neutralization/bias, redesign networks, or pursue another hypothesis. Change strategy based on evidence, not arbitrary parameter switching.

### 7.2 Recheck matching after active-parameter changes

Amplification dimensions change Zin, optimum load, and frequency response. Neutralization affects gain and port impedances as well as stability; bias may also invalidate matching.

- After any active change, mark old Zin, optimum load, and matching validity as requiring recheck, not automatically reusable conclusions.
- For small changes, first compare complete PA performance and in-band S11/S22. If matching worsens, adjust compensation capacitors individually to test recovery.
- If capacitors cannot recover matching, dimensions changed significantly, or evidence shows substantial impedance change, remeasure Zin and run load-pull. Use Section 2.2 for single-frequency work or Section 8.3 for full impedance curves and multi-frequency networks. Design output matching after convergence in either case.
- Do not immediately redesign a layout for every trial size. Screen a small set of promising active candidates, then complete their associated matching loops. State unavailable measurements/interface limitations; unverified matching is not confirmed matching.
- New dimensions with old matching are useful for screening/mismatch clues, but do not by themselves prove that a size has no potential. Evaluate complete PA performance again after matching revalidation.
- After neutralization achieves stability, recheck matching and every performance target. Pre-adjustment gain/power/efficiency are not final results.

### 7.3 Stop a search direction when appropriate

Re-diagnose instead of mechanically continuing when:

- Repeated changes have no clear improvement, or changes are smaller than data resolution, interpolation uncertainty, or observed simulation variation.
- One metric improves while another keeps worsening. Investigate matching or coordinated parameter changes rather than merely enlarging the same sweep.
- Changed matching, stability, or bias invalidates the prior hypothesis or controlled conditions.
- The website repeatedly returns the same candidate, or empirically equivalent settings produce the same result. Record duplicates and alter evidence-supported conditions instead of repeatedly importing/extracting/simulating identical candidates. Do not assume equal Mul×NoF implies equivalence; establish it using the model and actual results.

Stopping one direction does not end the design or relax requirements. Retain better candidates and diagnose again. For actual authentication, balance, path, or interface blockers, report evidence and impact. A temporarily unproductive direction does not prove the target impossible. Obtain consent before changing user requirements or expanding script-edit permissions.

## 8 Single-frequency versus broadband strategies

Select the strategy from the acceptance scope: one specified frequency means single-frequency design; a required band means broadband design. Center-frequency compliance is not full-band compliance, and single-frequency tasks must not acquire unrequested broadband targets.

### 8.1 Single-frequency amplifier

Optimize and validate gain, OP1dB, DE_P1dB, consumption, and other specified metrics at the requested frequency. Tune dimensions, bias, and both networks around that frequency. Do not sacrifice that point for unrequested worst-band or flatness conditions. Website design frequency and impedance measurement center on the specified frequency. Existing frequency, supply, and script restrictions remain.

Single-frequency scope applies to amplification acceptance, not an exemption from stability, EMX coverage, or data validity. In particular, do not narrow the established stability-check range to manufacture a pass. Kf_min > 1 and B1f_min > 0 remain required.

### 8.2 Broadband amplifier

Starting with the first complete PA verification, check lower edge, center, and upper edge instead of optimizing the center indefinitely. Add intermediate points near acceptance and inspect rapid-response regions/peaks/valleys. These are additional operating-frequency checks, not changes to fixed Pin sampling.

- Evaluate minimum in-band gain, minimum OP1dB, minimum DE_P1dB, and their frequencies. Recheck consumption and stability over the user's scope and these rules.
- Gain flatness is maximum minus minimum small-signal gain across the verified band, not gains at different Pin.
- If the center passes but edges fail, diagnose frequency response and matching rather than continuing to improve only the center.
- Report sampled frequencies and coverage limits. Sparse sampling/interpolation is not sufficient evidence of a fully verified continuous band.

### 8.3 Broadband matching: per-frequency measurements and multi-frequency design

Use the website's WideFreqMatch task for broadband PA matching. Its input is a frequency-dependent set of load/target impedances covering the band; each candidate is jointly designed for those points. Do not generate a different network per frequency or substitute offset single-frequency design centers for this workflow. PA schematic website design still uses the user's center; fill input_Zfreq as in web_calculate.md Section 12.

#### 8.3.1 Frequencies and measurement conditions

- Begin with band edges/center, then add points where impedance or performance varies, especially peaks/valleys and rapid transitions. Save actual points in strictly increasing order. The website accepts at most 99 per task; Section 8.2's sparse-coverage limitation still applies.
- Within one iteration use the same amplification/neutralization dimensions, supply, bias, R/L, input-network version, and capacitors. Change only operating frequency through generation-code arguments in run.py and call existing functions. Do not assemble a band from separately redesigned active cores.
- At every frequency record current external ZLoad(f), measured Zin(f), load-pull Pin(f), and network version. Zin depends on load and active conditions; do not mix incompatible conditions into one table.
- Reference both Zin and load-pull impedances to the appropriate active-core ports. Do not substitute a matched 50-ohm external port for core impedance. Retain existing single-ended/differential definitions and conversions; do not multiply/divide by two or conjugate again. Report insufficient measurement capability rather than inventing impedance curves.

#### 8.3.2 Iterate input matching and the load curve

1. Establish current external ZLoad(f). Use associated measurements for this iteration when available. If initially only a center-frequency recommendation exists, it may serve as an explicitly labeled seed assumption—not a measured full-band optimum.
2. At each frequency pass that ZLoad(f)'s real/imaginary parts to Zin_ADE_simulation() and measure actual Zin(f). Set frequency through that call's generation_code; save each measurement/report association.
3. Build input-network input_Zfreq: each f uses ZL=Zin(f), Zopt=50+j0 ohm, default input_type=SINGLE_DIFF. Do not conjugate measured Zin. Conjugate only a website Zin,conj result when using it.
4. Submit multi-frequency matching, inspect full-band Smith/IL and candidate Cp/Cs, and select one input network against band matching, loss, and PA objectives. Generate its layout and extract EMX. Use that single input S4P and associated Cp/Cs across the entire band, not different per-frequency networks.
5. With this input network, determine each frequency's current 1 dB compression input Pin(f). If no physical output network is present yet, use the existing fixed-load diagnostic Pin mode, load_pull_simulation(sweep_pin=True), under the current controlled load; this is not final complete-PA acceptance. For normal load-pull, hold the resulting Pin fixed while calling the existing two-dimensional interface for coarse/fine real/imaginary load searches. Pin may differ between frequencies but must not change within one frequency's load sweep. Recheck after load changes; do not permanently reuse the initial Pin.
6. At each frequency choose an appropriate optimum against output power, gain, and efficiency to construct a new ZLoad(f). Maximum Pout at fixed Pin alone does not establish OP1dB compliance. Load-pull reports do not provide complete stability acceptance; verify Kf/B1f in the final circuit.
7. Remeasure the whole Zin(f) set under new ZLoad(f), update multi-frequency input matching, EMX, and per-frequency load-pull until impedance/load curves and band performance converge. Judge the complete set and worst performance, not only an unchanged center. Select convergence tolerances from margins and resolution, without inventing a universal value. Re-diagnose under Section 7 if improvement stalls.

Use existing functions for frequency changes, testbench changes, and sweeps. measure_Zin()/load_pull() change testbenches; restore the core and rebuild complete PA verification as described in use_of_func.md. Repeated measurements may overwrite reports and load_pull() may clear point tables. Save raw data before switching frequencies. One frequency's report is not a whole-band measurement; do not rewrite underlying/generated OCEAN to bypass limits.

#### 8.3.3 Output design and complete PA full-band verification

1. Design output matching only after the input/load curves converge collectively. Earlier impedance/load-pull steps use controlled loads and do not require an output network.
2. Build output input_Zfreq: ZL=50+j0 ohm and Zopt=optimum ZLoad(f) at every point, default input_type=DIFF_SINGLE. This is the external load the PA should see, not simply conjugated active output impedance.
3. Select one multi-frequency output network, generate its layout, and extract EMX. One physical network may not realize every ideal per-frequency optimum exactly. Compare full-band compromises rather than treating all ideal optima as achievable complete PA performance.
4. Insert one fixed pair of actual input/output S4Ps and their four Cp/Cs. Rerun Pin sweeps at the verification frequencies for complete PA gain, OP1dB, DE_P1dB, consumption, and stability. Network insertion-loss flatness is not PA gain flatness; fixed-Pin load-pull does not replace final compression curves.
5. Evaluate worst-band values, gain flatness, and stability under Section 8.2. If inadequate, first make evidence-based capacitor comparisons. If dimensions/bias need changing, follow Section 7 and remeasure impedances/update multi-frequency networks rather than retaining old optimum conclusions.

For full-band verification, everything except operating frequency—dimensions, bias, networks, and capacitors—must be one fixed candidate. EMX must cover actual analyses and necessary harmonics, not only table fundamentals. Accept the complete circuit with both physical networks, not website plots, ideal loads, or one frequency's minimum S11.

## 9 Candidate records, comparisons, and acceptance

Record enough information to reproduce each candidate:

- Complete PA generation code, including dimensions, bias, supply, frequency, and R/L.
- Four compensation capacitances, units, and input/output assignment.
- Input/output network generation codes, design load/target impedances, design center/range. For multi-frequency tasks also retain the full frequency–Zin–optimum-ZLoad table, corresponding load/Pin conditions, submitted input_Zfreq, order ID, and selected candidate. Record S4P paths plus versions or distinguishable file identifiers. A path overwritten with new contents must not retain old results.
- Simulation frequencies, raw reports, calculated metrics, unmet requirements, current hypothesis, and next decision.
- Status: retained, rejected, rematching needed, awaiting validation, or accepted for the corresponding scope. For broadband candidates also record worst frequencies and flatness.

Before cache reuse check all parameters and network versions, not filenames alone. The same website candidate, active scale, or path does not automatically mean identical conditions. Preserve baseline S4P, capacitors, and metrics before network replacement so the whole candidate can be restored, not merely one path.

Distinguish website-predicted compliance, ideal-load compliance, complete-PA center compliance, and complete-PA full-band verified compliance. Website loss/matching plots screen candidates but do not replace EMX-based complete PA acceptance. A new network's insertion loss under its design load cannot be equated unconditionally with an old network under another mismatch. Accepting an unmet website candidate still follows web_calculate.md's iteration rule; record remaining gaps rather than calling a diagnostic candidate final.

Find compression from the original Pin–gain curve at 1 dB below its small-signal reference and record the reference/interpolation method. Check nonmonotonic curves, multiple intersections, and compression followed by expansion. Do not skip an earlier genuine compression crossing for a later higher-power crossing to pass the target. State resolution limitations instead of hiding uncertainty with excessive decimal places. Maximum output power is not OP1dB.

Failed, empty, stale, or interrupted reports are not valid candidates. Report compliance only after every metric for the required scope has been rechecked. See use_of_func.md for recovery and overwrite precautions.
