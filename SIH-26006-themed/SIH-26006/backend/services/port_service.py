from backend.database.supabase_client import supabase


def create_port(data):

    if supabase is None:
        return {
            "port_id": 1,
            **data.model_dump(),
        }

    response = (
        supabase
        .table("ports")
        .insert(data.model_dump())
        .execute()
    )

    return response.data[0]


def get_all_ports():

    if supabase is None:
        return []

    response = (
        supabase
        .table("ports")
        .select("*")
        .execute()
    )

    return response.data


def get_port(port_id: int):

    if supabase is None:
        return None

    response = (
        supabase
        .table("ports")
        .select("*")
        .eq("port_id", port_id)
        .execute()
    )

    if not response.data:
        return None

    return response.data[0]