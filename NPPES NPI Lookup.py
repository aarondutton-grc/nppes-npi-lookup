"""
CMS NPPES NPI Lookup
---------------
Lookup NPI Provider by name (Individual or Org) or NPI number.
Validates NPI using the Luhn algorithm

Author: Aaron Dutton
License: MIT

requirements:
pip install requests

usage:
python "NPPES NPI Lookup.py"

=======================================================
           NPI PROVIDER LOOKUP
=======================================================
  [1] Look up by NPI number
  [2] Search by name
=======================================================

1 - Look up by NPI number
  Enter NPI number (press Enter to use default: 1497842694):
  - Must be exactly 10 digits
  - Validated against Luhn algorithm before API call
  - Invalid or never-issued NPIs are rejected immediately

2 - Search by name
  [1] Individual (first/last name)
    First name (min 2 chars for partial, or press Enter to skip):
    Last name  (min 2 chars for partial, or press Enter to skip):
    - Both fields support partial/wildcard search (e.g. 'Ho' matches Hollandsworth)
    - At least one of first or last name is required
    - Exact first name match only? (y/N):
        y = exact match only
        N = includes aliases (e.g. James also returns Jim, Jimmy)
        Note: only prompted when first name is provided
    Filter by state abbreviation (or press Enter to skip):
    - Must be a valid 2-letter US state abbreviation (e.g. NE, IA, TX)
    - Applied client-side against LOCATION address (more reliable than API filter)
    Max results to return (10-200, press Enter for default 10):
    - API returns results alphabetically by last name
    - Common first names (e.g. James) may hit the cap before reaching later letters
    - Use partial last name (e.g. 'Ho') to narrow to a specific range
    - Warning shown if result cap is hit and more records may exist

  [2] Organization name
    Enter organization name (min 2 characters):
    - Supports partial/wildcard search (e.g. 'Amber' matches 'Amber Enterprises Inc')
    - Results filtered client-side to remove unrelated API affiliates
    Filter by state abbreviation (or press Enter to skip):
    Max results to return (10-200, press Enter for default 10):

  Both search types:
    - Select a result number to view full provider details
    - Press Enter to exit without viewing details

notes:
  - NPI-1 = Individual provider
  - NPI-2 = Organization
  - Authorized Official section only shown for organizations
  - Other Identifiers section shows Medicaid IDs and other state identifiers when present
  - Duplicate addresses are deduplicated automatically
  - Fax numbers shown when available
"""

import requests


def luhn_check(npi):
    """Validate NPI using the Luhn algorithm with healthcare prefix 80840."""
    number = "80840" + npi
    total = 0
    reverse = number[::-1]
    for i, digit in enumerate(reverse):
        n = int(digit)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def get_npi_details(npi_number):
    url = "https://npiregistry.cms.hhs.gov/api/"
    params = {
        "number": npi_number,
        "version": "2.1"
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        return {"error": f"Failed with status code {response.status_code}"}


def search_npi_by_name(first_name=None, last_name=None, org_name=None, exact=False, state=None, limit=10):
    url = "https://npiregistry.cms.hhs.gov/api/"
    params = {"version": "2.1", "limit": limit}

    if org_name:
        params["organization_name"] = org_name if org_name.endswith("*") else org_name + "*"
    else:
        if first_name:
            params["first_name"] = first_name if first_name.endswith("*") else first_name + "*"
        if last_name:
            params["last_name"] = last_name if last_name.endswith("*") else last_name + "*"
        # Only apply alias toggle when a first name was provided and not doing wildcard
        if first_name and exact:
            params["use_first_name_alias"] = "false"
        elif first_name:
            params["use_first_name_alias"] = "true"

    if state:
        params["state"] = state

    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        return {"error": f"Failed with status code {response.status_code}"}


def clean_name_parts(*parts):
    """Join name parts, filtering out None, blank, and placeholder '--' values."""
    return " ".join(
        p.strip() for p in parts
        if p and p.strip() and p.strip() not in ("--", "-")
    )


def validate_npi(npi):
    """
    Validate NPI format and Luhn check digit.
    Returns (is_valid, error_message).
    """
    if not npi.isdigit() or len(npi) != 10:
        return False, f"Invalid NPI format: '{npi}'. NPIs must be exactly 10 digits."
    if not luhn_check(npi):
        return False, f"Invalid NPI: '{npi}'. This number was never issued (fails Luhn check)."
    return True, None


def validate_name_part(value, field_name):
    """
    Validate that a name field has at least 2 characters for wildcard search.
    Returns (is_valid, error_message).
    """
    clean = value.rstrip("*").strip()
    if len(clean) < 2:
        return False, (
            f"{field_name} requires at least 2 characters for partial search "
            f"(e.g. 'Ho' to find Hollandsworth). Enter a longer value or leave blank to skip."
        )
    return True, None


def get_state_filter():
    """Prompt for an optional state filter and validate it is a 2-letter abbreviation."""
    state_input = input("Filter by state abbreviation (or press Enter to skip): ").strip().upper()
    if state_input:
        if len(state_input) != 2 or not state_input.isalpha():
            print(f"Invalid state '{state_input}'. Please enter a 2-letter abbreviation (e.g. TN, IA, NY).")
            exit()
    return state_input or None


def get_limit():
    """Prompt for an optional result limit between 10 and 200."""
    limit_input = input("Max results to return (10-200, press Enter for default 10): ").strip()
    if limit_input:
        if not limit_input.isdigit() or not 10 <= int(limit_input) <= 200:
            print("Invalid limit. Please enter a number between 10 and 200.")
            exit()
        return int(limit_input)
    return 10


def format_npi_results(data):
    results = data.get("results", [])
    result_count = data.get("result_count", 0)

    if not results or result_count == 0:
        print("No provider found for that NPI. Please verify the number and try again.")
        return

    for provider in results:
        basic = provider.get("basic", {})
        addresses = provider.get("addresses", [])
        taxonomies = provider.get("taxonomies", [])
        identifiers = provider.get("identifiers", [])
        is_org = provider.get("enumeration_type") == "NPI-2"

        print("=" * 55)
        print("             NPI PROVIDER DETAILS")
        print("=" * 55)

        # NPI + Entity Type
        print(f"  NPI Number : {provider.get('number', 'N/A')}")
        print(f"  Entity Type: {'Individual' if not is_org else 'Organization'}")
        print()

        # Name
        print("  [ PROVIDER NAME ]")
        if is_org:
            print(f"  Organization : {basic.get('organization_name', 'N/A')}")
        else:
            full_name = clean_name_parts(
                basic.get("name_prefix"),
                basic.get("first_name"),
                basic.get("middle_name"),
                basic.get("last_name"),
                basic.get("name_suffix"),
            )
            print(f"  Name         : {full_name or 'N/A'}")
            cred = basic.get("credential")
            if cred and cred.strip() not in ("--", "-"):
                print(f"  Credential   : {cred.strip()}")
        print()

        # Authorized Official (orgs only)
        if is_org and basic.get("authorized_official_last_name"):
            print("  [ AUTHORIZED OFFICIAL ]")
            official_name = clean_name_parts(
                basic.get("authorized_official_name_prefix"),
                basic.get("authorized_official_first_name"),
                basic.get("authorized_official_last_name"),
                basic.get("authorized_official_credential"),
            )
            print(f"  Name         : {official_name or 'N/A'}")
            print(f"  Title        : {basic.get('authorized_official_title_or_position', 'N/A')}")
            phone = basic.get("authorized_official_telephone_number", "")
            if phone and len(phone) == 10:
                phone = f"{phone[:3]}-{phone[3:6]}-{phone[6:]}"
            print(f"  Phone        : {phone or 'N/A'}")
            print()

        # Status & Dates
        enum_date = basic.get("enumeration_date") or provider.get("enumeration_date") or "N/A"
        last_updated = basic.get("last_updated") or provider.get("last_updated") or "N/A"

        print("  [ STATUS ]")
        print(f"  Status       : {basic.get('status', 'N/A')}")
        print(f"  Enumeration  : {enum_date}")
        print(f"  Last Updated : {last_updated}")
        print()

        # Addresses
        if addresses:
            print("  [ ADDRESSES ]")
            seen = set()
            for addr in addresses:
                addr_type = addr.get("address_purpose", "Address").title()
                line1 = addr.get("address_1", "")
                line2 = addr.get("address_2", "")
                city = addr.get("city", "")
                state = addr.get("state", "")
                zip_code = addr.get("postal_code", "")[:5]
                phone = addr.get("telephone_number", "N/A")
                fax = addr.get("fax_number")

                addr_key = (line1, line2, city, state, zip_code)
                if addr_key in seen:
                    continue
                seen.add(addr_key)

                display_line = line1 + (f", {line2}" if line2 else "")
                print(f"  {addr_type:<14}: {display_line}")
                print(f"  {'':14}  {city}, {state} {zip_code}")
                print(f"  {'Phone':<14}: {phone}")
                if fax:
                    print(f"  {'Fax':<14}: {fax}")
                print()

        # Other Identifiers
        if identifiers:
            print("  [ OTHER IDENTIFIERS ]")
            for ident in identifiers:
                desc = ident.get("desc", "Unknown")
                identifier = ident.get("identifier", "N/A")
                ident_state = ident.get("state") or ""
                issuer = ident.get("issuer") or ""
                extra = " | ".join(filter(None, [
                    f"State: {ident_state}" if ident_state else "",
                    f"Issuer: {issuer}" if issuer else ""
                ]))
                print(f"  {desc:<30}: {identifier}" + (f"  ({extra})" if extra else ""))
            print()

        # Taxonomies
        if taxonomies:
            print("  [ TAXONOMIES ]")
            for t in taxonomies:
                primary = " (Primary)" if t.get("primary") else ""
                print(f"  Specialty    : {t.get('desc', 'N/A')}{primary}")
                license_num = t.get("license")
                license_state = t.get("state")
                if license_num and license_state:
                    print(f"  License      : {license_num} ({license_state})")
                print(f"  Tax Code     : {t.get('code', 'N/A')}")
                print()

        print("=" * 55)


def display_search_results(data, org_name_filter=None, state_filter=None, limit=10):
    results = data.get("results", [])

    # Capture raw API count before any client-side filtering
    raw_count = len(results)

    if not results:
        print("No providers found. Try broadening your search or searching by NPI directly.")
        return None

    # Client-side org name filter — API can return affiliates that don't match the keyword
    if org_name_filter:
        keyword = org_name_filter.rstrip("*").strip().upper()
        results = [
            r for r in results
            if keyword in (r.get("basic", {}).get("organization_name") or "").upper()
        ]

    # Client-side state filter — only match on LOCATION address, fall back to any address
    if state_filter:
        state_upper = state_filter.strip().upper()
        def provider_in_state(provider):
            addresses = provider.get("addresses", [])
            location = next((a for a in addresses if a.get("address_purpose") == "LOCATION"), None)
            if location:
                return location.get("state", "").upper() == state_upper
            return any(a.get("state", "").upper() == state_upper for a in addresses)
        results = [r for r in results if provider_in_state(r)]

    if not results:
        print("No providers found matching that criteria. Try broadening your search or searching by NPI directly.")
        return None

    # Warn based on raw API count before filtering — if we hit the cap there may be more
    if raw_count >= limit:
        print(f"  ** Results capped at {limit}. There may be more matches not shown.")
        print(f"     Try narrowing with a longer last name, state filter, or partial last name (e.g. 'Ha', 'Ham').\n")

    print(f"Found {len(results)} result(s):\n")
    for i, provider in enumerate(results, 1):
        basic = provider.get("basic", {})
        is_org = provider.get("enumeration_type") == "NPI-2"
        npi = provider.get("number", "N/A")

        if is_org:
            name = basic.get("organization_name", "N/A")
        else:
            name = clean_name_parts(
                basic.get("first_name"),
                basic.get("last_name"),
                basic.get("credential"),
            )

        addresses = provider.get("addresses", [])
        location = next((a for a in addresses if a.get("address_purpose") == "LOCATION"), {})
        city = location.get("city", "")
        state = location.get("state", "")
        loc_str = f"{city}, {state}" if city and state else "Location N/A"

        taxonomies = provider.get("taxonomies", [])
        primary_tax = next((t for t in taxonomies if t.get("primary")), {})
        specialty = primary_tax.get("desc", "N/A")

        print(f"  [{i}] {name}")
        print(f"       NPI: {npi} | {specialty} | {loc_str}")
        print()

    return results


# ── Main ──────────────────────────────────────────────────────────────

DEFAULT_NPI = "1497842694"

print("=" * 55)
print("           NPI PROVIDER LOOKUP")
print("=" * 55)
print("  [1] Look up by NPI number")
print("  [2] Search by name")
print("=" * 55)

mode = input("\nSelect option (1 or 2): ").strip()
if mode not in ("1", "2"):
    print(f"Invalid option '{mode}'. Please enter 1 or 2.")
    exit()

if mode == "2":
    print("\nSearch by:")
    print("  [1] Individual (first/last name)")
    print("  [2] Organization name")
    search_type = input("\nSelect (1 or 2): ").strip()
    if search_type not in ("1", "2"):
        print(f"Invalid option '{search_type}'. Please enter 1 or 2.")
        exit()

    if search_type == "2":
        org_name = input("Enter organization name (min 2 characters): ").strip()
        if not org_name:
            print("No name entered. Exiting.")
            exit()
        is_valid, error_msg = validate_name_part(org_name, "Organization name")
        if not is_valid:
            print(error_msg)
            exit()
        state_filter = get_state_filter()
        limit = get_limit()
        filter_note = f" in {state_filter}" if state_filter else ""
        print(f"\nSearching for organization: {org_name}*{filter_note}\n")
        data = search_npi_by_name(org_name=org_name, state=state_filter, limit=limit)
        if "error" in data:
            print(f"Error: {data['error']}")
        else:
            results = display_search_results(data, org_name_filter=org_name, state_filter=state_filter, limit=limit)
            if results:
                choice = input("Enter number to view full details (or press Enter to skip): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(results):
                    selected_npi = results[int(choice) - 1].get("number")
                    print(f"\nLooking up NPI: {selected_npi}\n")
                    detail_data = get_npi_details(selected_npi)
                    if "error" in detail_data:
                        print(f"Error: {detail_data['error']}")
                    else:
                        format_npi_results(detail_data)
    else:
        first = input("First name (min 2 chars for partial, or press Enter to skip): ").strip()
        if first:
            is_valid, error_msg = validate_name_part(first, "First name")
            if not is_valid:
                print(error_msg)
                exit()

        last = input("Last name (min 2 chars for partial, or press Enter to skip): ").strip()
        if last:
            is_valid, error_msg = validate_name_part(last, "Last name")
            if not is_valid:
                print(error_msg)
                exit()

        if not first and not last:
            print("No name entered. Exiting.")
            exit()

        # Only ask exact match if a first name was provided
        exact = False
        if first:
            exact = input("Exact first name match only? (y/N): ").strip().lower() == "y"

        state_filter = get_state_filter()
        limit = get_limit()
        match_note = ("exact match" if exact else "including aliases") if first else ""
        filter_note = f" in {state_filter}" if state_filter else ""
        first_display = f"{first}*" if first else ""
        last_display = f"{last}*" if last else ""
        search_desc = " ".join(filter(None, [first_display, last_display]))
        notes = " | ".join(filter(None, [match_note, filter_note.strip()]))
        print(f"\nSearching for: {search_desc}" + (f" ({notes})" if notes else "") + "\n")

        data = search_npi_by_name(
            first_name=first or None,
            last_name=last or None,
            exact=exact,
            state=state_filter,
            limit=limit
        )
        if "error" in data:
            print(f"Error: {data['error']}")
        else:
            results = display_search_results(data, state_filter=state_filter, limit=limit)
            if results:
                choice = input("Enter number to view full details (or press Enter to skip): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(results):
                    selected_npi = results[int(choice) - 1].get("number")
                    print(f"\nLooking up NPI: {selected_npi}\n")
                    detail_data = get_npi_details(selected_npi)
                    if "error" in detail_data:
                        print(f"Error: {detail_data['error']}")
                    else:
                        format_npi_results(detail_data)
else:
    user_input = input(f"\nEnter NPI number (press Enter to use default: {DEFAULT_NPI}): ").strip()
    npi = user_input if user_input else DEFAULT_NPI

    is_valid, error_msg = validate_npi(npi)
    if not is_valid:
        print(f"\n{error_msg}")
    else:
        print(f"\nLooking up NPI: {npi}\n")
        data = get_npi_details(npi)
        if "error" in data:
            print(f"Error: {data['error']}")
        else:
            format_npi_results(data)