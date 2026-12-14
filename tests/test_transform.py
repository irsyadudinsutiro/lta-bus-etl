import pandas as pd
from transform import transform


def make_bus(
    arrival="2026-12-08T22:48:39+08:00", monitored=1, lat="1.43", lon="103.83"
):
    if arrival == "":
        return {
            k: ""
            for k in [
                "OriginCode",
                "DestinationCode",
                "EstimatedArrival",
                "Monitored",
                "Latitude",
                "Longitude",
                "VisitNumber",
                "Load",
                "Feature",
                "Type",
            ]
        }
    return {
        "OriginCode": "59009",
        "DestinationCode": "59009",
        "EstimatedArrival": arrival,
        "Monitored": monitored,
        "Latitude": lat,
        "Longitude": lon,
        "VisitNumber": "1",
        "Load": "SEA",
        "Feature": "WAB",
        "Type": "SD",
    }


def make_data(buses):
    return {
        "BusStopCode": "59141",
        "Services": [
            {
                "ServiceNo": "171",
                "Operator": "TTS",
                "NextBus": buses[0],
                "NextBus2": buses[1],
                "NextBus3": buses[2],
            }
        ],
    }


def test_empty_stop_returns_empty_dataframe():
    result = transform({"BusStopCode": "00000", "Services": []})
    assert result.empty


def test_three_buses_give_three_rows():
    data = make_data([make_bus(), make_bus(), make_bus()])
    assert len(transform(data)) == 3


def test_missing_third_bus_is_dropped():
    data = make_data([make_bus(), make_bus(), make_bus(arrival="")])
    result = transform(data)
    assert len(result) == 2
    assert list(result["bus_order"]) == [1, 2]


def test_untracked_bus_has_null_coordinates():
    data = make_data(
        [make_bus(monitored=0, lat="0.0", lon="0.0"), make_bus(), make_bus()]
    )
    result = transform(data)
    first = result[result["bus_order"] == 1].iloc[0]
    assert pd.isna(first["Latitude"])
    assert pd.isna(first["Longitude"])


def test_ids_stay_strings():
    result = transform(make_data([make_bus(), make_bus(), make_bus()]))
    assert result["ServiceNo"].iloc[0] == "171"
