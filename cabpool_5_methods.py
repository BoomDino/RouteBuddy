"""
CabPool - Station/Airport Cab-Pool Matcher

  1. take_input()         - Input and Validation
  2. match_requests()     - Matching Engine (greedy grouping)
  3. calculate_fares()    - Fare Calculator
  4. display_results()    - Output Display

Run:  python cabpool_5_methods.py
"""

import json
import os
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PLACES_FILE = os.path.join(SCRIPT_DIR, "places_within_400_km_of_bennett_university.txt")
DISTANCE_CACHE_FILE = os.path.join(SCRIPT_DIR, "distance_cache.json")
ORIGIN_NAME = "Bennett University, Greater Noida"
ORIGIN_LATITUDE = 28.449532
ORIGIN_LONGITUDE = 77.581288
FARE_PER_KM = 10
MINUTES_PER_DAY = 24 * 60
APPROXIMATE_DISTANCE_SOURCE = "catalog approximation (nearby point)"
OSRM_ROUTE_URL = os.environ.get(
    "CABPOOL_ROUTER_URL", "https://router.project-osrm.org/route/v1/driving"
)
NOMINATIM_URL = os.environ.get(
    "CABPOOL_GEOCODER_URL", "https://nominatim.openstreetmap.org/search"
)
_last_map_request = 0


def normalize_place(text):
    """Remove spaces and lowercase the place name."""
    return text.replace(" ", "").lower()


def wait_for_map_service():
    """Keep requests to the public geocoder/router within their demo limits."""
    global _last_map_request
    wait = 1.1 - (time.monotonic() - _last_map_request)
    if wait > 0:
        time.sleep(wait)
    _last_map_request = time.monotonic()


def get_json(url):
    wait_for_map_service()
    request = Request(url, headers={
        "User-Agent": "CabPool/1.0 (student cab-pooling project)",
        "Accept": "application/json",
    })
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def load_places():
    """Read numbered places and any precomputed road distances."""
    places = []
    current_section = "Places"

    with open(PLACES_FILE, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line.startswith("--") and line.endswith("--"):
                heading = line[2:-2].strip()
                if heading.strip("- "):
                    current_section = heading
                continue

            number_text, _, details = line.partition(".")
            if not number_text.isdecimal() or len(number_text) > 4:
                continue
            if not details or not details[0].isspace():
                continue
            number = int(number_text)
            if not 1 <= number <= 1000:
                continue

            details = details.lstrip()
            # Section headings end in a range such as (1 - 16).
            title, opening_bracket, last_part = details.rpartition("(")
            if opening_bracket and last_part.endswith(")"):
                first, dash, last = last_part[:-1].partition("-")
                if dash and first.strip().isdecimal() and last.strip().isdecimal():
                    current_section = title.rstrip()
                    continue

            name, separator, distance = details.partition(" | ")
            distance_km = None
            approximate = False
            if separator and distance != "unverified":
                value = distance
                if value.startswith("~"):
                    approximate = True
                    value = value[1:]
                number_text, space, unit = value.partition(" ")
                whole, dot, fraction = number_text.partition(".")
                if (not space or unit != "km" or not whole.isdecimal()
                        or (dot and not fraction.isdecimal())):
                    raise ValueError(f"Invalid catalog distance for place {number}")
                distance_km = float(number_text)

            places.append({
                "number": number,
                "name": name,
                "distance_km": distance_km,
                "approximate": approximate,
                "section": current_section,
            })
    if len(places) != 1000:
        raise ValueError(f"Expected 1,000 places in {PLACES_FILE}, found {len(places)}")
    return places


def to_minutes(text):
    """Convert a 24-hour HH:MM time to minutes after midnight."""
    text = text.strip()
    if len(text) != 5 or text[2] != ":":
        return None

    hours = text[:2]
    minutes = text[3:]
    if not hours.isdecimal() or not minutes.isdecimal():
        return None

    hours = int(hours)
    minutes = int(minutes)
    if hours > 23 or minutes > 59:
        return None
    return hours * 60 + minutes


def to_str(minutes):
    """Minutes after midnight -> 'HH:MM'."""
    minutes = int(round(minutes)) % MINUTES_PER_DAY
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


class CabPool:
    def __init__(self, capacity=4, fare_per_km=FARE_PER_KM):
        self.capacity = capacity
        self.fare_per_km = fare_per_km
        self.requests = []
        self.cabs = []
        self.unmatched = []
        self.places = load_places()
        self.catalog = {}
        for place in self.places:
            self.catalog[place["number"]] = place
        try:
            with open(DISTANCE_CACHE_FILE, encoding="utf-8") as file:
                self.distance_cache = json.load(file)
        except (OSError, json.JSONDecodeError):
            self.distance_cache = {}

    def choose_catalog_place(self, destination):
        """Return the selected catalog place, or None when it is not listed."""
        query = normalize_place(destination)
        if not query:
            return None
        if query.isdecimal():
            place_number = int(query)
            if place_number in self.catalog:
                return self.catalog[place_number]

        exact_matches = []
        partial_matches = []
        for place in self.catalog.values():
            name = place["name"]
            full_name = normalize_place(name)
            short_name = normalize_place(name.split(",", 1)[0])
            if query == full_name or query == short_name:
                exact_matches.append(place)
            elif query in full_name:
                partial_matches.append(place)
        matches = exact_matches or partial_matches
        if len(matches) == 1:
            return matches[0]
        if not matches or len(matches) > 8:
            return None

        print("Matching places in the Bennett University list:")
        for index, place in enumerate(matches, 1):
            print(f"  {index}. {place['name']}")
        while True:
            choice = input("Choose a place number, or press Enter if none match: ").strip()
            if not choice:
                return None
            if choice.isdecimal() and 1 <= int(choice) <= len(matches):
                return matches[int(choice) - 1]
            print("  ! Choose one of the listed numbers or press Enter.")

    def route_distance(self, place):
        """Return the road distance from Bennett to a catalog place in km."""
        if place.get("distance_km") is not None:
            if place.get("approximate"):
                return place["distance_km"], APPROXIMATE_DISTANCE_SOURCE
            return place["distance_km"], "catalog (OpenStreetMap route)"

        cache_key = place["name"]
        if cache_key in self.distance_cache:
            cached = self.distance_cache[cache_key]
            print(f"  Map location: {cached.get('map_match', place['name'])}")
            return cached["distance_km"], "OpenStreetMap route (cached)"

        search_url = NOMINATIM_URL + "?" + urlencode({
            "q": place["name"] + ", India",
            "format": "jsonv2",
            "limit": 1,
        })
        matches = get_json(search_url)
        if not matches:
            raise ValueError("the place could not be found on the map")

        latitude = float(matches[0]["lat"])
        longitude = float(matches[0]["lon"])
        route_url = (
            f"{OSRM_ROUTE_URL}/{ORIGIN_LONGITUDE},{ORIGIN_LATITUDE};"
            f"{longitude},{latitude}?overview=false"
        )
        route_result = get_json(route_url)
        if route_result.get("code") != "Ok" or not route_result.get("routes"):
            raise ValueError("no driving route was returned")

        distance_km = round(route_result["routes"][0]["distance"] / 1000, 1)
        self.distance_cache[cache_key] = {
            "distance_km": distance_km,
            "latitude": latitude,
            "longitude": longitude,
            "map_match": matches[0].get("display_name", place["name"]),
        }
        try:
            with open(DISTANCE_CACHE_FILE, "w", encoding="utf-8") as file:
                json.dump(self.distance_cache, file, indent=2, ensure_ascii=False)
        except OSError:
            print("  Could not save the map cache; the distance is still available.")
        print(f"  Map location: {self.distance_cache[cache_key]['map_match']}")
        return distance_km, "OpenStreetMap route"

    @staticmethod
    def ask_manual_distance(destination):
        """Ask for the road distance when the place is not in the supplied list."""
        while True:
            value = input(
                f"Road distance from {ORIGIN_NAME} to {destination} in km: "
            ).strip()
            try:
                distance = float(value)
            except ValueError:
                distance = -1
            if distance >= 0:
                return round(distance, 1), "manually entered"
            print("  ! Enter a non-negative distance in kilometres.")

    def resolve_destination(self, destination):
        """Use routed distance for catalog places and manual distance otherwise."""
        query = normalize_place(destination)
        for request in self.requests:
            same_name = query == normalize_place(request["destination"])
            same_input = query == request.get("destination_input")
            if same_name or same_input:
                return request["destination"], request["distance_km"], request["distance_source"]

        place = self.choose_catalog_place(destination)
        if place is None:
            print("Place not found in the supplied list; use its road distance manually.")
            distance_km, source = self.ask_manual_distance(destination)
            return destination, distance_km, source

        canonical_name = place["name"]
        try:
            distance_km, source = self.route_distance(place)
        except (OSError, ValueError, KeyError) as error:
            print(f"Could not calculate the map route ({error}).")
            distance_km, source = self.ask_manual_distance(canonical_name)
        qualifier = "Distance"
        if place.get("approximate"):
            qualifier = "Approximate distance"
        print(f"{qualifier} from Bennett University to {canonical_name}: {distance_km:.1f} km.")
        return canonical_name, distance_km, source

    # METHOD 1: Input and Validation
    def take_input(self):
        """Ask for one ride request, validate every field, and store it."""
        print("\n--- New ride request ---")

        while True:
            name = input("Name: ").strip()
            if name and all(c.isalpha() or c in " .'-" for c in name):
                break
            print("  ! Enter a valid name (letters only).")

        while True:
            destination_input = " ".join(input("Destination: ").split())
            if len(destination_input) >= 2:
                break
            if destination_input.isdecimal() and int(destination_input) > 0:
                break
            print("  ! Enter a valid destination.")

        destination, distance_km, distance_source = self.resolve_destination(destination_input)

        while True:
            time = to_minutes(input("Preferred departure time (24-hour HH:MM): "))
            if time is not None:
                break
            print("  ! Invalid time format.")

        while True:
            answer = input("Time flexibility in minutes (0-360): ").strip()
            if answer.isdecimal():
                flex = int(answer)
                if flex <= 360:
                    break
            print("  ! Enter a whole number between 0 and 360.")

        name = name.title()
        self.requests.append({
            "name": name,
            "destination": destination,
            "destination_input": normalize_place(destination_input),
            "distance_km": distance_km,
            "distance_source": distance_source,
            "time": time,
            "flex": flex,
        })
        print(f"Request added for {name}.")

    # METHOD 2: Matching Engine (greedy grouping)
    def match_requests(self):
        """Group students by destination and overlapping time windows."""
        self.cabs = []
        self.unmatched = []

        by_destination = {}
        for request in self.requests:
            destination = normalize_place(request["destination"])
            if destination not in by_destination:
                by_destination[destination] = []
            by_destination[destination].append(request)

        for destination in sorted(by_destination):
            pending = sorted(by_destination[destination], key=lambda request: request["time"])

            while pending:
                anchor = pending.pop(0)
                members = [anchor]
                low = anchor["time"] - anchor["flex"]
                high = anchor["time"] + anchor["flex"]
                leftover = []

                for request in pending:
                    if len(members) >= self.capacity:
                        leftover.append(request)
                        continue

                    request_low = request["time"] - request["flex"]
                    request_high = request["time"] + request["flex"]
                    best_window = None
                    best_length = -1

                    # Shifting by a day lets 11:50 PM match with 12:10 AM.
                    for day_shift in (-MINUTES_PER_DAY, 0, MINUTES_PER_DAY):
                        overlap_low = max(low, request_low + day_shift)
                        overlap_high = min(high, request_high + day_shift)
                        if overlap_low > overlap_high:
                            continue
                        overlap_length = overlap_high - overlap_low
                        if overlap_length > best_length:
                            best_window = (overlap_low, overlap_high)
                            best_length = overlap_length

                    if best_window is None:
                        leftover.append(request)
                    else:
                        members.append(request)
                        low, high = best_window
                pending = leftover

                if len(members) == 1:
                    self.unmatched.append(anchor)
                else:
                    self.cabs.append({
                        "destination": anchor["destination"],
                        "distance_km": anchor["distance_km"],
                        "distance_source": anchor.get("distance_source", "unknown"),
                        "departure": (low + high) / 2,
                        "window": (low, high),
                        "passengers": members,
                    })

        self.cabs.sort(key=lambda cab: (cab["destination"].lower(), cab["departure"]))

    # METHOD 3: Fare Calculator
    def calculate_fares(self):
        """Calculate distance-based cab fares and savings for each pooled group."""
        total_saved = 0
        for cab in self.cabs:
            passenger_count = len(cab["passengers"])
            cab_fare = cab["distance_km"] * self.fare_per_km
            per_person = cab_fare / passenger_count
            cab["cab_fare"] = cab_fare
            cab["per_person"] = per_person
            cab["saved_per_person"] = cab_fare - per_person
            solo_total = cab_fare * passenger_count
            cab["saved_total"] = solo_total - cab_fare
            total_saved += cab["saved_total"]
        return total_saved

    # METHOD 4: Output Display
    def display_results(self):
        """Print every cab, unmatched students, and total savings."""
        print("\n" + "=" * 58)
        print("CABPOOL RESULTS")
        print("=" * 58)

        total_saved = 0
        for index, cab in enumerate(self.cabs, 1):
            names = ", ".join(passenger["name"] for passenger in cab["passengers"])
            print(f"\nCab {index} -> {cab['destination']}")
            print(f"  Road distance : {cab['distance_km']:.1f} km "
                  f"(Rs. {self.fare_per_km}/km; {cab['distance_source']})")
            print(f"  Departure     : {to_str(cab['departure'])} "
                  f"(window {to_str(cab['window'][0])} - {to_str(cab['window'][1])})")
            print(f"  Passengers    : {names}")
            print(f"  Cab fare      : Rs. {cab['cab_fare']:.2f}")
            print(f"  Fare per head : Rs. {cab['per_person']:.2f} "
                  f"(saves Rs. {cab['saved_per_person']:.2f} each)")
            total_saved += cab["saved_total"]

        if not self.cabs:
            print("\nNo pooled cabs could be formed.")

        print("\n" + "-" * 58)
        if self.unmatched:
            print("Unmatched students:")
            for request in self.unmatched:
                print(f"  - {request['name']} -> {request['destination']} at "
                      f"{to_str(request['time'])} (+/- {request['flex']} min)")
        else:
            print("Unmatched students: none")
        print("-" * 58)
        print(f"Total savings vs. solo cabs: Rs. {total_saved:.2f}")
        print("=" * 58)


def main():
    app = CabPool()
    print("Welcome to CabPool!")
    print("Road distances from the catalog or map lookup. "
          "Map data © OpenStreetMap contributors.")

    while True:
        print("\n1. Add ride request")
        print("2. View requests")
        print("3. Match and show results")
        print("0. Exit")
        choice = input("Choose: ").strip()

        if choice == "1":
            app.take_input()
        elif choice == "2":
            if not app.requests:
                print("No requests yet.")
            for index, request in enumerate(app.requests, 1):
                distance = request.get("distance_km")
                distance_text = "distance pending"
                if distance is not None:
                    distance_text = f"{distance:.1f} km"
                    if request.get("distance_source") == APPROXIMATE_DISTANCE_SOURCE:
                        distance_text = "~" + distance_text
                print(f"{index}. {request['name']:<12} {request['destination']:<24} "
                      f"{distance_text:>15}  {to_str(request['time'])}  "
                      f"+/- {request['flex']} min")
        elif choice == "3":
            if not app.requests:
                print("No requests to match.")
                continue
            app.match_requests()
            app.calculate_fares()
            app.display_results()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting CabPool.")
