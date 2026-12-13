import json
import time
from pathlib import Path
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
USRID_FILE = Path(".\\json\\usrid.json")
PA_OPT_FILE = Path(".\\json\\pa_opt.json")
PNG_DIR = Path(".\\png")
PNG_DIR.mkdir(parents=True, exist_ok=True)
GDS_DIR = Path(".\\gds")
GDS_DIR.mkdir(parents=True,exist_ok=True)


with USRID_FILE.open("r", encoding="utf-8") as f:
    data = json.load(f)
    usrid = data["usrid"]

# Resolve the attribute ID from technology and supply voltage
PA_ATTRIBUTE_ID = {
    "65nm": {
        "1.1": "local_mYUJc1g4MXi62ol2_ki5T",
        "1.2": "local_0HuEWYVN7aWumkwL8ghCT",
        "1.3": "local_zwaiM9eNxOw861nIU-4BA"
    },
    "40nm": {
        "1.0": "local_aW-no1y6oPFOuWmQ7hiQd",
        "1.1": "local_RsV8QKR8Fl7W9uQUgvTxd",
        "1.2": "local_XM4AcuFznK8aPrsfmJYx0"
    },
    "28nm": {
        "0.9": "local_jGqj3d-wIlx3eUQAauQsy",
        "1.0": "local_s9dF2H4QOYNnpdGf5z9c3",
        "1.1": "local_k-RpLqYmMV86VRMP4eSyn"
    }
}

def get_balance(session):
    response = session.post(
        "https://rfic-gpt.com/icprophet/user/info",
        json = {"user_id": ""},
        timeout = 30
        )
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 0 or not isinstance(data.get("result"), dict):
        raise RuntimeError(f"Unable to read overseas account balance: {data.get('message')}")
    balance = data["result"]["balance"]
    return balance

def PA_design(
    session,
    Tech,
    Vdda,
    Frequency,
    Gain_low,
    Gain_up,
    OP1dB_low,
    DE_P1dB_w,
    Iq_w,
    NFmin_w,
    V_over
):
    try:
        service_attribute_id = PA_ATTRIBUTE_ID[Tech][str(Vdda)]
    except KeyError:
        raise ValueError("Unsupported parameter combination")
    service_param = {
        "PA": "CSPA",
        "Tech": Tech,
        "Vdda": str(Vdda),
        "Frequency": Frequency,
        "Gain_low": Gain_low,
        "Gain_up": Gain_up,
        "OP1dB_low": OP1dB_low,
        "DE_P1dB_w": DE_P1dB_w,
        "Iq_w": Iq_w,
        "NFmin_w": NFmin_w,
        "V_over": str(V_over),
        "AMAM": "",
        "AMPM": "",
        "ILin": "",
        "ILout": ""
    }

    payload = {
        "service_id":
            "c7dbb3bd780e4297a9c52f2f391fad64",

        "service_attribute_id":
            service_attribute_id,

        "order_type":
            "design",

        "service_type":
            "DataSearch",

        "service_param":
            json.dumps(service_param, ensure_ascii=False, separators=(",", ":")),

        "user_id":
            usrid
    }

# Submit the design
    response = session.post(
        "https://rfic-gpt.com/icprophet/order/add",
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    result = response.json()

    if result.get("code") != 0:
        raise RuntimeError(
            f"PA design submission failed: {result.get('message')}"
        )

    order_id = result.get("result")

    if not order_id:
        raise RuntimeError("No order_id was returned")
# Wait for design results
    PA_data = None
    last_message = ""

    for attempt in range(150):

        output = session.post(
            "https://rfic-gpt.com/icprophet/order/result/design",
            json={
                "order_id": order_id,
                "user_id": usrid
            },
            timeout=60
        )

        output.raise_for_status()
        PA_data = output.json()

        # Read the API status
        code = PA_data.get("code")
        message = str(PA_data.get("message", "")).strip()

        if code == 0:

            csv_list = (
                PA_data.get("result") or {}
            ).get("csv") or []

            # Check result1.csv and result2.csv
            csv_dict = {
                item.get("name"): item.get("data", [])
                for item in csv_list
            }

            data1 = csv_dict.get("result1.csv", [])
            data2 = csv_dict.get("result2.csv", [])

            if data1 and data2:
                print("PA design results received.")
                break

            last_message = "CSV returned, but data is incomplete"

        else:

            last_message = message

            # Use order status to identify pending results
            if not _is_pending_design_result(session, order_id):
                raise RuntimeError(
                    f"Unable to retrieve PA results: {message}"
                )

        print(
            f"Waiting for PA results... "
            f"({attempt + 1}/150) {last_message}"
        )

        time.sleep(2)

    else:
        raise TimeoutError(
            f"Timed out waiting for PA results (approximately 5 minutes). "
            f"Last status: {last_message}"
        )

    # =========================
    # Extract design results
    # =========================

    PA_result_ideal = data1[0]
    PA_result_w_loss = data2[0]


    print("Ideal results:")
    print(PA_result_ideal)

    print("Results including insertion loss:")
    print(PA_result_w_loss)

# Confirm whether to accept the design
    choice = input(
        "Enter Y to obtain design parameters; any other input cancels: "
    ).strip().upper()

    if choice != "Y":
        return None

# 5. Get the generation code
    show_code = session.post(
        "https://rfic-gpt.com/icprophet/order/download/add",
        json={
            "order_id": order_id,
            "table_name": "result3.csv",
            "user_id": usrid
        },
        timeout=30
    )

    show_code.raise_for_status()

    PA_code = show_code.json()

    if PA_code.get("code") != 0:
        raise RuntimeError(
            f"Unable to retrieve design parameters: "
            f"{PA_code.get('message')}"
        )

    generation_code = PA_code["result"]["data"][0]

# Save results

    PA_OPT_FILE.write_text(
        json.dumps(
            {
                "PA_result_in_ideal":
                    PA_result_ideal,

                "PA_result_with_loss":
                    PA_result_w_loss,

                "generation_code":
                    generation_code
            },
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    return 0

MatchingCircuit_ATTRIBUTE_ID = {
    ("65nm", "3.4", "3.4", "DIFF_DIFF"): "local_4YrFzLHXEA7gxBIaRKv54",
    ("40nm", "3.5", "3.5", "DIFF_DIFF"): "local_3mjgpLAnVeSSUTOBCeAQD",
    ("28nm", "3.5", "3.5", "DIFF_DIFF"): "local_F_wUEuT1Tf4Ln_MtNYmWN",
    ("65nm", "3.4", "2.8", "DIFF_DIFF"): "local_4mqvL4cWGRVst8HlW0rms",
    ("65nm", "3.4", "1.45", "DIFF_DIFF"): "local_Bz1rJ5L1e2kj10I16VgNU",
    ("40nm", "3.4", "3.4", "DIFF_DIFF"): "local_NXt1MWrKP_IB12F3UlRW2",
    ("40nm", "3.5", "3", "DIFF_DIFF"): "local_cNu1DtYu3-bMP5mwAy0GC",
    ("40nm", "3.5", "0.85", "DIFF_DIFF"): "local_pqB7e-MTBcERWr99mW1bB",
    ("40nm", "3.4", "2.9", "DIFF_DIFF"): "local_UcDEg0_1ntac08wtiPWMm",
    ("40nm", "3.4", "0.9", "DIFF_DIFF"): "local_EpjKoJQvIwpKvsl8xDrbo",
    ("28nm", "3.5", "2.8", "DIFF_DIFF"): "local_RJebo0qgBZoacFFYnkaRt",
    ("28nm", "3.5", "0.85", "DIFF_DIFF"): "local_HKTvWJ-tycmY2gN5hXlIz",
    ("65nm", "3.4", "3.4", "DIFF_SINGLE"): "local_xsR-62BjnyTg414ePzGOD",
    ("65nm", "3.4", "3.4", "SINGLE_DIFF"): "local_eszC3qBBEAW_E2Ms4Jt7t",
    ("65nm", "3.4", "2.8", "DIFF_SINGLE"): "local_jsIhNkmHOFXyxulwb6Ua8",
    ("65nm", "3.4", "2.8", "SINGLE_DIFF"): "local_dNoErMo-sSNSJsc3d5Z-x",
    ("65nm", "3.4", "1.45", "DIFF_SINGLE"): "local_3vUSn4O4HPXL2n6-GboPy",
    ("65nm", "3.4", "1.45", "SINGLE_DIFF"): "local_Yae04X4H4nCdpt1tzJvRb",
    ("40nm", "3.5", "3.5", "DIFF_SINGLE"): "local_mPrS8afwoV0_zj_ANxSIB",
    ("40nm", "3.5", "3.5", "SINGLE_DIFF"): "local_DfZE7PU_RRplnYuD0fiZL",
    ("40nm", "3.5", "3", "DIFF_SINGLE"): "local_h6vhhB3mru8IPY_70uUdy",
    ("40nm", "3.5", "3", "SINGLE_DIFF"): "local_OBFclU3GnXdjqiDbsU-nt",
    ("40nm", "3.5", "0.85", "DIFF_SINGLE"): "local__CYk650Ham8A3xeQ4hNkb",
    ("40nm", "3.5", "0.85", "SINGLE_DIFF"): "local_QLpGLTqqsgVdASeAqpDFB",
    ("40nm", "3.4", "3.4", "DIFF_SINGLE"): "local_gZAzVPlI39oysclGulgf9",
    ("40nm", "3.4", "3.4", "SINGLE_DIFF"): "local_QCTHjEyqKUCT-CC4PkBIx",
    ("40nm", "3.4", "2.9", "DIFF_SINGLE"): "local_07ZZJ0GW-NgeLcHcIvfL7",
    ("40nm", "3.4", "2.9", "SINGLE_DIFF"): "local_0_owwHsDKkYRSoSdyCJle",
    ("40nm", "3.4", "0.9", "DIFF_SINGLE"): "local_6jann7kxSoDGBoaUGrKZO",
    ("40nm", "3.4", "0.9", "SINGLE_DIFF"): "local_pZJeE1mbZ885HfdoLvJ8k",
    ("28nm", "3.5", "3.5", "DIFF_SINGLE"): "local_OELs1mio4FtSObP3MObkW",
    ("28nm", "3.5", "3.5", "SINGLE_DIFF"): "local_wbd9qUUYmxYPGOKfUCWW1",
    ("28nm", "3.5", "3.5", "SINGLE_SINGLE"): "local_uS8xEJ5-Kab2z_QS9hoQb",
    ("28nm", "3.5", "2.8", "DIFF_SINGLE"): "local_WfrQ8UP5QDXNS0E2HrJkU",
    ("28nm", "3.5", "2.8", "SINGLE_DIFF"): "local_FKvXmKjfHaQevowmOqZWn",
    ("28nm", "3.5", "2.8", "SINGLE_SINGLE"): "local_PGkPGxjAehU-oAVVeseaA",
    ("28nm", "3.5", "0.85", "DIFF_SINGLE"): "local_4Mc7nMwDszhdcTDbnrOLz",
    ("28nm", "3.5", "0.85", "SINGLE_DIFF"): "local_I10ggNLzmNNaCkBmyAAoJ",
    ("28nm", "3.5", "0.85", "SINGLE_SINGLE"): "local_JSbB0O6qIfWERJ5Q_e5Ya",
    ("65nm", "3.4", "3.4", "SINGLE_SINGLE"): "local_uoOSWN5lYZUpLsGVd12Ig",
    ("65nm", "3.4", "2.8", "SINGLE_SINGLE"): "local_QE71Wte-TBHfXKNWPdnjf",
    ("65nm", "3.4", "1.45", "SINGLE_SINGLE"): "local_ID-NieHwGP-yB4XiDPOyB",
    ("65nm", "3.4", "0.9", "DIFF_DIFF"): "local_fRoHGZm2D8--liR8rIWow",
    ("65nm", "3.4", "0.9", "DIFF_SINGLE"): "local_e6ySgd2OLJaTysLHXfwxz",
    ("65nm", "3.4", "0.9", "SINGLE_DIFF"): "local_qdHERtAMe2JP1VUAVhNWb",
    ("65nm", "3.4", "0.9", "SINGLE_SINGLE"): "local_GWT6PSoh7vWVeBm6Eo0O5",
    ("40nm", "3.5", "3.5", "SINGLE_SINGLE"): "local_gI12CFks13emqJ8_cz2Ya",
    ("40nm", "3.5", "3", "SINGLE_SINGLE"): "local_pHMB7EZNWnlJ5FqNrjvLp",
    ("40nm", "3.5", "0.85", "SINGLE_SINGLE"): "local_fu-4OxDE-QXC1tf65wbI4",
}

def MatchingCircuit_design(
    session,
    freq_value,
    freq_scope,
    Z_L_real,
    Z_L_imag,
    Z_opt_real,
    Z_opt_imag,
    S11,
    IL,
    tech,
    layer_p_thickness,
    layer_s_thickness,
    input_type,
):
    key = (
        str(tech),
        str(layer_p_thickness),
        str(layer_s_thickness),
        str(input_type)
    )
    if key not in MatchingCircuit_ATTRIBUTE_ID:
            raise ValueError(
                f"Unsupported MatchingCircuit parameter combination: {key}"
            )
    # 1. Build design parameters

    service_param = {
        "freq_value": freq_value,
        "freq_scope": freq_scope,
        "Z_L_real": Z_L_real,
        "Z_L_imag": Z_L_imag,
        "Z_opt_real": Z_opt_real,
        "Z_opt_imag": Z_opt_imag,
        "S11": S11,
        "IL": IL,
        "tech": tech,
        "layer_p_thickness": layer_p_thickness,
        "layer_s_thickness": layer_s_thickness,
        "input": input_type,
        "L_max": "",
        "W_max": ""
    }

    payload = {
        "order_type": "design",
        "service_attribute_id": MatchingCircuit_ATTRIBUTE_ID[key],
        "service_id": "eff9bba2de28483fa7a4448da8e315fa",
        "service_param": json.dumps(
            service_param,
            ensure_ascii=False,
            separators=(",", ":")
        ),
        "service_type": "MatchingCircuit",
        "user_id": usrid
    }

    # =========================
    # 2. Submit the design
    # =========================

    response = session.post(
        "https://rfic-gpt.com/icprophet/order/add",
        json=payload,
        timeout=60
    )

    response.raise_for_status()
    result = response.json()

    if result.get("code") != 0:
        raise RuntimeError(
            f"Matching-network design submission failed: {result.get('message')}"
        )

    order_id = result["result"]

    print(f"Design submitted. Order ID: {order_id}")

    # =========================
    # 3. Poll for design results
    # =========================
    MatchingCircuit_data = None
    last_message = ""

    for attempt in range(150):

        output = session.post(
            "https://rfic-gpt.com/icprophet/order/result/design",
            json={
                "order_id": order_id,
                "user_id": usrid
            },
            timeout=60
        )

        output.raise_for_status()
        MatchingCircuit_data = output.json()

        code = MatchingCircuit_data.get("code")
        message = str(
            MatchingCircuit_data.get("message", "")
        ).strip()

        # -------------------------
        # Case 1: API returned results
        # -------------------------
        if code == 0:

            result_data = MatchingCircuit_data.get("result") or {}

            csv_list = result_data.get("csv") or []
            tab_list = result_data.get("tab_list") or []

            # Find result.csv
            csv_item = next(
                (
                    item for item in csv_list
                    if item.get("name") == "result.csv"
                ),
                None
            )

            csv_rows = (
                csv_item.get("data", [])
                if csv_item else []
            )

            # Find Smith.png
            Smith_url = next(
                (
                    item.get("url")
                    for item in tab_list
                    if item.get("name") == "Smith.png"
                    and item.get("url")
                ),
                None
            )

            # Find IL.png
            IL_url = next(
                (
                    item.get("url")
                    for item in tab_list
                    if item.get("name") == "IL.png"
                    and item.get("url")
                ),
                None
            )

            # All results are ready
            if csv_rows and Smith_url and IL_url:
                print("Design results received.")
                break

            last_message = "Results are not yet complete"

        # -------------------------
        # Case 2: CSV is not ready
        # -------------------------
        elif _is_pending_design_result(session, order_id):

            last_message = message

        # -------------------------
        # Case 3: Actual error
        # -------------------------
        else:
            raise RuntimeError(
                f"Unable to retrieve design results: {message}"
            )

        print(
            f"Waiting for design results... "
            f"({attempt + 1}/150) "
            f"{last_message}"
        )

        time.sleep(2)

    else:
        raise TimeoutError(
            "Timed out waiting for MatchingCircuit results (approximately 5 minutes). "
            f"Last status: {last_message}"
        )


    # =========================
    # 4. Extract Cp and Cs
    # =========================

    csv_result = csv_rows[0]

    Cp = float(csv_result["Cp(fF)"])
    Cs = float(csv_result["Cs(fF)"])
    print(Cp)
    print(Cs)

    # =========================
    # 5. Download Smith and IL plots
    # =========================

    if input_type == "SINGLE_DIFF":
        dirname = "Transformer_in"

    elif input_type == "DIFF_SINGLE":
        dirname = "Transformer_out"
    else:
        dirname = f"MatchingCircuit_{input_type}"

    png_dir = PNG_DIR / dirname
    png_dir.mkdir(parents=True,exist_ok=True)

    smith_response = session.get(
        Smith_url,
        headers={"User-Token": None},
        timeout=30
    )
    smith_response.raise_for_status()

    (png_dir / "Smith.png").write_bytes(
        smith_response.content
    )

    IL_response = session.get(
        IL_url,
        headers={"User-Token": None},
        timeout=30
    )
    IL_response.raise_for_status()

    (png_dir / "IL.png").write_bytes(
        IL_response.content
    )

    # =========================
    # 6. Acceptance confirmation
    # =========================

    choice = input(
        "Enter Y to obtain design parameters; any other input cancels: "
    ).strip().upper()

    if choice != "Y":
        return None

    # =========================
    # 8. Request the GDS archive
    # =========================

    download_GDS = session.post(
        "https://rfic-gpt.com/icprophet/order/download/add",
        json={
            "download_name": "Transformer_all.zip",
            "order_id": order_id,
            "user_id": usrid
        },
        timeout=60
    )

    download_GDS.raise_for_status()
    download_data = download_GDS.json()
    print("GDS download response:")
    print(json.dumps(download_data, indent=2, ensure_ascii=False))

    if download_data.get("code") != 0:
        raise RuntimeError(
            f"GDS download request failed: "
            f"{download_data.get('message')}"
        )

    GDS_url = download_data["result"]["url"]
    GDS_name = download_data["result"]["name"]

    # =========================
    # 9. Download the GDS archive
    # =========================

    gds_dir = GDS_DIR / dirname
    gds_dir.mkdir(parents=True,exist_ok=True)

    GDS_response = session.get(
        GDS_url,
        headers={"User-Token": None},
        timeout=60
    )
    GDS_response.raise_for_status()

    (gds_dir / GDS_name).write_bytes(
        GDS_response.content
    )

    print(f"GDS archive saved: {GDS_name}")

    return 0


def get_service_attribute_id(session, service_id, spec_param):
    response = session.post(
        "https://rfic-gpt.com/icprophet/service/info",
        json={"eid": service_id, "user_id": usrid},
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 0:
        raise RuntimeError(f"Unable to retrieve service specifications: {data.get('message')}")

    spec_json = data["result"]["spec_json"]
    if isinstance(spec_json, str):
        spec_json = json.loads(spec_json)
    service_attribute_id = ""
    for spec in sorted(spec_json["service_spec"], key=lambda item: item["level"]):
        attribute = next(
            (item for item in spec_json["spec_attribute"]
            if item["spec_id"] == spec["eid"]
            and item.get("pid", "") == service_attribute_id
            and str(item["value"]) == str(spec_param[spec["variable"]])),
            None
        )
        if attribute is None:
            raise ValueError(f"Unsupported specification combination: {spec_param}")
        service_attribute_id = attribute["eid"]
    return service_attribute_id


def PassiveCircuit_design(session, service_id, service_type, service_param, spec_param, download_name):
    service_attribute_id = get_service_attribute_id(session, service_id, spec_param)
    service_param.update(spec_param)
    payload = {
        "order_type": "design",
        "service_attribute_id": service_attribute_id,
        "service_id": service_id,
        "service_param": json.dumps(service_param, ensure_ascii=False, separators=(",", ":")),
        "service_type": service_type,
        "user_id": usrid
    }
    response = session.post(
        "https://rfic-gpt.com/icprophet/order/add",
        json=payload, timeout=60
    )
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 0:
        raise RuntimeError(f"{service_type} design submission failed: {data.get('message')}")
    order_id = data.get("result")
    if not order_id:
        raise RuntimeError("No order_id was returned")
    print(f"Design submitted. Order ID: {order_id}")

    return PassiveCircuit_result(session, order_id, service_type, service_param, spec_param, download_name)


def PassiveCircuit_result(session, order_id, service_type, service_param, spec_param, download_name):
    result_file = Path(".\\json") / f"{service_type}_opt.json"
    result_file.write_text(
        json.dumps({"order_id": order_id, "service_param": service_param, "result": None},
                ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    last_message = ""
    for attempt in range(150):
        status_response = session.post(
            "https://rfic-gpt.com/icprophet/order/result/status",
            json={"order_id": order_id, "user_id": usrid}, timeout=30
        )
        status_response.raise_for_status()
        status_data = status_response.json()
        if status_data.get("code") != 0:
            raise RuntimeError(f"Unable to query design status: {status_data.get('message')}")
        if (status_data.get("result") or {}).get("order_status") in (5, 6):
            raise RuntimeError(f"Design failed or was cancelled. Order ID: {order_id}")
        response = session.post(
            "https://rfic-gpt.com/icprophet/order/result/design",
            json={"order_id": order_id, "user_id": usrid}, timeout=60
        )
        response.raise_for_status()
        data = response.json()
        result = data.get("result") or {}
        last_message = str(data.get("message", "")).strip()
        if result.get("order_status") in (5, 6):
            raise RuntimeError(f"Design failed or was cancelled: {last_message}")
        if data.get("code") == 0:
            csv_list = result.get("csv") or []
            if any(item.get("data") for item in csv_list):
                print("Design results received.")
                break
            last_message = "Results are not yet complete"
        elif not _is_pending_design_result(session, order_id):
            raise RuntimeError(f"Unable to retrieve design results: {last_message}")
        print(f"Waiting for design results... ({attempt + 1}/150) {last_message}")
        time.sleep(2)
    else:
        raise TimeoutError(f"Waiting for {service_type} design results timed out. Order ID: {order_id}，Last status: {last_message}")

    for item in csv_list:
        print(item.get("name"))
        for row in item.get("data") or []:
            print(row)
    result_file = Path(".\\json") / f"{service_type}_opt.json"
    result_file.write_text(
        json.dumps({"order_id": order_id, "service_param": service_param, "result": result},
            ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    dirname = service_type
    if service_type == "WideFreqMatch":
        dirname = f"{service_type}_{spec_param['input']}"
    png_dir = PNG_DIR / dirname
    png_dir.mkdir(parents=True, exist_ok=True)
    for item in result.get("tab_list") or []:
        if not item.get("url") or not item.get("name"):
            continue
        response = session.get(item["url"], headers={"User-Token": None}, timeout=60)
        response.raise_for_status()
        (png_dir / Path(item["name"]).name).write_bytes(response.content)

    choice = input("Enter Y to obtain design parameters; any other input cancels: ").strip().upper()
    if choice != "Y":
        return None
    download_list = result.get("download_list") or []
    download_item = next(
        (item for item in download_list if item.get("name") == download_name), None
    )
    if download_item is None:
        raise ValueError(f"Download file not found: {download_name}. Available files: {[item.get('name') for item in download_list]}")
    GDS_url = download_item.get("url")
    GDS_name = download_item["name"]
    if not GDS_url:
        response = session.post(
            "https://rfic-gpt.com/icprophet/order/download/add",
            json={"download_name": download_name, "order_id": order_id, "user_id": usrid},
            timeout=60
        )
        response.raise_for_status()
        data = response.json()
        if data.get("code") != 0:
            raise RuntimeError(f"GDS download request failed: {data.get('message')}")
        GDS_url = data["result"]["url"]
        GDS_name = data["result"].get("name") or download_name
    gds_dir = GDS_DIR / dirname
    gds_dir.mkdir(parents=True, exist_ok=True)
    response = session.get(GDS_url, headers={"User-Token": None}, timeout=60)
    response.raise_for_status()
    GDS_name = Path(GDS_name).name
    (gds_dir / GDS_name).write_bytes(response.content)
    print(f"GDS archive saved: {gds_dir / GDS_name}")
    return 0


def Inductor_design(
    session, frequency, Q, L, tech, layer_thickness, Inductor_Type, input_type,
    inductor_SRF="", L_max="", W_max="", download_name="inductor_all.zip"
):
    service_param = {
        "frequency": frequency, "Q": Q, "L": L,
        "inductor_SRF": inductor_SRF, "L_max": L_max, "W_max": W_max
    }
    spec_param = {
        "tech": tech, "layer_thickness": str(layer_thickness),
        "Inductor_Type": Inductor_Type, "input": input_type
    }
    return PassiveCircuit_design(
        session, "4e7010b773e14b2795cdfc32c1713222", "Inductor",
        service_param, spec_param, download_name
    )


def TCoil_design(
    session, frequency, L_pri, k, tech, layer_thickness, ter_angle, type, input_type,
    Q_pri="", tcoil_SRF="", terminal_l="", tap_l="", L_max="", W_max="",
    download_name="T-Coil_all.zip"
):
    service_param = {
        "frequency": frequency, "L_pri": L_pri, "k": k, "Q_pri": Q_pri,
        "tcoil_SRF": tcoil_SRF, "terminal_l": terminal_l, "tap_l": tap_l,
        "L_max": L_max, "W_max": W_max
    }
    spec_param = {
        "tech": tech, "layer_thickness": str(layer_thickness),
        "ter_angle": str(ter_angle), "type": type, "input": input_type
    }
    return PassiveCircuit_design(
        session, "0f7b18470b1b407991a38dd1ef510480", "TCoil",
        service_param, spec_param, download_name
    )


def Transformer_design(
    session, frequency, Q_pri, L_pri, Q_sec, L_sec, k, tech,
    layer_pri_thickness, layer_sec_thickness, Transformer_Type, input_type,
    SRF="", L_max="", W_max="", download_name="Transformer_all.zip"
):
    service_param = {
        "frequency": frequency, "Q_pri": Q_pri, "L_pri": L_pri,
        "Q_sec": Q_sec, "L_sec": L_sec, "k": k, "SRF": SRF,
        "L_max": L_max, "W_max": W_max
    }
    spec_param = {
        "tech": tech, "layer_pri_thickness": str(layer_pri_thickness),
        "layer_sec_thickness": str(layer_sec_thickness),
        "Transformer_Type": Transformer_Type, "input": input_type
    }
    return PassiveCircuit_design(
        session, "c12cb9bac8c940a1884e49676909e016", "Transformer",
        service_param, spec_param, download_name
    )


def WideFreqMatch_design(
    session, input_Zfreq, S11, IL, tech, layer_p_thickness, layer_s_thickness,
    input_type, IL_fluc="", L_max="", W_max="", download_name="Transformer_1.zip"
):
    if not isinstance(input_Zfreq, list) or not 1 <= len(input_Zfreq) <= 99:
        raise ValueError("input_Zfreq must be an array of 1 to 99 frequency points")
    previous_frequency = 0
    for row in input_Zfreq:
        if not isinstance(row, dict):
            raise ValueError("Each frequency point must be a JSON object")
        for key, low, high in [
            ("freq(GHz)", 0.5, 80), ("ZL_real", 0, 1000),
            ("ZL_imag", -1000, 1000), ("Zopt_real", 0, 1000),
            ("Zopt_imag", -1000, 1000)
        ]:
            try:
                value = float(row[key])
            except (KeyError, TypeError, ValueError):
                raise ValueError(f"Missing or invalid frequency-point field: {key}")
            if not low <= value <= high:
                raise ValueError(f"{key} is outside the range [{low}, {high}]")
        frequency = float(row["freq(GHz)"])
        if frequency <= previous_frequency:
            raise ValueError("Frequencies must be strictly increasing with no duplicates")
        previous_frequency = frequency
    spec_param = {
        "tech": tech, "layer_p_thickness": str(layer_p_thickness),
        "layer_s_thickness": str(layer_s_thickness), "input": input_type
    }
    service_param = {
        "input_Zfreq": input_Zfreq, "S11": S11, "IL": IL, "IL_fluc": IL_fluc,
        **spec_param, "L_max": L_max, "W_max": W_max
    }
    return PassiveCircuit_design(
        session, "fa34606a12284d359b52be630c92fca5", "WideFreqMatch",
        service_param, spec_param, download_name
    )


def _is_pending_design_result(session, order_id):
    response = session.post(
        "https://rfic-gpt.com/icprophet/order/result/status",
        json={"order_id": order_id, "user_id": usrid},
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 0:
        raise RuntimeError(f"Unable to query order status: {data.get('message')}")
    result = data.get("result") or {}
    if result.get("order_status") in (5, 6):
        raise RuntimeError(f"Design failed or was cancelled. Order ID: {order_id}; {data.get('message', '')}")
    return result.get("order_status") in (2, 7) or result.get("status") in (0, 1)
