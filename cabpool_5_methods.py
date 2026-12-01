"""
CabPool - Station/Airport Cab-Pool Matcher

  1. take_input()         - Input and Validation
  2. match_requests()     - Matching Engine (greedy grouping)
  3. calculate_fares()    - Fare Calculator
  4. display_results()    - Output Display

Run:  python cabpool_5_methods.py
"""

import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PLACES_FILE = os.path.join(SCRIPT_DIR, "places_within_400_km_of_bennett_university.txt")
ORIGIN_NAME = "Bennett University, Greater Noida"
FARE_PER_KM = 10
MINUTES_PER_DAY = 24 * 60


def normalize_place(text):
    """Remove spaces and lowercase the place name."""
    return text.replace(" ", "").lower()


def load_places():
    """Read the catalog into a dictionary keyed by line number."""
    catalog = {}
    with open(PLACES_FILE, encoding="utf-8") as file:
        for number, line in enumerate(file, start=1):
            name, distance = line.strip().split(" | ")
            distance_km = float(distance.split()[0])
            catalog[number] = {
                "number": number,
                "name": name,
                "distance_km": distance_km,
            }

    if len(catalog) != 1000:
        raise ValueError(f"Expected 1,000 places in {PLACES_FILE}, found {len(catalog)}")
    return catalog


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
        self.catalog = load_places()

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

    def resolve_destination(self, destination):
        """Find the destination in this session or the offline catalog."""
        query = normalize_place(destination)
        for request in self.requests:
            same_name = query == normalize_place(request["destination"])
            same_input = query == request.get("destination_input")
            if same_name or same_input:
                return request["destination"], request["distance_km"], request["distance_source"]

        place = self.choose_catalog_place(destination)
        if place is None:
            return None

        source = "catalog (OpenStreetMap route)"
        name = place["name"]
        distance = place["distance_km"]
        print(f"Distance from {ORIGIN_NAME} to {name}: {distance:.1f} km.")
        return name, distance, source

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
            destination_input = input("Destination (catalog name or number): ").strip()
            result = self.resolve_destination(destination_input)
            if result is not None:
                destination, distance_km, distance_source = result
                break
            print("  ! Place not found. Enter a destination from the catalog.")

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
    print("Road distances from the offline catalog. "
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
