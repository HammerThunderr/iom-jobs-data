"""Jersey Met forecast, tide times and weather warnings (Government of
Jersey) into docs/weather.json."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

BASE = "https://prodgojweatherstorage.blob.core.windows.net/data/"
KEEP = ["summary", "morningDescripiton", "afternoonDescripiton", "nightDescripiton", "rainProbMorning",
        "rainProbAfternoon", "rainProbEvening", "windDescription", "windDirection", "windSpeedMPH", "windSpeed",
        "dayToolTip", "iconMorningToolTip", "iconAfternoonToolTip", "iconEveningToolTip", "dayName",
        "maxTemp", "minTemp", "uvIndex", "sunRise", "sunSet", "frost", "visibility"]


def main():
    f = common.get(BASE + "jerseyForecast.json")
    if not f:
        raise SystemExit("forecast unavailable")
    fc = f.json()
    tides = []
    t = common.get(BASE + "JerseyTide5Day.json")
    if t:
        for d in t.json():
            tides.append({
                "date": d["Date"][:10],
                "label": d.get("formattedDate", ""),
                "tides": [{"time": x["Time"], "height": float(x["Height"]), "type": x["highLowShort"]} for x in d.get("TideTimes", [])],
            })
    warnings = []
    w = common.get(BASE + "JerseyWarningStatusXML.json")
    if w:
        wj = w.json()
        if wj.get("warningEnabled"):
            for key, val in wj.items():
                if key.endswith("Data") and isinstance(val, dict):
                    warnings.append({
                        "type": val.get("WarningType") or key.replace("Data", ""),
                        "colour": (val.get("Colour") or "").title(),
                        "issued": val.get("Issued") or "",
                        "message": val.get("WarningMessage") or "",
                        "impacts": val.get("Impacts") or [],
                    })
    common.write_json("weather.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "source": "Jersey Met (Government of Jersey)",
        "sourceUrl": "https://www.gov.je/weather/",
        "now": {"temp": fc.get("currentTemprature"), "issued": fc.get("issuetime"), "date": fc.get("forecastDate")},
        "days": [{k: d.get(k) for k in KEEP} for d in fc.get("forecastDay", [])],
        "tides": tides,
        "warnings": warnings,
    }, min_items=1, key="days")


if __name__ == "__main__":
    main()
