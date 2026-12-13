import rfic_certify as certi
import rfic_web_func as func
from pathlib import Path
import json
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

PARAM_FILE = Path(".\\json\\param.json")

def load_design_param():

    with PARAM_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    task = data["task"]
    params = data["params"]

    if not isinstance(params, dict):
        raise ValueError("params must be a JSON object")

    return task, params

REQUIRED_PARAMS = {
    "PA": [
        "Tech", "Vdda", "Frequency",
        "Gain_low", "Gain_up", "OP1dB_low",
        "DE_P1dB_w", "Iq_w", "NFmin_w", "V_over"
    ],

    "MatchingCircuit": [
        "freq_value", "freq_scope",
        "Z_L_real", "Z_L_imag",
        "Z_opt_real", "Z_opt_imag",
        "S11", "IL", "tech",
        "layer_p_thickness",
        "layer_s_thickness",
        "input_type"
    ]
}

REQUIRED_PARAMS.update({
    "Inductor": ["frequency", "Q", "L", "tech", "layer_thickness", "Inductor_Type", "input_type"],
    "TCoil": ["frequency", "L_pri", "k", "tech", "layer_thickness", "ter_angle", "type", "input_type"],
    "Transformer": ["frequency", "Q_pri", "L_pri", "Q_sec", "L_sec", "k", "tech", "layer_pri_thickness", "layer_sec_thickness", "Transformer_Type", "input_type"],
    "WideFreqMatch": ["input_Zfreq", "S11", "IL", "tech", "layer_p_thickness", "layer_s_thickness", "input_type"]
})


def validate_params(task, params):

    if task not in REQUIRED_PARAMS:
        raise ValueError(f"Unknown task type: {task}")

    missing = [
        key for key in REQUIRED_PARAMS[task]
        if key not in params
    ]

    if missing:
        raise ValueError(f"Missing required parameters: {missing}")

def main():
    # Load the design task
    task, params = load_design_param()

    validate_params(task,params)

    # Use the authenticated session
    session = certi.session
    #Query balance
    balance = func.get_balance(session)
    print(f"Available overseas account balance: {balance}")
    # The overseas service checks its current charges; do not apply the domestic 100-point gate.

    # Dispatch the task
    if task == "PA":

        print("Starting PA design...")

        result = func.PA_design(
            session,
            **params
        )

    elif task == "MatchingCircuit":

        print("Starting single-frequency matching design...")

        result = func.MatchingCircuit_design(
            session,
            **params
        )

    elif task == "Inductor":
        print("Starting inductor design...")
        result = func.Inductor_design(session, **params)

    elif task == "TCoil":
        print("Starting T-Coil design...")
        result = func.TCoil_design(session, **params)

    elif task == "Transformer":
        print("Starting transformer design...")
        result = func.Transformer_design(session, **params)

    elif task == "WideFreqMatch":
        print("Starting multi-frequency matching design...")
        result = func.WideFreqMatch_design(session, **params)

    else:
        raise ValueError(f"Unsupported design task: {task}")

    if result == 0:
        print("Design task completed successfully.")

    elif result is None:
        print("Design task cancelled.")

    else:
        print(f"Design task returned: {result}")


if __name__ == "__main__":
    main()
