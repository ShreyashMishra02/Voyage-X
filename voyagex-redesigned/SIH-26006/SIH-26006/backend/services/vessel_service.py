from backend.database.repository import get_data, DataRepository


def get_vessels():
    data = get_data()

    return data.vessels[
        [
            "vessel_type",
            "capacity_dwt",
            "draft_m",
            "loa_m",
            "beam_m",
            "daily_cost_usd",
            "grain_capacity_m3",
        ]
    ].to_dict(orient="records")


def get_vessel(vessel_type: str):
    data = get_data()

    vessels = data.vessels[
        data.vessels["vessel_type"].str.lower() == vessel_type.lower()
    ]

    if vessels.empty:
        return None

    return vessels.iloc[0][
        [
            "vessel_type",
            "capacity_dwt",
            "draft_m",
            "loa_m",
            "beam_m",
            "daily_cost_usd",
            "grain_capacity_m3",
        ]
    ].to_dict()
