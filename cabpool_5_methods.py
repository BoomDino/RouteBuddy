"""
CabPool - Station/Airport Cab-Pool Matcher

Run:  python cabpool_5_methods.py
"""

import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PLACES_FILE = os.path.join(SCRIPT_DIR, "places_within_400_km_of_bennett_university.txt")
ORIGIN_NAME = "Bennett University, Greater Noida"
FARE_PER_KM = 10
CAB_CAPACITY = 4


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
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def choose_catalog_place(destination, catalog):
    """Return the selected catalog place, or None when it is not listed."""
    query = normalize_place(destination)
    if not query:
        return None
    if query.isdecimal():
        place_number = int(query)
        if place_number in catalog:
            return catalog[place_number]

    exact_matches = []
    partial_matches = []
    for place in catalog.values():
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

def resolve_destination(destination, requests, catalog):
    """Find the destination in this session or the offline catalog."""
    query = normalize_place(destination)
    for request in requests:
        same_name = query == normalize_place(request["destination"])
        same_input = query == request.get("destination_input")
        if same_name or same_input:
            return request["destination"], request["distance_km"]

    place = choose_catalog_place(destination, catalog)
    if place is None:
        return None

    name = place["name"]
    distance = place["distance_km"]
    print(f"Distance from {ORIGIN_NAME} to {name}: {distance:.1f} km.")
    return name, distance


def take_input(requests, catalog):
    """Ask for one ride request, validate every field, and store it."""
    print("\n--- New ride request ---")

    while True:
        name = input("Name: ").strip()
        if name and all(c.isalpha() or c in " .'-" for c in name):
            break
        print("  ! Enter a valid name (letters only).")

    while True:
        destination_input = input("Destination (catalog name or number): ").strip()
        result = resolve_destination(destination_input, requests, catalog)
        if result is not None:
            destination, distance_km = result
            break
        print("  ! Place not found. Enter a destination from the catalog.")

    while True:
        time = to_minutes(input("Departure time (24-hour HH:MM): "))
        if time is not None:
            break
        print("  ! Invalid time format.")

    name = name.title()
    requests.append({
        "name": name,
        "destination": destination,
        "destination_input": normalize_place(destination_input),
        "distance_km": distance_km,
        "time": time,
    })
    print(f"Request added for {name}.")


def match_requests(requests):
    """Group students with the same destination and departure time."""
    cabs = []
    unmatched = []
    groups = {}

    for request in requests:
        destination = normalize_place(request["destination"])
        key = (destination, request["time"])
        if key not in groups:
            groups[key] = []
        groups[key].append(request)

    for key in sorted(groups):
        group = groups[key]
        for start in range(0, len(group), CAB_CAPACITY):
            passengers = group[start:start + CAB_CAPACITY]
            first = passengers[0]
            if len(passengers) == 1:
                unmatched.append(first)
            else:
                cabs.append({
                    "destination": first["destination"],
                    "distance_km": first["distance_km"],
                    "departure": first["time"],
                    "passengers": passengers,
                })

    return cabs, unmatched


def calculate_fares(cabs):
    """Calculate distance-based cab fares and savings for each pooled group."""
    total_saved = 0
    for cab in cabs:
        passenger_count = len(cab["passengers"])
        cab_fare = cab["distance_km"] * FARE_PER_KM
        per_person = cab_fare / passenger_count
        cab["cab_fare"] = cab_fare
        cab["per_person"] = per_person
        cab["saved_per_person"] = cab_fare - per_person
        solo_total = cab_fare * passenger_count
        total_saved += solo_total - cab_fare
    return total_saved


def display_results(cabs, unmatched, total_saved):
    """Print every cab, unmatched students, and total savings."""
    print("\n" + "=" * 58)
    print("CABPOOL RESULTS")
    print("=" * 58)

    for index, cab in enumerate(cabs, 1):
        names = ", ".join(passenger["name"] for passenger in cab["passengers"])
        print(f"\nCab {index} -> {cab['destination']}")
        print(f"  Road distance : {cab['distance_km']:.1f} km "
              f"(Rs. {FARE_PER_KM}/km)")
        print(f"  Departure     : {to_str(cab['departure'])}")
        print(f"  Passengers    : {names}")
        print(f"  Cab fare      : Rs. {cab['cab_fare']:.2f}")
        print(f"  Fare per head : Rs. {cab['per_person']:.2f} "
              f"(saves Rs. {cab['saved_per_person']:.2f} each)")

    if not cabs:
        print("\nNo pooled cabs could be formed.")

    print("\n" + "-" * 58)
    if unmatched:
        print("Unmatched students:")
        for request in unmatched:
            print(f"  - {request['name']} -> {request['destination']} at "
                  f"{to_str(request['time'])}")
    else:
        print("Unmatched students: none")
    print("-" * 58)
    print(f"Total savings vs. solo cabs: Rs. {total_saved:.2f}")
    print("=" * 58)


def main():
    catalog = load_places()
    requests = []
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
            take_input(requests, catalog)
        elif choice == "2":
            if not requests:
                print("No requests yet.")
            for index, request in enumerate(requests, 1):
                distance_text = f"{request['distance_km']:.1f} km"
                print(f"{index}. {request['name']:<12} {request['destination']:<24} "
                      f"{distance_text:>15}  {to_str(request['time'])}")
        elif choice == "3":
            if not requests:
                print("No requests to match.")
                continue
            cabs, unmatched = match_requests(requests)
            total_saved = calculate_fares(cabs)
            display_results(cabs, unmatched, total_saved)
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
