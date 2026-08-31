from backend.database.repository import get_data, DataRepository


def get_cargo_types():
    data = get_data()

    return data.cargo_types[
        [
            "cargo_type",
            "stowage_factor_m3_per_ton",
            "density_class",
            "rate_index",
        ]
    ].to_dict(orient="records")


def get_cargo_type(cargo_type: str):
    data = get_data()

    cargo = data.cargo_types[
        data.cargo_types["cargo_type"].str.lower() == cargo_type.lower()
    ]

    if cargo.empty:
        return None

    return cargo.iloc[0][
        [
            "cargo_type",
            "stowage_factor_m3_per_ton",
            "density_class",
            "rate_index",
        ]
    ].to_dict()
