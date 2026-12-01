# CabPool Project Documentation

CabPool is an offline, menu-driven Python application that helps riders departing from Bennett University, Greater Noida, share a cab. It collects ride requests, groups passengers travelling to the same destination at the same departure time, and calculates an equal fare split and savings compared with separate solo cabs.

This document describes the current implementation in [cabpool_5_methods.py](cabpool_5_methods.py). Diagrams use Mermaid and can be viewed in a Mermaid-enabled Markdown preview or on GitHub.

## Contents

1. [Scope and requirements](#scope-and-requirements)
2. [System architecture](#system-architecture)
3. [Installation and operation](#installation-and-operation)
4. [Application flow](#application-flow)
5. [Request validation and destination lookup](#request-validation-and-destination-lookup)
6. [Matching algorithm](#matching-algorithm)
7. [Fare calculation](#fare-calculation)
8. [Data model](#data-model)
9. [Function reference](#function-reference)
10. [Verification and troubleshooting](#verification-and-troubleshooting)
11. [Limitations and possible extensions](#limitations-and-possible-extensions)

## Scope and requirements

The application provides three operations: add a ride request, view current requests, and calculate pooled cab groups. All rides share the fixed origin **Bennett University, Greater Noida**. There are no separate driver, administrator, or authenticated user roles.

| Requirement | Current behavior |
| --- | --- |
| Runtime | Python 3.8 or newer, as specified in the project README |
| Dependencies | Python standard library only; uses `csv`, `math`, `os`, and `tempfile` |
| Network | No network access required at runtime |
| Destinations | Exactly 1,000 entries loaded from the bundled text catalog |
| Matching | Same normalized destination and same departure minute |
| Cab capacity | At most four passengers; a pooled cab needs at least two |
| Pricing | ₹10 per kilometre per cab, divided equally among passengers |
| Storage | Requests persist in local CSV; matching results are recomputed in memory |

## System architecture

The program consists of one Python module, one required catalog file, and a local CSV file for saved requests. The boxes below are logical responsibilities within that module, not separately deployed services.

```mermaid
flowchart LR
    User[Terminal user] <--> Menu[main: menu loop]
    File[Offline destination catalog] --> Loader[load_places]
    Loader --> Catalog[Catalog dictionary]
    Menu --> Input[take_input]
    Catalog --> Lookup[Destination lookup]
    Input <--> Lookup
    Requests[In-memory request list] --> Lookup
    Input --> Save[save_requests: atomic CSV write]
    Save --> Disk[requests.csv]
    Disk --> Restore[load_requests at startup]
    Restore --> Requests
    Save --> Requests
    Requests --> View[View requests]
    Menu --> View
    Menu --> Match[match_requests]
    Requests --> Match
    Match --> Cabs[Pooled cabs]
    Match --> Unmatched[Unmatched riders]
    Cabs --> Fares[calculate_fares]
    Fares --> Display[display_results]
    Unmatched --> Display
    Display --> User
    View --> User
```

### Repository files

| File | Purpose |
| --- | --- |
| `cabpool_5_methods.py` | Entry point, input validation, catalog lookup, matching, fares, and terminal output |
| `places_within_400_km_of_bennett_university.txt` | Destination names and road-distance estimates; line numbers act as catalog IDs |
| `README.md` | Quick-start instructions and catalog attribution |
| `DOCUMENTATION.md` | Detailed system and workflow documentation |
| `.gitignore` | Excludes Python cache files and local data artifacts |

`requests.csv` is local persistent storage and is ignored by Git. `results.json` and `distance_cache.json` remain unused by the current program.

### Distance catalog

Each line must have the following format:

```text
Indira Gandhi International Airport (IGI) - Terminal 1, New Delhi | 58.0 km
```

`load_places()` splits each line at ` | `, converts the first token of the distance portion to a float, and stores the entry under its one-based line number. It requires exactly 1,000 entries. The catalog path is resolved relative to the Python script, so launching the script from another working directory still works.

The [README distance attribution](README.md#distance-lookup-and-attribution) describes the catalog's OpenStreetMap and OSRM provenance. These are precomputed estimates; the application does not request live routes. Road distances can exceed the geographic radius named in the catalog filename.

## Installation and operation

Keep the Python script and destination catalog in the same folder. No package installation or API keys are needed.

On Linux or macOS:

```bash
cd /path/to/carpool
python3 cabpool_5_methods.py
```

On Windows:

```powershell
cd C:\path\to\carpool
py -3 cabpool_5_methods.py
```

| Menu option | Action |
| --- | --- |
| `1` | Enter a rider name, catalog destination name or number, and departure time |
| `2` | List requests in their insertion order |
| `3` | Recompute cab groups and display fares, savings, and unmatched riders |
| `0` | Exit; saved requests remain on disk |

To try a complete example, add **Asha**, destination **1**, time **08:30**, then add **Ravi** with the same destination and time. Select `3`. With the bundled catalog's 58.0 km distance, the cab fare is ₹580, each rider pays ₹290, and total savings are ₹580 compared with two solo cabs.

Matching does not consume requests or confirm bookings. You can add more riders and select `3` again to recompute the result from all current requests.

## Application flow

```mermaid
flowchart TD
    Start([Start]) --> Load[Load and validate catalog]
    Load --> Restore[Load requests.csv if present]
    Restore --> Valid{Saved file valid?}
    Valid -->|No| Stop[Report error and stop without overwriting]
    Valid -->|Yes or absent| Init[Initialize restored or empty request list]
    Init --> Menu[Display menu and read choice]
    Menu --> Choice{Choice}
    Choice -->|1| Add[Validate, save, then append request]
    Add --> Menu
    Choice -->|2| View[Print requests or no requests message]
    View --> Menu
    Choice -->|3| Has{Any requests?}
    Has -->|No| Empty[Print no requests to match]
    Empty --> Menu
    Has -->|Yes| Match[Group requests into cabs and unmatched riders]
    Match --> Fare[Calculate fares and total savings]
    Fare --> Show[Display results]
    Show --> Menu
    Choice -->|0| End([Exit])
    Choice -->|Other| Invalid[Print invalid choice]
    Invalid --> Menu
```

`KeyboardInterrupt` and `EOFError` are caught at the entry point and produce an exit message. Catalog loading errors are not caught by that handler and stop startup.

## Request validation and destination lookup

### Input rules

| Field | Validation and transformation |
| --- | --- |
| Name | Strip surrounding whitespace; require a nonempty string whose characters are alphabetic or one of space, period, apostrophe, and hyphen; store with `.title()` |
| Destination | Strip surrounding whitespace; resolve against saved or newly entered requests or the catalog; store the canonical catalog name and distance |
| Departure | Strip surrounding whitespace; require a five-character `HH:MM` value with decimal hours and minutes, hours 0–23 and minutes 0–59 |

The name validator checks allowed characters, but does not require at least one letter; punctuation-only names such as `---` therefore pass the current check. Times are stored as minutes after midnight: `08:30` becomes `510`. There is no date field.

### Destination resolution flowchart

```mermaid
flowchart TD
    Input[Enter destination] --> Normalize[Remove ordinary spaces and lowercase]
    Normalize --> Session{Matches earlier canonical name or input?}
    Session -->|Yes| Reuse[Reuse earlier destination and distance]
    Session -->|No| Number{Valid catalog number?}
    Number -->|Yes| Selected[Select catalog entry]
    Number -->|No| Search[Collect exact full or short name matches]
    Search --> Exact{Any exact matches?}
    Exact -->|Yes| Count[Count exact matches]
    Exact -->|No| Partial[Collect full-name substring matches]
    Partial --> CountPartial[Count partial matches]
    Count --> Decide{Number of matches}
    CountPartial --> Decide
    Decide -->|1| Selected
    Decide -->|2 to 8| Prompt[Show numbered shortlist]
    Decide -->|0 or more than 8| Fail[Return no destination]
    Prompt --> Choice{User selection}
    Choice -->|Valid number| Selected
    Choice -->|Blank| Fail
    Choice -->|Invalid| Prompt
    Fail --> Retry[Ask for destination again]
    Retry --> Input
    Selected --> Result[Return canonical name and distance]
    Reuse --> Result
```

A short name is the portion before the first comma in a catalog entry. Exact matches take precedence over substring matches. A shortlist number refers to the displayed shortlist, while a number typed at the initial destination prompt refers to the catalog line number.

Normalization removes ordinary spaces and lowercases text; it does not remove punctuation or all whitespace characters. A previously used destination input is reused before searching the catalog, including an alias that originally required a shortlist selection. An empty query is rejected.

## Matching algorithm

`match_requests()` builds a dictionary with the key:

```python
(normalize_place(request["destination"]), request["time"])
```

It sorts these keys by normalized destination and then departure minute. Within each group, riders retain their input order. Each group is sliced into consecutive chunks of four. Chunks of two to four become pooled cabs; a chunk of one becomes an unmatched request.

```mermaid
flowchart TD
    Start[Receive request list] --> Group[Group by normalized destination and exact time]
    Group --> Sort[Sort group keys]
    Sort --> Next{Another group?}
    Next -->|No| Return[Return cabs and unmatched requests]
    Next -->|Yes| Chunk[Take next chunk of up to four riders]
    Chunk --> Size{Chunk size}
    Size -->|1| Unmatched[Append rider to unmatched list]
    Size -->|2 to 4| Cab[Create pooled cab using first rider's trip details]
    Unmatched --> More{More riders in this group?}
    Cab --> More
    More -->|Yes| Chunk
    More -->|No| Next
```

| Riders with the same destination and time | Pooled cab sizes | Unmatched riders |
| --- | --- | --- |
| 1 | None | 1 |
| 2 | 2 | 0 |
| 4 | 4 | 0 |
| 5 | 4 | 1 |
| 6 | 4, 2 | 0 |
| 8 | 4, 4 | 0 |
| 9 | 4, 4 | 1 |

The algorithm does not rebalance groups. Five riders are not rearranged into a three-person cab and a two-person cab. Departures at `08:30` and `08:31` are separate groups, even for the same destination.

For **n** requests and **g** distinct destination/time keys, the grouping, chunking, and key sorting take approximately **O(n + g log g)** time and **O(n)** additional storage, treating destination string operations as bounded.

### Result generation sequence

```mermaid
sequenceDiagram
    actor User
    participant Main as main
    participant Matcher as match_requests
    participant Fare as calculate_fares
    participant Output as display_results
    User->>Main: Choose option 3
    alt No requests
        Main-->>User: No requests to match
    else Requests available
        Main->>Matcher: requests
        Matcher-->>Main: cabs, unmatched
        Main->>Fare: cabs
        Note over Fare: Add fare fields to each cab in place
        Fare-->>Main: total_saved
        Main->>Output: cabs, unmatched, total_saved
        Output-->>User: Groups, fares, unmatched riders, savings
    end
```

## Fare calculation

Let **d** be the catalog distance in kilometres, **r = ₹10/km**, and **p** the number of passengers in a pooled cab.

| Quantity | Formula |
| --- | --- |
| Total cab fare | `d × r` |
| Fare per passenger | `(d × r) / p` |
| Savings per passenger | `(d × r) − ((d × r) / p)` |
| Total savings for the cab | `(p × d × r) − (d × r)` |
| Total session savings | Sum of savings for all pooled cabs |

For a hypothetical 20 km trip with four passengers, the cab costs **₹200**, each passenger pays **₹50**, each saves **₹150**, and the cab group saves **₹600** compared with four separate ₹200 rides.

Unmatched riders do not contribute to the savings total and do not receive a fare breakdown. Calculations use floating-point values; terminal output formats money to two decimal places. There is no rounding reconciliation, payment collection, base fare, toll, or surge-pricing calculation.

## Data model

Runtime entities below are Python dictionaries or lists. Ride requests are also serialized to CSV; the diagram does not describe database tables. Catalog entries are copied into request fields rather than linked through a stored catalog ID.

```mermaid
classDiagram
    class CatalogEntry {
        str name
        float distance_km
    }
    class RideRequest {
        str name
        str destination
        str destination_input
        float distance_km
        int time
    }
    class PooledCab {
        str destination
        float distance_km
        int departure
        list passengers
        float cab_fare
        float per_person
        float saved_per_person
    }
    CatalogEntry ..> RideRequest : supplies destination and distance
    PooledCab "0..1" o-- "2..4" RideRequest : passengers per matching result
```

`destination_input` holds the normalized original destination input for later reuse. `departure` and `time` both represent minutes after midnight. The three fare fields are added only after `calculate_fares()` runs. Cab passenger lists contain references to the original request dictionaries; unmatched requests are returned separately.

Example stored request:

```python
{
    "name": "Asha",
    "destination": "Indira Gandhi International Airport (IGI) - Terminal 1, New Delhi",
    "destination_input": "1",
    "distance_km": 58.0,
    "time": 510,
}
```

## Function reference

| Function | Responsibility and return value |
| --- | --- |
| `normalize_place(text)` | Remove ordinary spaces and lowercase; return a string |
| `load_places()` | Parse and validate the catalog count; return a dictionary keyed by line number |
| `to_minutes(text)` | Convert valid `HH:MM` input into minutes; return `None` for invalid input |
| `to_str(minutes)` | Format minutes after midnight as `HH:MM` |
| `choose_catalog_place(destination, catalog)` | Resolve a number or name, prompting for a shortlist selection when needed; return an entry or `None` |
| `resolve_destination(destination, requests, catalog)` | Search saved and new inputs first, then the catalog; return `(name, distance)` or `None` |
| `take_input(requests, catalog)` | Prompt and validate fields; save successfully before appending a request in place |
| `match_requests(requests)` | Build pooled cab dictionaries and unmatched list; return `(cabs, unmatched)` |
| `calculate_fares(cabs)` | Add fare fields to cabs in place; return total savings |
| `display_results(cabs, unmatched, total_saved)` | Print the matching result and monetary values |
| `load_requests()` | Restore and validate CSV rows; accept legacy columns and missing aliases |
| `save_requests(requests)` | Write a temporary CSV, flush it, and atomically replace the saved file |
| `main()` | Load catalog and saved requests, then run the menu loop |

The filename refers to five methods, but the current module has fourteen functions. The five central processing functions are `take_input`, `match_requests`, `calculate_fares`, `display_results`, and `main`; the others support catalog lookup and time conversion.

## Verification and troubleshooting

### Manual verification scenarios

| Scenario | Expected result |
| --- | --- |
| View requests with no saved file | `No requests yet.` |
| Match with no saved file | `No requests to match.` |
| Add two riders with catalog destination `1` at `08:30` | One pooled cab, ₹580 total fare, ₹290 per person |
| Add five riders with the same destination and time | One four-person cab and one unmatched rider |
| Use the same destination at `08:30` and `08:31` | Separate matching groups |
| Enter `24:00`, `12:60`, or `8:30` | Reject the time and prompt again |
| Enter a nonexistent destination | Prompt for another destination |
| Enter an ambiguous name with two to eight matches | Show a shortlist and request selection |
| Match twice without changing requests | Same grouping and savings; no duplicate requests added |
| Exit and restart | Previously saved requests are restored |

### Troubleshooting

| Symptom | Explanation or action |
| --- | --- |
| `FileNotFoundError` on startup | Restore the catalog beside the script with its expected filename |
| `ValueError` while loading | Check the `name | number km` line format and the required 1,000-entry count |
| Broad place query is rejected | More than eight matches are not displayed; use a more specific name or catalog number |
| A rider remains unmatched | Check destination and exact time; a final one-person chunk is also unmatched |
| Saved requests fail to load | Check the CSV header, row values, encoding, and file permissions; the app stops without overwriting it |

## Limitations and possible extensions

Current behavior uses local CSV storage and one fixed origin, estimated catalog distances, exact departure-time matching, and a constant fare rate. There is no booking confirmation, driver assignment, live availability, authentication, cancellation, or edit operation. Duplicate ride requests are allowed. Catalog parsing does not explicitly reject negative or non-finite numeric distances, and startup errors are not converted into user-friendly messages.

Possible future improvements include requiring at least one letter in rider names, validating catalog distances, adding travel dates and configurable time windows, and rebalancing groups to avoid single leftovers. Each would change current behavior and is not part of the implemented application.

## Persistent request storage

Each successful addition is saved to `requests.csv` beside the script before the app confirms it. Startup restores names, canonical destinations, input aliases, distances, and departure times. An absent file starts an empty list. Results and fares are recomputed, not stored.

The UTF-8 CSV header is `name,destination,destination_input,distance_km,time`. Departure times are serialized as `HH:MM` and restored to integer minutes. Older files with `name,destination,distance_km,time` are accepted; missing aliases fall back to the destination. Extra legacy columns such as `distance_source` and `flexibility` are ignored and omitted on the next successful save. Existing destinations and distances are preserved, even if they are absent from today's catalog.

Saving writes a temporary file in the project directory, flushes it to disk, and replaces the CSV atomically. Failed writes leave the old file and request list unchanged and report that the request was not added. Invalid headers, invalid rows, or unreadable files stop startup without overwriting saved data. Distances loaded from CSV must be finite and nonnegative.

Close the program and rename or remove `requests.csv` to start fresh. Requests have no travel date or expiry and remain eligible for matching across runs. Only one running instance is supported; simultaneous processes can overwrite each other's updates. The CSV remains excluded from Git.

Run `python3 -m unittest discover -s tests -v` for isolated persistence checks covering round trips, legacy data, invalid files, write failures, and process restarts.
