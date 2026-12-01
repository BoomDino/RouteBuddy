# CabPool

CabPool is an offline Python terminal app for sharing cabs from Bennett University. It groups riders who choose the same destination and departure time, then splits the fare evenly.

See the [project documentation](DOCUMENTATION.md) for architecture diagrams, workflow flowcharts, the data model, algorithm details, and verification scenarios.

## Run

Install Python 3.8 or newer and open a terminal in the project folder. On macOS or Linux, run:

```bash
python3 cabpool_5_methods.py
```

On Windows, run `py -3 cabpool_5_methods.py`.

## Use the menu

1. **Add ride request.** Enter your name, a destination from the offline catalog, and a 24-hour departure time such as `08:30`. You can enter the destination by name or catalog number.
2. **View requests.** Review the rides entered so far.
3. **Match and show results.** See cab groups, fares, and unmatched riders.

Choose **0** to exit. Requests are saved automatically to `requests.csv` beside the script after each successful addition and restored on the next run. Closing the terminal does not erase saved entries.

## Matching and fares

CabPool ignores spaces and letter case when looking up a destination. It checks destinations already entered saved or newly entered requests before searching the bundled 1,000-place list.

Riders going to the same destination at the exact same time can share a cab, with up to four passengers per cab. For example, two riders going to Noida at `08:30` can share, while a rider leaving at `08:31` needs a match at that time.

The cab fare is **₹10 per kilometre**. A 20 km trip costs ₹200, or ₹50 each with four passengers.

## Files

- [cabpool_5_methods.py](cabpool_5_methods.py) contains the menu, lookup, matching, and fare functions.
- [places_within_400_km_of_bennett_university.txt](places_within_400_km_of_bennett_university.txt) lists one destination and its road distance per line. The line number is the catalog number.

## Distance lookup and attribution

Catalog distances are estimates for a mapped destination point, calculated from the campus transport-road coordinates (28.449532, 77.581288) using OSRM driving distances. Destination points were matched against [Geofabrik's OpenStreetMap extracts for India](https://download.geofabrik.de/asia/india.html). The Aligarh and Moradabad airport reference points come from [AAI’s Aligarh chart](https://aim-india.aai.aero.in/eaip/eaip-v2-01-2026/eAIP/VIAH%20-ADC.pdf) and [AAI’s Moradabad supplement](https://aim-india.aai.aero/eaip-v2-06-2024/pdf/SUPs/SUP2024/AIPS_2024_164.pdf). Distances may vary by entrance and route, and can exceed the catalog's 400 km geographic radius.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Catalog routing by [OSRM](https://project-osrm.org/).

## License

No license has been specified yet.

## Saved requests

The app loads `requests.csv` at startup and saves each new request before confirming it. This local file is ignored by Git. Older CSV files are supported; legacy flexibility and distance-source columns are ignored because matching still uses exact departure times.

Writes replace the file atomically. If saving fails, the new request is not added. If the saved file is unreadable or malformed, startup stops without overwriting it; correct the file or move it aside before restarting. To start fresh, close the program and rename or remove `requests.csv`. Run only one instance at a time, as concurrent writers are not coordinated. Requests have no date or automatic expiry, so retained entries continue to participate in matching.

Run the persistence checks with `python3 -m unittest discover -s tests -v`.
