"""
METAR/TAF parser functions.
Complete METAR parser implementation with support for US and International formats.
"""

import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta


# Precompiled regex patterns for performance
STATION_PATTERN = re.compile(r'^([A-Z][A-Z0-9]{3})')
TIME_PATTERN = re.compile(r'(\d{2})(\d{2})(\d{2})Z')
WIND_PATTERN = re.compile(r'(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT')
WIND_VARIABLE_PATTERN = re.compile(r'(\d{3})V(\d{3})')
VISIBILITY_SM_PATTERN = re.compile(r'(\d+)?(?:(\d+)/(\d+))?SM')
VISIBILITY_M_PATTERN = re.compile(r'M(\d+)?(?:(\d+)/(\d+))?SM')
VISIBILITY_METERS_PATTERN = re.compile(r'^(\d{4})$')
CAVOK_PATTERN = re.compile(r'CAVOK')
# Weather codes - intensity modifiers and actual weather phenomena
WEATHER_INTENSITY = ['-', '+', 'VC']
WEATHER_PHENOMENA = ['RA', 'SN', 'DZ', 'PL', 'GR', 'GS', 'BR', 'FG', 'FU', 'VA', 'DU', 'SA', 'HZ', 'PY', 'PO', 'SQ', 'FC', 'SS', 'DS', 'TS', 'SH']
WEATHER_PATTERN = re.compile(r'([+-]?|VC)(RA|SN|DZ|PL|GR|GS|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS|TS|SH)')
CLOUD_PATTERN = re.compile(r'(SKC|CLR|FEW|SCT|BKN|OVC|VV)(\d{3})(?:([A-Z]{2,3}))?')
TEMP_DEWPOINT_PATTERN = re.compile(r'(M?\d{2})/(M?\d{2})')
ALTIMETER_US_PATTERN = re.compile(r'A(\d{4})')
ALTIMETER_INTL_PATTERN = re.compile(r'Q(\d{4})')
RMK_PATTERN = re.compile(r'\bRMK\s+(.+)$', re.IGNORECASE)

# TAF-specific patterns
TAF_HEADER_PATTERN = re.compile(r'^TAF\s+([A-Z][A-Z0-9]{3})', re.IGNORECASE)
TAF_ISSUE_TIME_PATTERN = re.compile(r'(\d{2})(\d{2})(\d{2})Z')
TAF_VALID_PERIOD_PATTERN = re.compile(r'(\d{2})(\d{2})/(\d{2})(\d{2})')
TAF_FM_PATTERN = re.compile(r'^FM(\d{2})(\d{2})')
TAF_TEMPO_PATTERN = re.compile(r'^TEMPO')
TAF_BECMG_PATTERN = re.compile(r'^BECMG')
TAF_PROB_PATTERN = re.compile(r'^PROB(\d{2})')
TAF_NSW_PATTERN = re.compile(r'^NSW')
TAF_TIME_RANGE_PATTERN = re.compile(r'(\d{2})(\d{2})/(\d{2})(\d{2})')


def _parse_station(tokens: List[str]) -> Tuple[Optional[str], List[str]]:
    """
    Parse ICAO station identifier (e.g., KJFK, CYYZ, EDDM).
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (station_id or None, remaining_tokens)
    """
    if not tokens:
        return None, tokens
    
    match = STATION_PATTERN.match(tokens[0])
    if match:
        return match.group(1), tokens[1:]
    return None, tokens


def _parse_time(tokens: List[str]) -> Tuple[Optional[Dict], List[str]]:
    """
    Parse time group (DDHHMMZ format).
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (time_dict or None, remaining_tokens)
    """
    if not tokens:
        return None, tokens
    
    match = TIME_PATTERN.match(tokens[0])
    if match:
        return {
            "day": int(match.group(1)),
            "hour": int(match.group(2)),
            "minute": int(match.group(3))
        }, tokens[1:]
    return None, tokens


def _parse_wind(tokens: List[str]) -> Tuple[Optional[Dict], List[str]]:
    """
    Parse wind group (direction, speed, gusts, variable).
    Supports: 18012KT, 18012G20KT, VRB03KT, 180V240
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (wind_dict or None, remaining_tokens)
    """
    if not tokens:
        return None, tokens
    
    wind_data = {}
    token = tokens[0]
    
    # Check for variable wind direction
    match = WIND_PATTERN.match(token)
    if match:
        direction_str = match.group(1)
        if direction_str == 'VRB':
            wind_data["direction"] = None
            wind_data["variable"] = True
        else:
            wind_data["direction"] = int(direction_str)
            wind_data["variable"] = False
        
        wind_data["speed_kt"] = int(match.group(2))
        wind_data["gust_kt"] = int(match.group(3)) if match.group(3) else None
        
        remaining = tokens[1:]
        
        # Check for variable direction range (e.g., 180V240)
        if remaining:
            var_match = WIND_VARIABLE_PATTERN.match(remaining[0])
            if var_match:
                wind_data["variable_from"] = int(var_match.group(1))
                wind_data["variable_to"] = int(var_match.group(2))
                remaining = remaining[1:]
        
        return wind_data, remaining
    
    return None, tokens


def _parse_visibility(tokens: List[str]) -> Tuple[Optional[Dict], List[str]]:
    """
    Parse visibility group.
    Supports: 10SM, 3/4SM, 1 3/4SM, M1/4SM, 9999, 5000, CAVOK
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (visibility_dict or None, remaining_tokens)
    """
    if not tokens:
        return None, tokens
    
    token = tokens[0]
    
    # Check for CAVOK
    if CAVOK_PATTERN.match(token):
        return {
            "cavok": True,
            "value_sm": None,
            "value_m": None
        }, tokens[1:]
    
    # Check for US format (SM) - handle space-separated fractions (e.g., "1 3/4SM")
    if len(tokens) >= 2 and 'SM' in tokens[1]:
        # Check if we have "1 3/4SM" format
        whole_match = re.match(r'^(\d+)$', tokens[0])
        fraction_match = VISIBILITY_SM_PATTERN.match(tokens[1])
        if whole_match and fraction_match and fraction_match.group(2) and fraction_match.group(3):
            whole = int(whole_match.group(1))
            num = int(fraction_match.group(2))
            den = int(fraction_match.group(3))
            value = whole + (num / den)
            return {
                "cavok": False,
                "value_sm": value,
                "value_m": None
            }, tokens[2:]
    
    # Check for US format (SM) - single token
    match = VISIBILITY_SM_PATTERN.match(token)
    if match:
        whole_str = match.group(1)
        num = match.group(2)
        den = match.group(3)
        
        if num and den:
            # Fractional visibility (e.g., 3/4SM = 0.75)
            fraction = int(num) / int(den)
            if whole_str:
                # Has whole part (e.g., "10" in "10SM")
                value = float(whole_str)
            else:
                # Pure fraction (e.g., "3/4SM")
                value = fraction
        else:
            # Whole number only (e.g., "10SM")
            value = float(whole_str) if whole_str else 0.0
        
        return {
            "cavok": False,
            "value_sm": value,
            "value_m": None
        }, tokens[1:]
    
    # Check for less than visibility (M prefix)
    match = VISIBILITY_M_PATTERN.match(token)
    if match:
        whole_str = match.group(1)
        num = match.group(2)
        den = match.group(3)
        
        if num and den:
            # Fractional visibility (e.g., M1/4SM)
            fraction = int(num) / int(den)
            value = fraction  # M prefix means less than, typically no whole part
        else:
            # Whole number with M prefix (e.g., M10SM)
            value = float(whole_str) if whole_str else 0.0
        
        return {
            "cavok": False,
            "value_sm": value,
            "value_m": None,
            "less_than": True
        }, tokens[1:]
    
    # Check for international format (meters)
    match = VISIBILITY_METERS_PATTERN.match(token)
    if match:
        value = int(match.group(1))
        # Convert meters to statute miles for consistency
        value_sm = value * 0.000621371
        return {
            "cavok": False,
            "value_sm": value_sm,
            "value_m": value
        }, tokens[1:]
    
    return None, tokens


def _parse_weather(tokens: List[str]) -> Tuple[List[str], List[str]]:
    """
    Parse weather phenomena groups.
    Supports: -RA, +SN, BR, TS, VCTS, etc.
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (weather_list, remaining_tokens)
    """
    weather = []
    remaining = tokens
    consecutive_weather = 0
    skipped = 0
    max_skip = 2  # Only skip a few tokens (for RVR data)
    
    while remaining and skipped < max_skip:
        match = WEATHER_PATTERN.match(remaining[0])
        if match:
            intensity = match.group(1) or ""
            phenomena = match.group(2)
            weather_code = intensity + phenomena
            weather.append(weather_code)
            remaining = remaining[1:]
            consecutive_weather += 1
            skipped = 0  # Reset skip counter when we find weather
        else:
            # Check if this looks like a cloud token (starts with cloud codes)
            if remaining[0] in ['SKC', 'CLR'] or CLOUD_PATTERN.match(remaining[0]):
                # This is a cloud token, stop parsing weather
                break
            # Check if this looks like temp/dewpoint (format: M?DD/M?DD)
            if TEMP_DEWPOINT_PATTERN.match(remaining[0]):
                # This is temp/dewpoint, stop parsing weather
                break
            # Stop if we've already parsed some weather and hit a non-weather token
            if consecutive_weather > 0:
                break
            # If no weather parsed yet, skip this token (might be RVR)
            remaining = remaining[1:]
            skipped += 1
    
    return weather, remaining


def _parse_clouds(tokens: List[str]) -> Tuple[List[Dict], List[str]]:
    """
    Parse cloud layers.
    Supports: SKC, CLR, FEW, SCT, BKN, OVC, VV003, CB, TCU
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (clouds_list, remaining_tokens)
    """
    clouds = []
    remaining = tokens
    
    while remaining:
        # Handle SKC and CLR (no height)
        if remaining[0] in ['SKC', 'CLR']:
            clouds.append({"amount": remaining[0]})
            remaining = remaining[1:]
            continue
        
        match = CLOUD_PATTERN.match(remaining[0])
        if match:
            amount = match.group(1)
            height_str = match.group(2)
            cloud_type = match.group(3)
            
            cloud_data = {"amount": amount}
            
            # Handle vertical visibility
            if amount == "VV":
                cloud_data["vertical_visibility_ft"] = int(height_str) * 100
            else:
                cloud_data["height_ft"] = int(height_str) * 100
                if cloud_type:
                    cloud_data["type"] = cloud_type
            
            clouds.append(cloud_data)
            remaining = remaining[1:]
        else:
            break
    
    return clouds, remaining


def _parse_temp_dewpoint(tokens: List[str]) -> Tuple[Optional[float], Optional[float], List[str]]:
    """
    Parse temperature and dewpoint (e.g., 18/12, M05/M10).
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (temperature, dewpoint, remaining_tokens)
    """
    if not tokens:
        return None, None, tokens
    
    match = TEMP_DEWPOINT_PATTERN.match(tokens[0])
    if match:
        temp_str = match.group(1)
        dewpoint_str = match.group(2)
        
        # Handle negative values (M prefix)
        temp = int(temp_str[1:]) if temp_str.startswith('M') else int(temp_str)
        if temp_str.startswith('M'):
            temp = -temp
        
        dewpoint = int(dewpoint_str[1:]) if dewpoint_str.startswith('M') else int(dewpoint_str)
        if dewpoint_str.startswith('M'):
            dewpoint = -dewpoint
        
        return temp, dewpoint, tokens[1:]
    
    return None, None, tokens


def _parse_altimeter(tokens: List[str]) -> Tuple[Optional[float], List[str]]:
    """
    Parse altimeter setting.
    Supports: A2992 (US), Q1013 (International)
    
    Args:
        tokens: List of METAR tokens
        
    Returns:
        Tuple of (altimeter_value or None, remaining_tokens)
    """
    if not tokens:
        return None, tokens
    
    token = tokens[0]
    
    # US format (A2992 -> 29.92)
    match = ALTIMETER_US_PATTERN.match(token)
    if match:
        value = int(match.group(1))
        return value / 100.0, tokens[1:]
    
    # International format (Q1013 -> 1013)
    match = ALTIMETER_INTL_PATTERN.match(token)
    if match:
        value = int(match.group(1))
        return value / 100.0, tokens[1:]
    
    return None, tokens


def _split_remarks(metar_text: str) -> Tuple[str, Optional[str]]:
    """
    Split METAR text into main body and remarks section.
    
    Args:
        metar_text: Full METAR text
        
    Returns:
        Tuple of (main_body, remarks or None)
    """
    match = RMK_PATTERN.search(metar_text)
    if match:
        remarks = match.group(1).strip()
        main_body = metar_text[:match.start()].strip()
        return main_body, remarks
    return metar_text.strip(), None


def parse_metar(raw: str) -> dict:
    """
    Parse METAR text into structured data.
    Supports US and International METAR formats.
    
    Args:
        raw: Raw METAR text string
        
    Returns:
        Dictionary with parsed METAR data:
        {
            "station": str,
            "time": {},
            "wind": {},
            "visibility": {},
            "weather": [],
            "clouds": [],
            "temperature": float or None,
            "dewpoint": float or None,
            "altimeter": float or None,
            "raw_tokens": [],
            "remarks": str or None
        }
    """
    # Normalize whitespace
    normalized = ' '.join(raw.split())
    
    # Split remarks section
    main_body, remarks = _split_remarks(normalized)
    
    # Tokenize main body
    tokens = main_body.split()
    
    # Initialize result dictionary
    result = {
        "station": None,
        "time": None,
        "wind": None,
        "visibility": None,
        "weather": [],
        "clouds": [],
        "temperature": None,
        "dewpoint": None,
        "altimeter": None,
        "raw_tokens": [],
        "remarks": remarks
    }
    
    # Parse station identifier
    station, tokens = _parse_station(tokens)
    result["station"] = station
    
    # Parse time group
    time, tokens = _parse_time(tokens)
    result["time"] = time
    
    # Parse wind
    wind, tokens = _parse_wind(tokens)
    result["wind"] = wind
    
    # Parse visibility
    visibility, tokens = _parse_visibility(tokens)
    result["visibility"] = visibility
    
    # Parse weather phenomena
    weather, tokens = _parse_weather(tokens)
    result["weather"] = weather
    
    # Parse clouds
    clouds, tokens = _parse_clouds(tokens)
    result["clouds"] = clouds
    
    # Parse temperature/dewpoint
    temp, dewpoint, tokens = _parse_temp_dewpoint(tokens)
    result["temperature"] = temp
    result["dewpoint"] = dewpoint
    
    # Parse altimeter
    altimeter, tokens = _parse_altimeter(tokens)
    result["altimeter"] = altimeter
    
    # Collect any remaining unmatched tokens
    result["raw_tokens"] = tokens
    
    return result


def _parse_taf_header(raw: str) -> Tuple[Optional[str], Optional[Dict], Optional[Dict], List[str]]:
    """
    Parse TAF header: TAF station, issue time, valid period.
    
    Args:
        raw: Raw TAF text
        
    Returns:
        Tuple of (station, issue_time_dict, valid_period_dict, remaining_tokens)
    """
    # Normalize whitespace
    normalized = ' '.join(raw.split())
    tokens = normalized.split()
    
    if not tokens or tokens[0].upper() != 'TAF':
        return None, None, None, tokens
    
    # Parse station (after TAF)
    station = None
    if len(tokens) > 1:
        match = STATION_PATTERN.match(tokens[1])
        if match:
            station = match.group(1)
    
    # Parse issue time (DDHHMMZ format)
    issue_time = None
    issue_time_str = None
    for i, token in enumerate(tokens):
        match = TAF_ISSUE_TIME_PATTERN.match(token)
        if match:
            issue_time = {
                "day": int(match.group(1)),
                "hour": int(match.group(2)),
                "minute": int(match.group(3))
            }
            issue_time_str = token
            break
    
    # Parse valid period (DDHH/DDHH format)
    valid_period = None
    valid_period_str = None
    for i, token in enumerate(tokens):
        match = TAF_VALID_PERIOD_PATTERN.match(token)
        if match:
            valid_period = {
                "start_day": int(match.group(1)),
                "start_hour": int(match.group(2)),
                "end_day": int(match.group(3)),
                "end_hour": int(match.group(4))
            }
            valid_period_str = token
            break
    
    # Remove header tokens from remaining tokens
    remaining = []
    skip_next = False
    for i, token in enumerate(tokens):
        if skip_next:
            skip_next = False
            continue
        if token.upper() == 'TAF':
            skip_next = True
            continue
        if token == issue_time_str or token == valid_period_str:
            continue
        if STATION_PATTERN.match(token) and token == station:
            continue
        remaining.append(token)
    
    return station, issue_time, valid_period, remaining


def _parse_taf_time_to_datetime(day: int, hour: int, issue_time: Dict, year: int, month: int) -> datetime:
    """
    Convert TAF time (day, hour) to datetime object.
    Handles month/year rollovers.
    
    Args:
        day: Day of month (1-31)
        hour: Hour (0-23)
        issue_time: Issue time dict with day/hour
        year: Base year
        month: Base month
        
    Returns:
        datetime object
    """
    # Determine if we've rolled over to next month
    issue_day = issue_time.get("day", day)
    
    if day < issue_day:
        # Rolled over to next month
        month += 1
        if month > 12:
            month = 1
            year += 1
    
    try:
        return datetime(year, month, day, hour, 0, 0)
    except ValueError:
        # Handle invalid dates (e.g., Feb 30)
        # Try to adjust
        if day > 28:
            # Move to last day of month
            if month in [1, 3, 5, 7, 8, 10, 12]:
                day = 31
            elif month in [4, 6, 9, 11]:
                day = 30
            else:
                day = 28
        return datetime(year, month, day, hour, 0, 0)


def _parse_taf_time_range(token: str, issue_time: Dict, base_date: datetime) -> Tuple[Optional[datetime], Optional[datetime]]:
    """
    Parse TAF time range (DDHH/DDHH format).
    
    Args:
        token: Time range token (e.g., "1518/1522" or "3118/0112")
        issue_time: Issue time dictionary
        base_date: Base datetime (from issue time)
        
    Returns:
        Tuple of (start_datetime, end_datetime)
    """
    match = TAF_TIME_RANGE_PATTERN.match(token)
    if not match:
        return None, None
    
    start_day = int(match.group(1))
    start_hour = int(match.group(2))
    end_day = int(match.group(3))
    end_hour = int(match.group(4))
    
    year = base_date.year
    month = base_date.month
    
    start_dt = _parse_taf_time_to_datetime(start_day, start_hour, issue_time, year, month)
    
    # For end time, check if it's in the same month or next
    if end_day < start_day:
        # Rolled over to next month
        end_month = month + 1
        end_year = year
        if end_month > 12:
            end_month = 1
            end_year += 1
    else:
        end_month = month
        end_year = year
    
    try:
        end_dt = datetime(end_year, end_month, end_day, end_hour, 0, 0)
    except ValueError:
        # Handle invalid dates
        if end_day > 28:
            if end_month in [1, 3, 5, 7, 8, 10, 12]:
                end_day = 31
            elif end_month in [4, 6, 9, 11]:
                end_day = 30
            else:
                end_day = 28
        end_dt = datetime(end_year, end_month, end_day, end_hour, 0, 0)
    
    return start_dt, end_dt


def _split_taf_into_groups(raw: str) -> List[str]:
    """
    Split TAF text into forecast groups.
    Groups start with: FM, TEMPO, BECMG, PROB30, PROB40, NSW
    Also captures initial conditions before first group.
    
    Args:
        raw: Raw TAF text
        
    Returns:
        List of group strings
    """
    # Normalize whitespace
    normalized = ' '.join(raw.split())
    
    # Find all group start positions
    group_patterns = [
        (r'\bFM\d{4}\b', 'FM'),
        (r'\bTEMPO\b', 'TEMPO'),
        (r'\bBECMG\b', 'BECMG'),
        (r'\bPROB\d{2}\b', 'PROB'),
        (r'\bNSW\b', 'NSW')
    ]
    
    positions = []
    for pattern, group_type in group_patterns:
        for match in re.finditer(pattern, normalized, re.IGNORECASE):
            positions.append((match.start(), group_type))
    
    # Sort by position
    positions.sort(key=lambda x: x[0])
    
    groups = []
    
    # If there are groups, check for initial conditions before first group
    if positions:
        first_group_start = positions[0][0]
        if first_group_start > 0:
            # There's text before the first group - this is initial conditions
            initial_text = normalized[:first_group_start].strip()
            if initial_text:
                groups.append(initial_text)
        
        # Extract all groups
        for i, (pos, group_type) in enumerate(positions):
            start = pos
            end = positions[i + 1][0] if i + 1 < len(positions) else len(normalized)
            group_text = normalized[start:end].strip()
            if group_text:
                groups.append(group_text)
    else:
        # No groups found, return entire text as one group (initial conditions)
        if normalized:
            groups.append(normalized)
    
    return groups


def _parse_forecast_group(group: str, issue_time: Dict, base_date: datetime) -> Dict[str, any]:
    """
    Parse a single forecast group (FM, TEMPO, BECMG, PROB30, etc.).
    
    Args:
        group: Forecast group text
        issue_time: Issue time dictionary
        base_date: Base datetime
        
    Returns:
        Dictionary with parsed group data
    """
    tokens = group.split()
    if not tokens:
        return {"type": "unknown", "raw": group}
    
    group_type = None
    start_dt = None
    end_dt = None
    remaining_tokens = []
    
    # Check for FM group
    fm_match = TAF_FM_PATTERN.match(tokens[0])
    if fm_match:
        group_type = "FM"
        # FMHHMM format: HHMM is hour and minute, not day and hour
        hour = int(fm_match.group(1))
        minute = int(fm_match.group(2))
        # Use the day from issue_time or base_date
        day = base_date.day
        # Create datetime for this hour/minute on the current day
        start_dt = datetime(base_date.year, base_date.month, day, hour, minute, 0)
        # Handle day rollover if hour is earlier than issue time hour
        if hour < issue_time.get("hour", 0):
            # Likely next day
            start_dt = start_dt + timedelta(days=1)
        remaining_tokens = tokens[1:]
    
    # Check for TEMPO
    elif TAF_TEMPO_PATTERN.match(tokens[0]):
        group_type = "TEMPO"
        # Look for time range in next token
        if len(tokens) > 1:
            time_range_match = TAF_TIME_RANGE_PATTERN.match(tokens[1])
            if time_range_match:
                start_dt, end_dt = _parse_taf_time_range(tokens[1], issue_time, base_date)
                remaining_tokens = tokens[2:]
            else:
                remaining_tokens = tokens[1:]
        else:
            remaining_tokens = []
    
    # Check for BECMG
    elif TAF_BECMG_PATTERN.match(tokens[0]):
        group_type = "BECMG"
        # Look for time range in next token
        if len(tokens) > 1:
            time_range_match = TAF_TIME_RANGE_PATTERN.match(tokens[1])
            if time_range_match:
                start_dt, end_dt = _parse_taf_time_range(tokens[1], issue_time, base_date)
                remaining_tokens = tokens[2:]
            else:
                remaining_tokens = tokens[1:]
        else:
            remaining_tokens = []
    
    # Check for PROB
    elif TAF_PROB_PATTERN.match(tokens[0]):
        prob_match = TAF_PROB_PATTERN.match(tokens[0])
        if prob_match:
            prob_value = int(prob_match.group(1))
            group_type = f"PROB{prob_value}"
            # Look for time range in next token
            if len(tokens) > 1:
                time_range_match = TAF_TIME_RANGE_PATTERN.match(tokens[1])
                if time_range_match:
                    start_dt, end_dt = _parse_taf_time_range(tokens[1], issue_time, base_date)
                    remaining_tokens = tokens[2:]
                else:
                    remaining_tokens = tokens[1:]
            else:
                remaining_tokens = []
    
    # Check for NSW
    elif TAF_NSW_PATTERN.match(tokens[0]):
        group_type = "NSW"
        remaining_tokens = tokens[1:]
        # NSW means no significant weather, so return early with empty conditions
        return {
            "type": "NSW",
            "start": None,
            "end": None,
            "wind": None,
            "visibility": None,
            "weather": [],
            "clouds": [],
            "raw": group
        }
    
    else:
        # Unknown group type, try to parse as continuation of previous group
        group_type = "CONTINUATION"
        remaining_tokens = tokens
    
    # Parse conditions using METAR parsing functions
    wind, remaining_tokens = _parse_wind(remaining_tokens)
    visibility, remaining_tokens = _parse_visibility(remaining_tokens)
    weather, remaining_tokens = _parse_weather(remaining_tokens)
    clouds, remaining_tokens = _parse_clouds(remaining_tokens)
    
    return {
        "type": group_type,
        "start": start_dt.isoformat() if start_dt else None,
        "end": end_dt.isoformat() if end_dt else None,
        "wind": wind,
        "visibility": visibility,
        "weather": weather,
        "clouds": clouds,
        "raw": group,
        "raw_tokens": remaining_tokens
    }


def parse_taf(text: str) -> dict:
    """
    Parse TAF text into structured forecast data.
    
    Args:
        text: Raw TAF text string
        
    Returns:
        Dictionary with parsed TAF data:
        {
            "station": str,
            "issue_time": dict,
            "valid_period": {
                "start": datetime,
                "end": datetime
            },
            "groups": [
                {
                    "type": "FM" | "TEMPO" | "BECMG" | "PROB30" | "PROB40" | "NSW",
                    "start": datetime or None,
                    "end": datetime or None,
                    "wind": {...},
                    "visibility": {...},
                    "weather": [...],
                    "clouds": [...],
                    "raw": str
                },
                ...
            ]
        }
    """
    # Normalize whitespace
    normalized = ' '.join(text.split())
    
    # Parse header
    station, issue_time, valid_period, remaining_tokens = _parse_taf_header(normalized)
    
    if not station or not issue_time:
        # If we can't parse header, return minimal structure
        return {
            "station": station,
            "issue_time": issue_time,
            "valid_period": None,
            "groups": [],
            "raw_text": text
        }
    
    # Create base datetime from issue time
    # We need to estimate year/month - use current date as base
    now = datetime.now()
    
    # Try to create base date, handling invalid days
    try:
        base_date = datetime(
            now.year,
            now.month,
            issue_time["day"],
            issue_time["hour"],
            issue_time["minute"],
            0
        )
    except ValueError:
        # Invalid day for this month, try previous month
        if now.month == 1:
            base_date = datetime(now.year - 1, 12, issue_time["day"], issue_time["hour"], issue_time["minute"], 0)
        else:
            base_date = datetime(now.year, now.month - 1, issue_time["day"], issue_time["hour"], issue_time["minute"], 0)
    
    # If issue day is much later in month than current day, might be previous month
    if issue_time["day"] > now.day + 7:
        # Likely previous month
        try:
            if base_date.month == 1:
                base_date = base_date.replace(year=base_date.year - 1, month=12)
            else:
                base_date = base_date.replace(month=base_date.month - 1)
        except ValueError:
            # If that fails, keep original base_date
            pass
    
    # Parse valid period
    valid_start = None
    valid_end = None
    if valid_period:
        valid_start = _parse_taf_time_to_datetime(
            valid_period["start_day"],
            valid_period["start_hour"],
            issue_time,
            base_date.year,
            base_date.month
        )
        valid_end = _parse_taf_time_to_datetime(
            valid_period["end_day"],
            valid_period["end_hour"],
            issue_time,
            base_date.year,
            base_date.month
        )
        # Handle month rollover for end date
        if valid_period["end_day"] < valid_period["start_day"]:
            if valid_end.month == 12:
                valid_end = valid_end.replace(year=valid_end.year + 1, month=1)
            else:
                valid_end = valid_end.replace(month=valid_end.month + 1)
    
    # Split into forecast groups
    # Reconstruct full text without header for group splitting
    groups_text = ' '.join(remaining_tokens)
    if not groups_text:
        # Try to extract groups from full text
        groups_text = normalized
    
    groups_raw = _split_taf_into_groups(groups_text)
    
    # Parse each group
    parsed_groups = []
    prev_fm_end = None
    
    for group_raw in groups_raw:
        # Check if this is initial conditions (doesn't start with a group keyword)
        is_initial = True
        first_token = group_raw.split()[0] if group_raw.split() else ""
        if (TAF_FM_PATTERN.match(first_token) or 
            TAF_TEMPO_PATTERN.match(first_token) or
            TAF_BECMG_PATTERN.match(first_token) or
            TAF_PROB_PATTERN.match(first_token) or
            TAF_NSW_PATTERN.match(first_token)):
            is_initial = False
        
        if is_initial:
            # This is initial conditions - parse as a continuation/initial group
            group_data = _parse_forecast_group(group_raw, issue_time, base_date)
            group_data["type"] = "INITIAL"
            # Set start time to valid period start
            if valid_start:
                group_data["start"] = valid_start.isoformat()
            parsed_groups.append(group_data)
        else:
            group_data = _parse_forecast_group(group_raw, issue_time, base_date)
            parsed_groups.append(group_data)
    
    # Set end times for groups
    for i, group in enumerate(parsed_groups):
        if group["type"] == "INITIAL" and group["end"] is None:
            # Find first FM group to set end time
            for j in range(i + 1, len(parsed_groups)):
                if parsed_groups[j]["type"] == "FM" and parsed_groups[j]["start"]:
                    group["end"] = parsed_groups[j]["start"]
                    break
            # If no FM group found, use valid period end
            if group["end"] is None and valid_end:
                group["end"] = valid_end.isoformat()
        elif group["type"] == "FM" and group["end"] is None:
            # Find next FM group
            for j in range(i + 1, len(parsed_groups)):
                if parsed_groups[j]["type"] == "FM" and parsed_groups[j]["start"]:
                    group["end"] = parsed_groups[j]["start"]
                    break
            # If no next FM group, use valid period end
            if group["end"] is None and valid_end:
                group["end"] = valid_end.isoformat()
    
    return {
        "station": station,
        "issue_time": {
            "day": issue_time["day"],
            "hour": issue_time["hour"],
            "minute": issue_time["minute"],
            "datetime": base_date.isoformat()
        },
        "valid_period": {
            "start": valid_start.isoformat() if valid_start else None,
            "end": valid_end.isoformat() if valid_end else None
        },
        "groups": parsed_groups
    }

