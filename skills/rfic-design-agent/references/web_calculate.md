# Website candidate design

## 1 Working directory and entry points

Use a complete rfic_codex_project_web working copy for the overseas site, https://rfic-gpt.com.

- Run rfic_certify.py to authenticate.
- Run rfic_web_run.py to submit a calculation.
- Edit json/param.json to select the task and parameters.
- For PA, single-frequency matching, Inductor, TCoil, Transformer, and multi-frequency matching, respectively use param.pa.example.json, param.matchingcircuit.example.json, param.inductor.example.json, param.tcoil.example.json, param.transformer.example.json, and param.widefreqmatch.example.json in json. Preserve the value types in the corresponding template.

All tasks use the same JSON structure: top-level task selects the function; params is its argument object. Put the selected template's contents in json/param.json, then run rfic_web_run.py. Do not try to execute a JSON example.

| task | Interface function | Purpose |
| --- | --- | --- |
| PA | PA_design() | PA active-circuit schematic design |
| MatchingCircuit | MatchingCircuit_design() | Single-frequency matching-network design |
| Inductor | Inductor_design() | Inductor design |
| TCoil | TCoil_design() | T-Coil design |
| Transformer | Transformer_design() | Transformer design directly from L, Q, k specifications |
| WideFreqMatch | WideFreqMatch_design() | Broadband matching from multi-frequency load/target impedances |

LNA is not included. For ordinary design, edit parameter files; the runner supplies the authenticated Session. Do not rewrite HTTP requests or internal helper functions.

Use existing scripts for online tasks. Parameter JSON may be edited; among program scripts, only run.py may be created or modified.

## 2 Authentication and balance

Check json/token.json before submission.

1. Without a valid overseas token, run rfic_certify.py in a visible desktop terminal for the user to enter overseas credentials. Close it after authentication completes.
2. An existing token may expire. The main runner must not open an interactive login prompt; it raises an instruction to run rfic_certify.py. Stop the main program and authenticate through that script.
3. Tokens stay local and are used only to authenticate to their intended service. Never print them for third parties, include them in public reports, commit them to GitHub, or upload them to other services.
4. The overseas service has its own account balance and pricing. The runner displays the available balance and the server validates charges for each design/download. Do not apply the domestic balance-at-least-100 rule or assume domestic and overseas balances share units. If a request is rejected for insufficient funds, ask the user to recharge before continuing.
5. Submit only one task at a time; do not submit another before resolving the current task.

Wrong account names or passwords are re-entered together in the same authentication window. q cancels without reopening a window or submitting a design. Authentication requires a saved valid token and successfully verified user information, not merely process exit or a "Login succeeded" message. If account validation fails and the token is deleted, authentication is not complete; run the script again. Do not classify network failures as incorrect credentials.

The overseas token is tagged with site=https://rfic-gpt.com. A token from another site, or without a site tag, is not reused; log in to establish provenance. Authentication also writes the matching local user ID. Do not copy domestic token.json/usrid.json into this working copy or send a domestic token to the overseas host.

These rules concern the Windows website client only: show only the authentication terminal. Other website execution is invisible. Cadence visibility is separately determined by show_gui at the start of the circuit design.

## 3 Translate requirements into parameters

Convert natural-language requirements into concrete values.

- The user must specify technology, gain, and OP1dB requirements.
- Other unspecified parameters may be adjusted to meet the requirements.
- Do not alter requirements the user explicitly specified.
- PA and single-frequency matching use the requested center frequency. For 23–25 GHz centered at 24 GHz, submit 24 GHz.
- Multi-frequency matching uses a frequency–impedance table covering the band, not one center-frequency field; see Section 12. Do not copy center-frequency impedance across the table. Set frequency for Inductor/TCoil/Transformer according to that device's design requirement.
- If no frequency requirement exists, one may be selected, but keep it fixed afterward.
- If requirements exceed legal parameter ranges, ask the user to revise them.

## 4 PA task parameters

Choose task PA in param.json and provide:

| Field | Meaning | Legal values |
| --- | --- | --- |
| Tech | Technology node | "65nm", "40nm", "28nm" |
| Vdda | Supply voltage, V | 65nm: 1.1, 1.2, 1.3; 40nm: 1.0, 1.1, 1.2; 28nm: 0.9, 1.0, 1.1 |
| Frequency | Design frequency, GHz | 1–80 |
| Gain_low | Lower gain bound | 0–30 |
| Gain_up | Upper gain bound | 0–30 |
| OP1dB_low | Required compression-point output power | 0–25 |
| DE_P1dB_w | Compression-point drain-efficiency weight | 1–100 |
| Iq_w | Quiescent-current weight | 1–100 |
| NFmin_w | Minimum-noise-figure weight | 1–100 |
| V_over | Overvoltage criterion | 1.3, 1.5, 1.7, 1.9 |

Gain bounds must encompass the user's gain requirement. Follow the original search convention of selecting the online OP1dB input below the user's OP1dB target; final acceptance must still use the user's unchanged target.

Choose the three weights based on the user's objectives.

- Higher DE_P1dB_w prioritizes higher DE_P1dB.
- Higher Iq_w prioritizes lower Iq.
- Higher NFmin_w prioritizes lower NFmin.
- The Agent selects V_over unless explicitly specified.

## 5 Single-frequency matching parameters

| Field | Meaning | Legal values |
| --- | --- | --- |
| freq_value | Center frequency, GHz | 0.5–80 |
| freq_scope | Percentage half-bandwidth on either side of center | 0–15 |
| Z_L_real | Real load impedance | 0–1000 |
| Z_L_imag | Imaginary load impedance | -1000–1000 |
| Z_opt_real | Real target impedance | 0–1000 |
| Z_opt_imag | Imaginary target impedance | -1000–1000 |
| S11 | Worst acceptable S11_max | -100–0 |
| IL | Maximum acceptable IL_max | 0–100 |
| tech | Technology | "65nm", "40nm", "28nm" |
| layer_p_thickness | Primary metal thickness | See below |
| layer_s_thickness | Secondary metal thickness | See below |
| input_type | Signal conversion | "DIFF_DIFF", "SINGLE_DIFF", "DIFF_SINGLE", "SINGLE_SINGLE" |

### 5.1 Frequency range

Use the PA's technology and center frequency. The design range must at least cover the user's working band.

This task uses one impedance and a surrounding frequency range; it does not use a frequency-dependent impedance curve. For broadband PA matching optimization, use Section 12 and the per-frequency iteration in optimization.md Section 8.3. Do not replace multi-frequency impedance design by changing the two networks' single-frequency centers. PA website design still uses the requested center frequency.

- Lower limit = freq_value × (1 − freq_scope/100).
- Upper limit = freq_value × (1 + freq_scope/100).
- For 9–11 GHz centered at 10 GHz, use freq_value=10 and freq_scope=10.

### 5.2 Impedance and signal conventions

| Network | Load impedance | Target impedance | Default signal type |
| --- | --- | --- | --- |
| Input matching | Actual PA Zin | 50 ohm | SINGLE_DIFF |
| Output matching | 50 ohm | Required PA load ZL | DIFF_SINGLE |

PA website output gives Zin,conj. Conjugate it to obtain actual Zin before using it as the input matching load.

S11 specifies worst acceptable matching; IL specifies maximum acceptable insertion loss. If unspecified, S11=-10 and IL=1 are recommended. Explicit user requirements take precedence.

### 5.3 Primary/secondary metal combinations

| Technology | Primary thickness | Available secondary thicknesses |
| --- | --- | --- |
| 65nm | 3.4 | 3.4, 2.8, 1.45, 0.9 |
| 40nm | 3.5 | 3.5, 3, 0.85 |
| 40nm | 3.4 | 3.4, 2.9, 0.9 |
| 28nm | 3.5 | 3.5, 3, 0.85 |

Select the thickest available primary/secondary metals for the technology unless the user specifies otherwise. The complete signal-type/metal combination must exist in the overseas service's valid attribute chain; the script rejects unsupported combinations.

## 6 Evaluate and accept PA results

1. The program first prints Gain, OP1dB, DE_P1dB, and other calculated metrics. Wizard generation code has not yet been obtained.
2. The Agent reads the metrics and decides whether to accept; do not delegate candidate selection to the user.
3. If rejected, the function ends. Adjust param.json and resubmit without asking the user every round.
4. On acceptance, the website returns an A/.../.../... generation code and writes metrics/code to pa_opt.json.
5. Read this file for subsequent schematic import and matching design.

## 7 Evaluate and accept single-frequency matching results

1. The program prints Cp/Cs and downloads Smith/insertion-loss plots to png before the final archive is downloaded.
2. Inspect both plots for matching and insertion loss. The Agent decides acceptance, not the user.
3. On rejection, the function ends. Adjust param.json and resubmit without requesting confirmation each round.
4. On acceptance, download the archive to gds; its TXT contains the matching generation code.
5. This legacy function does not automatically persist Cp/Cs. Immediately record the values, units, and input/output ownership for simulation.

## 8 Repeated calculations still miss requirements

Seek website results satisfying all design conditions by adjusting parameters and recalculating. After at least 10 unsuccessful candidate adjustments, the closest candidate may be accepted for subsequent local optimization.

Apply this separately to PA and matching tasks. Preserve that candidate and explicitly identify remaining requirements.

Count only successful calculations that produced candidates but missed specifications. Submission errors, calculation failures, empty results, or polling timeouts are not valid candidates. After timeout, query the original order; retry as necessary after explicit server failure/cancellation rather than repeatedly submitting and charging. Follow explicit user instructions to abandon an old order.

## 9 Inductor parameters

Select task Inductor; use param.inductor.example.json.

| Field | Meaning | Legal values |
| --- | --- | --- |
| frequency | Design frequency, GHz; required | 0.5–80 |
| Q | Quality factor; required | 0–50; 0 searches optimal Q within ±5% of target L, not a request for low Q |
| L | Inductance, pH; required | API metadata: 40–25000; technology-specific limits still apply. The overseas description specifies 40–10000 for the supported nodes; do not assume the entire metadata upper range is usable |
| tech | Technology; required | "65nm", "40nm", "28nm" |
| layer_thickness | Metal thickness, μm; required | String; see Section 9.1 |
| Inductor_Type | Structure; required | "Symmetric" or "Spiral", subject to technology/metal combination |
| input_type | Signal type; required | "DIFF" or "SINGLE", not the four matching conversion types |
| inductor_SRF | Minimum self-resonance frequency, GHz; optional | Empty or website-valid value; at least 1.5×frequency when specified, at most 100 |
| L_max, W_max | Vertical/horizontal layout limits, μm; optional | Empty or 40–100000 |
| download_name | Accepted archive; optional | Default "inductor_all.zip"; other names must appear in this order's download_list |

### 9.1 Inductor metal thicknesses

| Technology | Available thicknesses, μm |
| --- | --- |
| 65nm | 3.4, 2.8, 1.45, 0.9 |
| 40nm | 3.5, 3.4, 3, 2.9, 0.9, 0.85 |
| 28nm | 3.5, 2.8, 0.85 |

Thickness, structure, and signal type cannot be combined arbitrarily; use the valid parent-child specification chain resolved by the script. Default to the thickest metal unless otherwise requested.

## 10 T-Coil parameters

Select task TCoil; use param.tcoil.example.json.

| Field | Meaning | Legal values |
| --- | --- | --- |
| frequency | Design frequency, GHz; required | 0.5–80 |
| L_pri | Primary inductance, pH; required | 20–10000 |
| k | Coupling coefficient; required | 0.1–0.99 |
| tech | Technology; required | "65nm", "40nm" |
| layer_thickness | Metal thickness, μm; required | "3.4" for 65nm; "3.5" for 40nm |
| ter_angle | Lead angle; required | String "0" or "180", consistent with structure |
| type | Structure; required | 0°: "Symm(Tap Down)" or "Symm(Tap Up)"; 180°: "Symmetric" |
| input_type | Signal type; required | "SINGLE_SINGLE" |
| Q_pri | Primary quality factor; optional | Empty or 2–50 |
| tcoil_SRF | Minimum self-resonance frequency, GHz; optional | Empty or 0.75–100; obey frequency-dependent website constraints |
| terminal_l | Lead length, μm; optional | Empty or 10–100 |
| tap_l | Tap length, μm; optional | Empty or 20–100 |
| L_max, W_max | Vertical/horizontal layout limits, μm; optional | Empty or 40–100000 |
| download_name | Accepted archive; optional | Default "T-Coil_all.zip"; other names from this download_list |

Preserve the exact parameter name type; do not substitute Transformer_Type or Inductor_Type. Compare L, Q, k, SRF, and area across candidates. A filename containing all does not mean every specification passed.

## 11 Transformer parameters

Select task Transformer; use param.transformer.example.json. This directly designs a transformer rather than a matching network from load/target impedances and compensation capacitors.

| Field | Meaning | Legal values |
| --- | --- | --- |
| frequency | Design frequency, GHz; required | 0.5–80 |
| Q_pri, Q_sec | Primary/secondary quality factors; required | 2–50 |
| L_pri, L_sec | Primary/secondary inductances, pH; required | 40–25000, additionally constrained by technology/structure |
| k | Coupling coefficient; required | 0.01–0.99 |
| tech | Technology; required | "65nm", "40nm", "28nm" |
| layer_pri_thickness | Primary thickness, μm; required | String from valid service specifications |
| layer_sec_thickness | Secondary thickness, μm; required | String from valid service specifications |
| Transformer_Type | Structure; required | "Type1", "Type2"; availability depends on technology/metals |
| input_type | Signal conversion; required | "DIFF_DIFF", "SINGLE_DIFF", "DIFF_SINGLE", "SINGLE_SINGLE", subject to valid combinations |
| SRF | Minimum self-resonance frequency, GHz; optional | Empty or 0.67–100; also obey frequency-dependent website constraints |
| L_max, W_max | Vertical/horizontal layout limits, μm; optional | Empty or 40–100000 |
| download_name | Accepted archive; optional | Default "Transformer_all.zip"; other names from this download_list |

Use layer_pri_thickness/layer_sec_thickness, not matching-task layer_p_thickness/layer_s_thickness. Technology, both metals, structure, and signal type jointly identify a valid attribute; individual choices are not an unrestricted Cartesian product.

## 12 Multi-frequency matching parameters

Select task WideFreqMatch; use param.widefreqmatch.example.json. It takes frequency-dependent load/target impedances for broadband PA input/output matching, not unrelated single-frequency networks.

| Field | Meaning | Legal values |
| --- | --- | --- |
| input_Zfreq | Frequency-dependent impedance table; required | Array of 1–99 objects; see Section 12.1. Broadband designs need multiple points covering the target band |
| S11 | Worst acceptable in-band matching, dB; required | -99.99 to -0.01 |
| IL | Maximum in-band insertion loss, dB; required | 0.01–99.99 |
| tech | Technology; required | "65nm", "40nm", "28nm" |
| layer_p_thickness, layer_s_thickness | Primary/secondary thicknesses, μm; required | Strings from this service's valid parent-child chain; do not reuse single-frequency attribute IDs |
| input_type | Signal conversion; required | "DIFF_DIFF", "SINGLE_DIFF", "DIFF_SINGLE", "SINGLE_SINGLE", subject to valid combinations |
| IL_fluc | In-band insertion-loss fluctuation, dB; optional | Empty or 1–80; max(IL)−min(IL), not PA gain flatness |
| L_max, W_max | Vertical/horizontal layout limits, μm; optional | Empty or 40–100000 |
| download_name | Selected candidate archive; optional | Default "Transformer_1.zip"; alternatives from this download_list |

### 12.1 Frequency-dependent impedance table

Each input_Zfreq row must contain all five fields below. Frequencies must be strictly increasing without duplicates. Impedances are in ohms and frequency in GHz; do not append unit strings.

| Field | Meaning | Legal values |
| --- | --- | --- |
| freq(GHz) | Row frequency; preserve this exact field name | 0.5–80 |
| ZL_real, ZL_imag | Load impedance real/imaginary parts | Real: 0–1000; imaginary: -1000–1000 |
| Zopt_real, Zopt_imag | Target impedance real/imaginary parts | Real: 0–1000; imaginary: -1000–1000 |

A complete task example:

```json
{
    "task": "WideFreqMatch",
    "params": {
        "input_Zfreq": [
            {"freq(GHz)": 12, "ZL_real": 14, "ZL_imag": -58, "Zopt_real": 50, "Zopt_imag": 0},
            {"freq(GHz)": 13, "ZL_real": 15, "ZL_imag": -59, "Zopt_real": 50, "Zopt_imag": 0},
            {"freq(GHz)": 14, "ZL_real": 16, "ZL_imag": -58, "Zopt_real": 50, "Zopt_imag": 0}
        ],
        "S11": -10,
        "IL": 2,
        "IL_fluc": 2,
        "tech": "65nm",
        "layer_p_thickness": "3.4",
        "layer_s_thickness": "3.4",
        "input_type": "DIFF_DIFF",
        "L_max": "",
        "W_max": "",
        "download_name": "Transformer_1.zip"
    }
}
```

These values and DIFF_DIFF were tested on both domestic and overseas interfaces during adaptation. They are examples, not universal PA impedances/signal types or a guarantee of electrical compliance. Use Section 12.2 for actual PA input/output mapping.

### 12.2 Broadband PA impedance mapping

| Network | ZL at each frequency | Zopt at each frequency | Default signal type |
| --- | --- | --- | --- |
| Input matching | Measured actual PA active-core Zin(f) | 50+j0 ohm | SINGLE_DIFF |
| Output matching | 50+j0 ohm | Load-pull optimum ZLoad(f) | DIFF_SINGLE |

Do not conjugate measured actual Zin. Conjugate only the website PA's Zin,conj when using that result. Optimum ZLoad is the external load the PA should see, not simply conjugated measured output impedance; choose it by load-pull against gain, OP1dB, and efficiency objectives. Use consistent ports, reference planes, and single-ended/differential definitions across frequencies; do not repeat half-circuit/differential conversions. See optimization.md Section 8.3.

## 13 New passive-task results and execution notes

Applies to Inductor, TCoil, Transformer, and WideFreqMatch. PA and legacy single-frequency matching retain Sections 6/7 behavior.

1. The runner calls the selected function. Internally, service/info resolves service_attribute_id from the full parent-child chain before submission. Do not put attribute IDs in param.json or mix IDs between services.
2. The program polls order status/results, prints all CSV candidates, and writes json/<task>_opt.json containing order_id, service_param, and result. result.csv rows contain actual candidate parameters. Before results arrive, result is null; that is not success.
3. Save website images unchanged in png/<task>. Multi-frequency matching uses png/WideFreqMatch_<input_type>, containing Smith.png, IL.png, and candidate-layout SVGs. Inductor/T-Coil/Transformer layouts may be SVG, not PNG.
4. The Agent evaluates actual metrics/plots and enters Y to request the accepted archive. Other input rejects and returns None. download_name selects a file, not necessarily the best candidate. To select another returned candidate, use the existing order's download_list and result/download helper rather than recalculating merely to change files.
5. Archives go to gds/<task>, or gds/WideFreqMatch_<input_type>. Success returns 0, which does not imply the user's electrical targets passed. TXT contains generation code; a broadband archive may also include CSV. Match GDS, TXT, Cp/Cs, and candidate row.
6. New-task result.csv data, including any Cp/Cs, is persisted inside the corresponding opt.json. Still record the selected candidate, capacitor units, and input/output ownership. Distinguish this from legacy single-frequency matching's unsaved Cp/Cs.
7. Each task rerun overwrites its opt.json; identical task/signal/file names may overwrite plots and archives. Immediately associate parameters, frequencies, order, candidates, and selected network version with the run. Do not mix old plots, capacitors, or code with new results.
8. service_param is serialized as compact JSON in the tested website field order. The domestic multi-frequency interface previously stalled with identical values but different whitespace/order and succeeded after matching the website format; which individual difference caused it was not isolated. Retain this compatibility behavior overseas. Local param.json may still be pretty-printed; do not convert it to a string or manually construct requests. Report outdated-script differences without bypassing normal script-edit restrictions.
9. A local polling timeout is not server failure. Keep the order ID and query it first; a query/code error also does not establish a refund. Resubmit only after explicit failure/cancellation or user authorization to abandon the old task. Rerunning rfic_web_run.py normally creates a new order.

For an existing new-passive order, continue result retrieval or select another archive from run.py with PassiveCircuit_result(session, order_id, service_type, service_param, spec_param, download_name), not a design function that creates orders. service_type is the task's website name; service_param must be that order's original parameters, including website field input. spec_param contains that service's technology, metal, structure, and signal fields, without task/params wrappers. This polls the same order, prompts acceptance again, and rewrites the same result file; back up valid data first. It is not the specialized PA/MatchingCircuit retrieval path and does not imply downloads are free.

## 14 Overseas interface scope and verification

The live runtime configuration at https://rfic-gpt.com/_app.config.js identifies https://rfic-gpt.com as the API origin. Do not substitute the domestic host or a compiled-in fallback domain.

The public login form uses /icprophet/user/login with user_name, login_type=password, login_source=user, and the MD5 password field. Authenticated requests use User-Token. Service discovery uses /icprophet/service/list and /icprophet/service/info; orders use /icprophet/order/add, /icprophet/order/result/status, /icprophet/order/result/design, and /icprophet/order/download/add. Poll based on numeric order status rather than depending on one language's "CSV not ready" text.

| Website service type | Overseas service_id |
| --- | --- |
| DataSearch | c7dbb3bd780e4297a9c52f2f391fad64 |
| WideFreqMatch | fa34606a12284d359b52be630c92fca5 |
| MatchingCircuit | eff9bba2de28483fa7a4448da8e315fa |
| Transformer | c12cb9bac8c940a1884e49676909e016 |
| TCoil | 0f7b18470b1b407991a38dd1ef510480 |
| Inductor | 4e7010b773e14b2795cdfc32c1713222 |

These IDs come from overseas public metadata, not a domain-only replacement. PA and MatchingCircuit attribute tables are generated from the overseas specifications; newer passive functions resolve current attributes at runtime. Revalidate the service's valid chain if metadata changes instead of mixing site versions.

Public metadata and offline request/response checks alone do not establish authenticated login, actual design success, or a completed download. During this adaptation, overseas authentication, PA calculation/result retrieval, and WideFreqMatch calculation/plots/GDS download were also verified live with an authorized account. PA generation-code download was deliberately skipped; the other four task branches were checked against live metadata and offline response fixtures, not submitted as live designs. This coverage does not promise unchanged future prices or service availability. Server-returned download URLs may legitimately use vendor storage domains; do not attach User-Token when downloading those artifacts.
