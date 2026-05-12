# NPPES NPI Lookup

A command-line tool for looking up healthcare providers in the [CMS NPPES NPI Registry](https://npiregistry.cms.hhs.gov/). Search by NPI number or provider name (individual or organization), with formatted output including addresses, taxonomies, license numbers, Medicaid IDs, and authorized officials.

---

## Features

- Look up a provider by NPI number
- Search by individual name (first, last, or both) with partial/wildcard support
- Search by organization name with partial/wildcard support
- Filter results by US state
- Validates NPI format and check digit using the Luhn algorithm before making API calls
- Deduplicates addresses and suppresses blank fields
- Displays fax numbers, Medicaid/other identifiers, and authorized official info when available
- Warns when result cap is hit and more records may exist
- Client-side state filtering for more reliable results than API-only filtering

---

## Requirements

- Python 3.7+
- `requests` library

Install dependencies:

```bash
pip install requests
```

Or using the included requirements file:

```bash
pip install -r requirements.txt
```

**requirements.txt**
```
requests
```

---

## Usage

```bash
python "NPPES NPI Lookup.py"
```

> **Note:** Run from a terminal for best results. Some IDEs (e.g. PyCharm) may hold the window open after exit depending on console emulation settings.

---

## Menu Options

### [1] Look Up by NPI Number

Enter a 10-digit NPI number when prompted. Press Enter to use the built-in default (`1497842694`).

```
Enter NPI number (press Enter to use default: 1497842694): 1063714996
```

**Validation applied before the API call:**
- Must be exactly 10 digits
- Must pass the Luhn algorithm check digit (rejects never-issued NPIs immediately)

---

### [2] Search by Name

#### Individual (first/last name)

```
First name (min 2 chars for partial, or press Enter to skip): James
Last name  (min 2 chars for partial, or press Enter to skip): Ho
Exact first name match only? (y/N): y
Filter by state abbreviation (or press Enter to skip): UT
Max results to return (10-200, press Enter for default 10): 50
```

| Prompt | Notes |
|---|---|
| First / Last name | Both support partial wildcard search — `Ho` matches `Hollandsworth`, `Holland`, `Holmes`, etc. At least one field is required. **Minimum 2 characters** — entering a single character (e.g. `H`) is rejected by the API and will return no results. |
| Exact first name match | `y` = exact only. `N` = includes aliases (e.g. `James` also returns `Jim`, `Jimmy`). Only shown when a first name is provided. |
| State filter | 2-letter abbreviation (e.g. `NE`, `UT`, `TX`). Applied client-side against the provider's LOCATION address for reliability. |
| Max results | 10–200. API returns results **alphabetically by last name**. For common first names like `James`, the default limit of 10 will only return A's. Use a partial last name (e.g. `Ho`) to target a specific letter range, or increase the limit up to 200. A warning is shown if the cap is reached and more records may exist. |

**Partial last name strategy:**
- Searching `James` with no last name and limit 200 in UT returns 181 results — all A through H
- Narrow by entering `Ho` as last name to find `Hollandsworth`, `Holmes`, `Hopkins`, etc.
- Increase specificity as needed: `Hol` → `Holland*`, `Holla` → closer match

#### Organization name

```
Enter organization name (min 2 characters): Amber
Filter by state abbreviation (or press Enter to skip): NE
Max results to return (10-200, press Enter for default 10):
```

| Prompt | Notes |
|---|---|
| Organization name | Supports partial wildcard search — `Amber` matches `Amber Enterprises Inc`, `Amber Fry Counseling`, etc. **Minimum 2 characters.** Results are filtered client-side to remove unrelated API affiliates that may appear due to registry associations. |
| State filter | Same as individual search. |
| Max results | Same as individual search. |

After results are displayed, enter the result number to view full provider details, or press Enter to exit.

---

## Sample Output

### Individual provider

```
=======================================================
             NPI PROVIDER DETAILS
=======================================================
  NPI Number : 1063714996
  Entity Type: Individual

  [ PROVIDER NAME ]
  Name         : Dr. JAMES MATTHEW SMITH
  Credential   : Pharm.D.

  [ STATUS ]
  Status       : A
  Enumeration  : 2010-11-29
  Last Updated : 2010-11-29

  [ ADDRESSES ]
  Mailing       : 3631 PETERS CREEK RD NW
                  ROANOKE, VA 24019
  Phone         : 540-266-8179
  Fax           : 540-563-1436

  [ TAXONOMIES ]
  Specialty    : Pharmacist (Primary)
  License      : VA0202207044 (VA)
  Tax Code     : 183500000X
=======================================================
```

### Organization (with all sections)

```
=======================================================
             NPI PROVIDER DETAILS
=======================================================
  NPI Number : 1740283795
  Entity Type: Organization

  [ PROVIDER NAME ]
  Organization : EASTERN STAR MASONIC HOME

  [ AUTHORIZED OFFICIAL ]
  Name         : SCOTT ARMSTRONG
  Title        : Director of Compliance
  Phone        : 515-709-4398

  [ STATUS ]
  Status       : A
  Enumeration  : 2005-05-23
  Last Updated : 2025-01-27

  [ ADDRESSES ]
  Location      : 715 W MAMIE EISENHOWER AVE
                  BOONE, IA 50036
  Phone         : 515-432-5274
  Fax           : 515-432-5276

  [ OTHER IDENTIFIERS ]
  MEDICAID                      : 0801076  (State: IA)
  MEDICAID                      : 0890210  (State: IA)
  MEDICAID                      : X000298224  (State: IA)

  [ TAXONOMIES ]
  Specialty    : Custodial Care Facility
  License      : R-268 (IA)
  Tax Code     : 311Z00000X
  Specialty    : Skilled Nursing Facility (Primary)
  License      : N-0268 (IA)
  Tax Code     : 314000000X
=======================================================
```

---

## Notes

| Topic | Detail |
|---|---|
| NPI-1 | Individual provider |
| NPI-2 | Organization |
| Authorized Official | Only shown for organizations |
| Other Identifiers | Shows Medicaid IDs and other state identifiers when present |
| Duplicate addresses | Deduplicated automatically |
| Fax numbers | Shown when available in the registry |
| State filtering | Applied client-side against LOCATION address — more reliable than API-only filtering |
| Wildcard search | API requires **minimum 2 characters** before `*` for first name, last name, and org name |
| Alphabetical cap | API returns results in alphabetical order by last name — use a partial last name to navigate to a specific letter range |
| Luhn validation | NPIs use the same Luhn check digit algorithm as credit cards, with an `80840` healthcare prefix prepended before validation |

---

## Data Source

All data is retrieved live from the **[NPPES NPI Registry API v2.1](https://npiregistry.cms.hhs.gov/api-page)**, maintained by the Centers for Medicare & Medicaid Services (CMS). No data is stored locally.

---

## Skills Demonstrated

- REST API integration (CMS NPPES NPI Registry v2.1)
- Input validation (Luhn algorithm, format checks, state abbreviation validation, 2-character wildcard minimum)
- Client-side data filtering and deduplication to correct for API inconsistencies
- Partial/wildcard search handling with user guidance on effective search strategies
- CLI UX design with structured, labeled, readable output
- Defensive error handling and user-friendly messaging throughout
- Python best practices: helper functions, named constants, clean separation of concerns

---

## License

MIT — see [LICENSE](LICENSE) for details.

---

## Author

**Aaron Dutton**
GRC & Information Security Professional
[GitHub](https://github.com/aadutton)
