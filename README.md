# CabPool

[Project landing page](https://boomdino.github.io/RouteBuddy/)

CabPool is a command-line prototype that groups hostel students travelling to the same destination at the same departure time. It uses offline road distances from Bennett University and a ₹10/km fare to estimate each passenger's share.

## Features

- Collects and validates names, destinations, and departure times.
- Groups requests by destination and exact departure time, with up to four passengers per cab.
- Uses bundled road-distance estimates from Bennett University for all 1,000 catalog destinations.
- Calculates each passenger's share at Rs. 10/km and estimated savings against solo rides.
- Keeps ride requests and matching results in memory for the current session.

## Requirements

Python 3.8 or newer. The project uses only the Python standard library.

## Run

```bash
python3 cabpool_5_methods.py
```

On Windows, use `py -3 cabpool_5_methods.py`.

Choose **1. Add ride request** to enter requests, then **3. Match and show results** to form cab groups. Use **2. View requests** to review this session and **0. Exit** to close the program. Enter a departure time in 24-hour `HH:MM` format, such as `08:30` or `18:45`.

CabPool removes spaces and lowercases destination names for lookup. It first checks ride requests from the current session and reuses the destination and distance if it finds a match. Otherwise, it searches the 1,000-place catalog. You can also enter a catalog number. If the destination is outside the catalog, CabPool asks you to choose a listed place. Each run starts with an empty request list.

The origin is Bennett University, Greater Noida. Fares are calculated as `distance in km × Rs. 10`, then divided evenly among passengers. Cab capacity is four.

## How matching works

Requests with the same destination and departure time are grouped together. Each cab holds up to four passengers. Anyone left without another passenger at that destination and time is listed as unmatched.

## Project context

CabPool was proposed as a way to reduce separate cab bookings and simplify coordination before semester breaks. The prototype focuses on request validation, exact-time matching, fare calculation, and readable results.

## Files

- `index.html` — GitHub Pages landing page
- `cabpool_5_methods.py` — the command-line application
- `places_within_400_km_of_bennett_university.txt` — the 1,000-place destination list with road distances in kilometres

## Distance lookup and attribution

Each line contains one destination. Its line number is also its catalog number. Every line ends with ` | <distance> km`. Catalog distances are estimates for a mapped destination point, calculated from the campus transport-road coordinates (28.449532, 77.581288) using OSRM driving distances. Destination points were matched against [Geofabrik's OpenStreetMap extracts for India](https://download.geofabrik.de/asia/india.html). The Aligarh and Moradabad airport reference points come from [AAI’s Aligarh chart](https://aim-india.aai.aero.in/eaip/eaip-v2-01-2026/eAIP/VIAH%20-ADC.pdf) and [AAI’s Moradabad supplement](https://aim-india.aai.aero/eaip-v2-06-2024/pdf/SUPs/SUP2024/AIPS_2024_164.pdf). CabPool uses each stored distance directly for display and fare calculations. Distances may vary by entrance and route, and can exceed the catalog's 400 km geographic radius. The program reads all distances offline.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Catalog routing by [OSRM](https://project-osrm.org/).

## License

No license has been specified yet.
