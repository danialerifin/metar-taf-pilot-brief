"""
METAR-based risk computation engine.
Evaluates flight risk based on parsed METAR data using VFR guidance thresholds.
Also includes TAF-based future risk assessment.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta


# Risk thresholds - easily configurable constants
RISK_THRESHOLDS = {
    "ceiling": {
        "vfr_min_ft": 3000,      # VFR: >= 3000 ft
        "mvfr_min_ft": 1000,     # MVFR: 1000-2999 ft
        "ifr_min_ft": 500,       # IFR: 500-999 ft
        # LIFR: < 500 ft
    },
    "visibility": {
        "vfr_min_sm": 5.0,       # VFR: >= 5 SM
        "mvfr_min_sm": 3.0,      # MVFR: 3-4.9 SM
        "ifr_min_sm": 1.0,       # IFR: 1-2.9 SM
        # LIFR: < 1 SM
    },
    "wind": {
        "green_max_kt": 15,      # Green: <= 15 kt
        "yellow_max_kt": 25,     # Yellow: 16-25 kt
        # Red: > 25 kt
    },
    "weather": {
        "red_codes": [
            "+TSRA", "TSRA", "TS", "+TS", "VCTS",
            "+RA", "+SN", "+DZ", "+PL", "+GR",
            "FG", "FZRA", "FZDZ", "FZFG", "GR", "GS",
            "SQ", "FC", "SS", "DS", "VA"
        ],
        "yellow_codes": [
            "-RA", "RA", "-SN", "SN", "-DZ", "DZ",
            "BR", "HZ", "FU", "DU", "SA", "PY", "PO"
        ]
    }
}


def _evaluate_ceiling_risk(metar: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate ceiling risk based on lowest significant cloud layer.
    
    Args:
        metar: Parsed METAR dictionary
        
    Returns:
        Dictionary with ceiling risk assessment
    """
    clouds = metar.get("clouds", [])
    thresholds = RISK_THRESHOLDS["ceiling"]
    
    # Find lowest significant ceiling (BKN, OVC, or VV)
    lowest_ceiling = None
    ceiling_cloud = None
    
    for cloud in clouds:
        amount = cloud.get("amount", "")
        if amount in ["BKN", "OVC", "VV"]:
            if amount == "VV":
                height = cloud.get("vertical_visibility_ft")
            else:
                height = cloud.get("height_ft")
            
            if height is not None:
                if lowest_ceiling is None or height < lowest_ceiling:
                    lowest_ceiling = height
                    ceiling_cloud = cloud
    
    # Determine category and risk
    if lowest_ceiling is None:
        # No significant ceiling - treat as VFR/unlimited
        return {
            "category": "VFR",
            "risk": "green",
            "ceiling_ft": None,
            "reason": "No significant ceiling: VFR conditions"
        }
    
    if lowest_ceiling >= thresholds["vfr_min_ft"]:
        category = "VFR"
        risk = "green"
        reason = f"Ceiling {lowest_ceiling} ft: VFR"
    elif lowest_ceiling >= thresholds["mvfr_min_ft"]:
        category = "MVFR"
        risk = "yellow"
        reason = f"Ceiling {lowest_ceiling} ft: MVFR"
    elif lowest_ceiling >= thresholds["ifr_min_ft"]:
        category = "IFR"
        risk = "red"
        reason = f"Ceiling {lowest_ceiling} ft: IFR"
    else:
        category = "LIFR"
        risk = "red"
        reason = f"Ceiling {lowest_ceiling} ft: LIFR (Low IFR)"
    
    return {
        "category": category,
        "risk": risk,
        "ceiling_ft": lowest_ceiling,
        "reason": reason
    }


def _evaluate_visibility_risk(metar: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate visibility risk.
    
    Args:
        metar: Parsed METAR dictionary
        
    Returns:
        Dictionary with visibility risk assessment
    """
    visibility = metar.get("visibility")
    thresholds = RISK_THRESHOLDS["visibility"]
    
    if visibility is None:
        return {
            "category": "unknown",
            "risk": "unknown",
            "visibility_sm": None,
            "reason": "Visibility data not available"
        }
    
    # Check for CAVOK
    if visibility.get("cavok", False):
        return {
            "category": "VFR",
            "risk": "green",
            "visibility_sm": None,
            "reason": "CAVOK: Ceiling and Visibility OK"
        }
    
    # Get visibility in statute miles
    vis_sm = visibility.get("value_sm")
    
    if vis_sm is None:
        # Try to convert from meters
        vis_m = visibility.get("value_m")
        if vis_m is not None:
            vis_sm = vis_m * 0.000621371  # meters to statute miles
        else:
            return {
                "category": "unknown",
                "risk": "unknown",
                "visibility_sm": None,
                "reason": "Visibility value not available"
            }
    
    # Determine category and risk
    if vis_sm >= thresholds["vfr_min_sm"]:
        category = "VFR"
        risk = "green"
        reason = f"Visibility {vis_sm:.1f} SM: VFR"
    elif vis_sm >= thresholds["mvfr_min_sm"]:
        category = "MVFR"
        risk = "yellow"
        reason = f"Visibility {vis_sm:.1f} SM: MVFR"
    elif vis_sm >= thresholds["ifr_min_sm"]:
        category = "IFR"
        risk = "red"
        reason = f"Visibility {vis_sm:.1f} SM: IFR"
    else:
        category = "LIFR"
        risk = "red"
        reason = f"Visibility {vis_sm:.1f} SM: LIFR (Low IFR)"
    
    return {
        "category": category,
        "risk": risk,
        "visibility_sm": vis_sm,
        "reason": reason
    }


def _evaluate_wind_risk(metar: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate wind risk based on wind speed and gusts.
    
    Args:
        metar: Parsed METAR dictionary
        
    Returns:
        Dictionary with wind risk assessment
    """
    wind = metar.get("wind")
    thresholds = RISK_THRESHOLDS["wind"]
    
    if wind is None:
        return {
            "risk": "unknown",
            "speed_kt": None,
            "gust_kt": None,
            "reason": "Wind data not available"
        }
    
    speed_kt = wind.get("speed_kt")
    gust_kt = wind.get("gust_kt")
    
    if speed_kt is None:
        return {
            "risk": "unknown",
            "speed_kt": None,
            "gust_kt": gust_kt,
            "reason": "Wind speed not available"
        }
    
    # Use gust speed if available, otherwise use sustained speed
    effective_speed = gust_kt if gust_kt is not None else speed_kt
    
    # Determine risk level
    if effective_speed <= thresholds["green_max_kt"]:
        risk = "green"
        if gust_kt:
            reason = f"Wind {speed_kt} kt, gusts to {gust_kt} kt: light wind"
        else:
            reason = f"Wind {speed_kt} kt: light wind"
    elif effective_speed <= thresholds["yellow_max_kt"]:
        risk = "yellow"
        if gust_kt:
            reason = f"Wind {speed_kt} kt, gusts to {gust_kt} kt: moderate wind"
        else:
            reason = f"Wind {speed_kt} kt: moderate wind"
    else:
        risk = "red"
        if gust_kt:
            reason = f"Wind {speed_kt} kt, gusts to {gust_kt} kt: strong wind"
        else:
            reason = f"Wind {speed_kt} kt: strong wind"
    
    # Add note about variable wind if applicable
    if wind.get("variable", False):
        reason += " (variable direction)"
    elif wind.get("variable_from") is not None:
        reason += f" (variable {wind.get('variable_from')}-{wind.get('variable_to')})"
    
    return {
        "risk": risk,
        "speed_kt": speed_kt,
        "gust_kt": gust_kt,
        "effective_speed_kt": effective_speed,
        "reason": reason
    }


def _evaluate_weather_risk(metar: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate weather phenomena risk.
    
    Args:
        metar: Parsed METAR dictionary
        
    Returns:
        Dictionary with weather risk assessment
    """
    weather_codes = metar.get("weather", [])
    thresholds = RISK_THRESHOLDS["weather"]
    
    if not weather_codes:
        return {
            "risk": "green",
            "codes": [],
            "reason": "No significant weather phenomena"
        }
    
    # Check for highest risk weather codes
    risk_level = "green"
    worst_codes = []
    
    for code in weather_codes:
        code_upper = code.upper()
        
        # Check if it's a red-level weather code
        if any(red_code in code_upper for red_code in thresholds["red_codes"]):
            if risk_level != "red":
                worst_codes = []
            risk_level = "red"
            worst_codes.append(code)
        # Check if it's a yellow-level weather code (only if not already red)
        elif risk_level != "red" and any(yellow_code in code_upper for yellow_code in thresholds["yellow_codes"]):
            if risk_level != "yellow":
                worst_codes = []
            risk_level = "yellow"
            worst_codes.append(code)
    
    # Generate reason string
    if risk_level == "red":
        if worst_codes:
            reason = f"Severe weather conditions: {', '.join(worst_codes)}"
        else:
            reason = f"Severe weather conditions: {', '.join(weather_codes)}"
    elif risk_level == "yellow":
        if worst_codes:
            reason = f"Moderate weather conditions: {', '.join(worst_codes)}"
        else:
            reason = f"Moderate weather conditions: {', '.join(weather_codes)}"
    else:
        reason = f"Light weather: {', '.join(weather_codes)}"
    
    return {
        "risk": risk_level,
        "codes": weather_codes,
        "worst_codes": worst_codes if worst_codes else weather_codes,
        "reason": reason
    }


def _combine_risks(components: Dict[str, Dict[str, Any]]) -> str:
    """
    Combine individual component risks into overall risk.
    
    Args:
        components: Dictionary of component risk assessments
        
    Returns:
        Overall risk level: "green", "yellow", or "red"
    """
    risk_scores = {
        "green": 0,
        "yellow": 1,
        "red": 2,
        "unknown": -1  # Don't count unknown in overall risk
    }
    
    scores = []
    for component_name, component_data in components.items():
        risk = component_data.get("risk", "unknown")
        if risk != "unknown":
            scores.append(risk_scores.get(risk, 0))
    
    if not scores:
        return "unknown"
    
    max_score = max(scores)
    
    if max_score >= 2:  # Any red
        return "red"
    elif max_score >= 1:  # Any yellow
        return "yellow"
    else:
        return "green"


def compute_risk_from_metar(metar: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute flight risk assessment from parsed METAR data.
    
    Evaluates risk across multiple dimensions:
    - Ceiling (based on lowest BKN/OVC/VV cloud layer)
    - Visibility (statute miles or meters)
    - Wind speed (sustained and gusts)
    - Weather phenomena (precipitation, storms, obscurations)
    
    Args:
        metar: Parsed METAR dictionary (output from parse_metar)
        
    Returns:
        Dictionary with risk assessment:
        {
            "overall_risk": "green" | "yellow" | "red",
            "reasons": [list of human-readable strings],
            "components": {
                "ceiling": {...},
                "visibility": {...},
                "wind": {...},
                "weather": {...}
            }
        }
    """
    # Evaluate each risk dimension
    ceiling_risk = _evaluate_ceiling_risk(metar)
    visibility_risk = _evaluate_visibility_risk(metar)
    wind_risk = _evaluate_wind_risk(metar)
    weather_risk = _evaluate_weather_risk(metar)
    
    # Combine into components dictionary
    components = {
        "ceiling": ceiling_risk,
        "visibility": visibility_risk,
        "wind": wind_risk,
        "weather": weather_risk
    }
    
    # Determine overall risk
    overall_risk = _combine_risks(components)
    
    # Collect reasons (only include non-green components)
    reasons = []
    for component_name, component_data in components.items():
        risk = component_data.get("risk", "unknown")
        if risk not in ["green", "unknown"]:
            reason = component_data.get("reason", "")
            if reason:
                reasons.append(reason)
    
    # If no specific reasons but overall is not green, add a generic message
    if not reasons and overall_risk != "green":
        reasons.append("Multiple factors contributing to elevated risk")
    
    return {
        "overall_risk": overall_risk,
        "reasons": reasons,
        "components": components
    }


def _is_severe_convective_weather(weather_codes: List[str]) -> bool:
    """
    Check if weather codes indicate severe convective conditions.
    
    Args:
        weather_codes: List of weather codes
        
    Returns:
        True if severe convective weather is present
    """
    severe_codes = ["TSRA", "TS", "+TS", "+TSRA", "VCTS", "FZRA", "FZDZ", "GR", "SQ", "FC"]
    for code in weather_codes:
        code_upper = code.upper()
        if any(severe in code_upper for severe in severe_codes):
            return True
    return False


def compute_risk_for_taf_group(group: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate risk for a single TAF forecast group.
    Uses the same risk evaluation logic as METAR, with special handling
    for TEMPO, BECMG, PROB30/PROB40, and NSW groups.
    
    Args:
        group: Parsed TAF group dictionary with wind, visibility, weather, clouds
        
    Returns:
        Dictionary with risk assessment for the group:
        {
            "risk": "green" | "yellow" | "red",
            "components": {...},
            "reasons": [...],
            "start": datetime string or None,
            "end": datetime string or None,
            "type": "FM" | "TEMPO" | "BECMG" | "INITIAL" | "PROB30" | "NSW"
        }
    """
    group_type = group.get("type", "UNKNOWN")
    
    # Convert TAF group to METAR-like structure for evaluation
    metar_like = {
        "wind": group.get("wind"),
        "visibility": group.get("visibility"),
        "weather": group.get("weather", []),
        "clouds": group.get("clouds", [])
    }
    
    # Evaluate each risk dimension using existing METAR functions
    ceiling_risk = _evaluate_ceiling_risk(metar_like)
    visibility_risk = _evaluate_visibility_risk(metar_like)
    wind_risk = _evaluate_wind_risk(metar_like)
    weather_risk = _evaluate_weather_risk(metar_like)
    
    # Special handling for NSW
    if group_type == "NSW":
        weather_risk = {
            "risk": "green",
            "codes": [],
            "worst_codes": [],
            "reason": "No significant weather (NSW)"
        }
    
    # Special handling for TEMPO groups
    if group_type == "TEMPO":
        # Downgrade risk by one level unless severe convective
        is_severe = _is_severe_convective_weather(weather_risk.get("codes", []))
        
        if not is_severe:
            # Downgrade each component by one level
            risk_scores = {"green": 0, "yellow": 1, "red": 2}
            
            for component in [ceiling_risk, visibility_risk, wind_risk, weather_risk]:
                current_risk = component.get("risk", "green")
                current_score = risk_scores.get(current_risk, 0)
                if current_score > 0:
                    new_score = current_score - 1
                    new_risk = [k for k, v in risk_scores.items() if v == new_score][0]
                    component["risk"] = new_risk
                    component["reason"] = f"TEMPO: {component.get('reason', '')}"
    
    # Special handling for PROB30/PROB40 groups
    if group_type.startswith("PROB"):
        prob_value = group_type.replace("PROB", "")
        is_severe = _is_severe_convective_weather(weather_risk.get("codes", []))
        
        # Max risk is yellow unless severe convective
        if not is_severe:
            # Cap all components at yellow
            for component in [ceiling_risk, visibility_risk, wind_risk, weather_risk]:
                if component.get("risk") == "red":
                    component["risk"] = "yellow"
                    component["reason"] = f"{prob_value}% probability: {component.get('reason', '')}"
        else:
            # Severe convective - keep red but mark as probabilistic
            weather_risk["probabilistic_red"] = True
            weather_risk["reason"] = f"{prob_value}% probability of {', '.join(weather_risk.get('worst_codes', []))}"
    
    # Combine into components dictionary
    components = {
        "ceiling": ceiling_risk,
        "visibility": visibility_risk,
        "wind": wind_risk,
        "weather": weather_risk
    }
    
    # Determine overall risk
    overall_risk = _combine_risks(components)
    
    # Collect reasons (only include non-green components)
    reasons = []
    for component_name, component_data in components.items():
        risk = component_data.get("risk", "unknown")
        if risk not in ["green", "unknown"]:
            reason = component_data.get("reason", "")
            if reason:
                reasons.append(reason)
    
    return {
        "risk": overall_risk,
        "components": components,
        "reasons": reasons,
        "start": group.get("start"),
        "end": group.get("end"),
        "type": group_type
    }


def compute_future_risk_from_taf(taf: Dict[str, Any], horizon_hours: int = 6) -> Dict[str, Any]:
    """
    Compute future risk assessment from parsed TAF data.
    Builds a timeline of risk assessments and identifies worst-case scenarios.
    
    Args:
        taf: Parsed TAF dictionary (output from parse_taf)
        horizon_hours: Number of hours into the future to analyze (default: 6)
        
    Returns:
        Dictionary with future risk assessment:
        {
            "now_risk": "green" | "yellow" | "red",
            "max_risk_next_1h": "green" | "yellow" | "red",
            "max_risk_next_2h": "green" | "yellow" | "red",
            "max_risk_next_3h": "green" | "yellow" | "red",
            "max_risk_in_horizon": "green" | "yellow" | "red",
            "timeline": [
                {
                    "start": datetime string,
                    "end": datetime string or None,
                    "type": "FM" | "TEMPO" | ...,
                    "risk": "green" | "yellow" | "red",
                    "reasons": [...]
                },
                ...
            ],
            "transitions": [
                {
                    "from": "green",
                    "to": "yellow",
                    "time": datetime string,
                    "reason": "..."
                },
                ...
            ]
        }
    """
    if not taf or not taf.get("groups"):
        return {
            "now_risk": "unknown",
            "max_risk_next_1h": "unknown",
            "max_risk_next_2h": "unknown",
            "max_risk_next_3h": "unknown",
            "max_risk_in_horizon": "unknown",
            "timeline": [],
            "transitions": []
        }
    
    # Get issue time
    issue_time_str = taf.get("issue_time", {}).get("datetime")
    if not issue_time_str:
        # Fallback to current time
        issue_time = datetime.now()
    else:
        try:
            issue_time = datetime.fromisoformat(issue_time_str.replace('Z', '+00:00').replace('+00:00', ''))
        except:
            issue_time = datetime.now()
    
    # Calculate horizon end time
    horizon_end = issue_time + timedelta(hours=horizon_hours)
    
    # Evaluate risk for each group
    evaluated_groups = []
    for group in taf.get("groups", []):
        group_risk = compute_risk_for_taf_group(group)
        
        # Parse start/end times
        start_time = None
        end_time = None
        
        if group_risk.get("start"):
            try:
                start_time = datetime.fromisoformat(group_risk["start"].replace('Z', '+00:00').replace('+00:00', ''))
            except:
                pass
        
        if group_risk.get("end"):
            try:
                end_time = datetime.fromisoformat(group_risk["end"].replace('Z', '+00:00').replace('+00:00', ''))
            except:
                pass
        
        # For INITIAL groups without start time, use valid period start or issue time
        if group_risk["type"] == "INITIAL" and not start_time:
            valid_start_str = taf.get("valid_period", {}).get("start")
            if valid_start_str:
                try:
                    start_time = datetime.fromisoformat(valid_start_str.replace('Z', '+00:00').replace('+00:00', ''))
                except:
                    start_time = issue_time
            else:
                start_time = issue_time
        
        # For groups without end time, use next group's start or horizon end
        if not end_time:
            # Will be set later if needed
            pass
        
        # Only exclude groups that are completely outside the horizon window
        if start_time and start_time > horizon_end:
            continue
        if end_time and end_time < issue_time:
            continue
        
        # If no start time but we have an end time, and end is in horizon, include it
        if not start_time and end_time and end_time >= issue_time:
            start_time = issue_time
        
        group_risk["start_time"] = start_time
        group_risk["end_time"] = end_time
        evaluated_groups.append(group_risk)
    
    # Sort timeline by start time
    evaluated_groups.sort(key=lambda x: x["start_time"] if x["start_time"] else datetime.min)
    
    # Build timeline (convert datetime objects back to ISO strings)
    timeline = []
    for group in evaluated_groups:
        timeline.append({
            "start": group["start"],
            "end": group["end"],
            "type": group["type"],
            "risk": group["risk"],
            "reasons": group["reasons"]
        })
    
    # Determine "now" risk (first group or initial conditions)
    now_risk = "green"
    if evaluated_groups:
        # Find group that contains issue_time
        for group in evaluated_groups:
            start = group["start_time"]
            end = group["end_time"] or horizon_end
            
            if start and start <= issue_time and (not end or issue_time <= end):
                now_risk = group["risk"]
                break
        else:
            # Use first group if no match
            now_risk = evaluated_groups[0]["risk"]
    
    # Calculate max risks for different time horizons
    risk_scores = {"green": 0, "yellow": 1, "red": 2}
    
    def get_max_risk_in_window(start_offset_hours: int, end_offset_hours: int) -> str:
        """Get maximum risk in a time window."""
        window_start = issue_time + timedelta(hours=start_offset_hours)
        window_end = issue_time + timedelta(hours=end_offset_hours)
        
        max_score = 0
        for group in evaluated_groups:
            group_start = group["start_time"]
            group_end = group["end_time"] or horizon_end
            
            if not group_start:
                continue
            
            # Check if group intersects with window
            if group_start <= window_end and (not group_end or group_end >= window_start):
                score = risk_scores.get(group["risk"], 0)
                max_score = max(max_score, score)
        
        # Convert score back to risk level
        if max_score >= 2:
            return "red"
        elif max_score >= 1:
            return "yellow"
        else:
            return "green"
    
    max_risk_next_1h = get_max_risk_in_window(0, 1)
    max_risk_next_2h = get_max_risk_in_window(0, 2)
    max_risk_next_3h = get_max_risk_in_window(0, 3)
    max_risk_in_horizon = get_max_risk_in_window(0, horizon_hours)
    
    # Detect risk transitions
    transitions = []
    prev_risk = None
    prev_end = None
    
    for i, group in enumerate(evaluated_groups):
        current_risk = group["risk"]
        current_start = group["start_time"]
        
        if prev_risk and current_risk != prev_risk and current_start:
            # Risk level changed
            transition = {
                "from": prev_risk,
                "to": current_risk,
                "time": group["start"],
                "reason": group["reasons"][0] if group["reasons"] else f"Risk change to {current_risk}"
            }
            transitions.append(transition)
        
        prev_risk = current_risk
        prev_end = group["end_time"]
    
    return {
        "now_risk": now_risk,
        "max_risk_next_1h": max_risk_next_1h,
        "max_risk_next_2h": max_risk_next_2h,
        "max_risk_next_3h": max_risk_next_3h,
        "max_risk_in_horizon": max_risk_in_horizon,
        "timeline": timeline,
        "transitions": transitions
    }


def compute_risk(metar: dict, taf: dict) -> dict:
    """
    Compute overall risk assessment based on METAR and TAF data.
    This function maintains backward compatibility with the existing API.
    
    Args:
        metar: Parsed METAR data dictionary
        taf: Parsed TAF data dictionary (not yet used)
        
    Returns:
        Dictionary with risk assessment
    """
    # For now, compute risk from METAR only
    # TAF integration can be added later
    risk_result = compute_risk_from_metar(metar)
    
    return {
        "overall_risk": risk_result["overall_risk"],
        "reasons": risk_result["reasons"],
        "components": risk_result["components"],
        "metar_data": metar,
        "taf_data": taf,
        "computed_at": "placeholder_timestamp"  # Can be enhanced with actual timestamp
    }

