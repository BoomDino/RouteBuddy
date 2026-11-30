# CabPool

CabPool is a command-line prototype that groups hostel students travelling to the same destination around the same time. It uses overlapping time-flexibility windows, road distances from Bennett University, and a Rs. 10/km fare to estimate each passenger's share.

## Features

- Collects and validates names, destinations, departure times, and flexibility windows up to 360 minutes.
- Groups compatible requests by destination, with a default capacity of four passengers.
- Uses bundled road-distance estimates from Bennett University for all 1,000 catalog destinations.
- Accepts manual road distances for places outside the catalog.
- Calculates each passenger's share at Rs. 10/km and estimated savings against solo rides.
- Saves ride requests to `requests.csv` and matching results to `results.json`.

## Requirements

Python 3.8 or newer. The project uses only the Python standard library.

## Run

```bash
python cabpool_5_methods.py
```

Choose **1. Add ride request** to enter requests, then **3. Match and show results** to form cab groups. Enter a place name from `places_within_400_km_of_bennett_university.txt`, or its list number. CabPool reads its road distance from the list. For places outside the catalog, it asks for a manual road distance. Time windows can cross midnight. Existing requests are loaded from `requests.csv` when the program starts.

The origin is Bennett University, Greater Noida. Fares are calculated as `distance in km × Rs. 10`, then divided evenly among passengers. Cab capacity is four.

## How matching works

Requests are grouped by destination and sorted by preferred departure time. The matcher starts with the earliest request, then adds requests whose time windows overlap the group's common window until the cab is full or no compatible request remains. The suggested departure is the midpoint of the final shared window. Requests that cannot be grouped are listed as unmatched.

## Project context

CabPool was proposed as a way to reduce separate cab bookings and simplify coordination before semester breaks. The prototype focuses on request validation, greedy matching, fare calculation, local file storage, and readable results.

## Files

- `cabpool_5_methods.py` — the command-line application
- `places_within_400_km_of_bennett_university.txt` — the 1,000-place destination list with road distances in kilometres
- `index.html` — project landing page
- `requests.csv` and `results.json` — generated at runtime in the current directory
- `distance_cache.json` — map matches and road distances cached beside the program

## Distance lookup and attribution

Each numbered row ends with ` | <distance> km` or ` | ~<distance> km`. Catalog distances are estimates for a mapped destination point, calculated from the campus transport-road coordinates (28.449532, 77.581288) using OSRM driving distances. Destination points were matched against [Geofabrik's OpenStreetMap extracts for India](https://download.geofabrik.de/asia/india.html). The Aligarh and Moradabad airport reference points come from [AAI’s Aligarh chart](https://aim-india.aai.aero.in/eaip/eaip-v2-01-2026/eAIP/VIAH%20-ADC.pdf) and [AAI’s Moradabad supplement](https://aim-india.aai.aero/eaip-v2-06-2024/pdf/SUPs/SUP2024/AIPS_2024_164.pdf). The tilde marks one of 196 whole-kilometre approximations based on a nearby mapped point, such as a station, neighbourhood, or town centre. CabPool identifies those estimates when displaying the distance and uses them for fares. Distances may vary by entrance and route, and can exceed the catalog's 400 km geographic radius. A numeric catalog entry works offline.

For a legacy catalog entry without a distance, CabPool tries Nominatim geocoding followed by OSRM routing and caches successful results. Enter a road distance manually if a route is unavailable or the destination is outside the catalog. Previously saved ride requests keep their recorded distances.

The public Nominatim and OSRM demo services are rate-limited and best-effort. CabPool spaces map requests and caches results. To change providers without editing the code, set `CABPOOL_GEOCODER_URL` to a compatible Nominatim search endpoint and `CABPOOL_ROUTER_URL` to a compatible OSRM driving route endpoint. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright); geocoding by [Nominatim](https://nominatim.org/); routing by [OSRM](https://project-osrm.org/).

## License

No license has been specified yet.
