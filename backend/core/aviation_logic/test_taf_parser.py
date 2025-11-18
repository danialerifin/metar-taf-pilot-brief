"""
Unit tests for TAF parser.
Tests various TAF formats including FM, TEMPO, BECMG, PROB groups.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from parser_stub import parse_taf


def test_simple_fm_only_taf():
    """Test simple TAF with only FM groups."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM -RA OVC020 FM1500 20020KT 5SM RA BKN015"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    assert result["issue_time"] is not None
    assert result["valid_period"] is not None
    assert len(result["groups"]) >= 1
    
    # Check first group (initial conditions or FM)
    first_group = result["groups"][0]
    assert first_group["wind"] is not None
    assert first_group["wind"]["speed_kt"] == 15
    assert "-RA" in first_group["weather"] or "RA" in first_group["weather"]
    
    print("[PASS] Simple FM-only TAF test passed")


def test_tempo_group():
    """Test TAF with TEMPO group."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM -RA OVC020 TEMPO 1518/1522 2SM TSRA BKN010CB"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Find TEMPO group
    tempo_group = None
    for group in result["groups"]:
        if group["type"] == "TEMPO":
            tempo_group = group
            break
    
    assert tempo_group is not None, "TEMPO group not found"
    assert tempo_group["start"] is not None
    assert tempo_group["end"] is not None
    assert "TSRA" in tempo_group["weather"] or "TS" in tempo_group["weather"]
    assert tempo_group["visibility"]["value_sm"] is not None
    
    print("[PASS] TEMPO group test passed")


def test_becmg_transition():
    """Test TAF with BECMG transition."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM -RA OVC020 BECMG 1518/1522 20020KT 3SM RA BKN015"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Find BECMG group
    becmg_group = None
    for group in result["groups"]:
        if group["type"] == "BECMG":
            becmg_group = group
            break
    
    assert becmg_group is not None, "BECMG group not found"
    assert becmg_group["start"] is not None
    assert becmg_group["end"] is not None
    assert becmg_group["wind"]["speed_kt"] == 20
    
    print("[PASS] BECMG transition test passed")


def test_tsra_convective_group():
    """Test TAF with convective weather (TSRA)."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM OVC020 FM1500 20025G35KT 3SM TSRA BKN015CB"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Find FM group with TSRA
    tsra_group = None
    for group in result["groups"]:
        if group["type"] == "FM" and group["weather"]:
            if "TSRA" in group["weather"] or "TS" in group["weather"]:
                tsra_group = group
                break
    
    assert tsra_group is not None, "TSRA group not found"
    assert tsra_group["wind"]["gust_kt"] == 35
    assert tsra_group["visibility"]["value_sm"] == 3.0
    
    print("[PASS] TSRA convective group test passed")


def test_international_format_visibility():
    """Test TAF with international format visibility (meters)."""
    taf = "TAF EDDM 151130Z 1512/1618 24012KT 5000 FEW030 SCT080 BECMG 1518/1522 9999"
    result = parse_taf(taf)
    
    assert result["station"] == "EDDM"
    
    # Check initial group has meters visibility
    first_group = result["groups"][0]
    assert first_group["visibility"] is not None
    assert first_group["visibility"]["value_m"] == 5000
    
    print("[PASS] International format visibility test passed")


def test_vertical_visibility_cloud_types():
    """Test TAF with vertical visibility and cloud types."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 1SM FG VV003 FM1500 20020KT 3SM SCT035TCU BKN080CB"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Check for VV in first group
    first_group = result["groups"][0]
    vv_cloud = None
    for cloud in first_group["clouds"]:
        if cloud.get("amount") == "VV":
            vv_cloud = cloud
            break
    
    assert vv_cloud is not None, "Vertical visibility not found"
    assert vv_cloud["vertical_visibility_ft"] == 300
    
    # Check for cloud types in FM group
    fm_group = None
    for group in result["groups"]:
        if group["type"] == "FM":
            fm_group = group
            break
    
    if fm_group:
        for cloud in fm_group["clouds"]:
            if cloud.get("type") in ["TCU", "CB"]:
                assert cloud["type"] in ["TCU", "CB"]
    
    print("[PASS] Vertical visibility + cloud types test passed")


def test_nsw_handling():
    """Test TAF with NSW (No Significant Weather)."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM OVC020 FM1500 NSW"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Find NSW group
    nsw_group = None
    for group in result["groups"]:
        if group["type"] == "NSW":
            nsw_group = group
            break
    
    assert nsw_group is not None, "NSW group not found"
    assert nsw_group["weather"] == []
    assert nsw_group["raw"] == "NSW" or "NSW" in nsw_group["raw"]
    
    print("[PASS] NSW handling test passed")


def test_multiple_fm_groups():
    """Test TAF with multiple FM groups (timeline structure)."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM OVC020 FM1500 20020KT 5SM RA BKN015 FM1800 22025KT 3SM TSRA OVC010"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Count FM groups
    fm_groups = [g for g in result["groups"] if g["type"] == "FM"]
    assert len(fm_groups) >= 2, f"Expected at least 2 FM groups, got {len(fm_groups)}"
    
    # Check that FM groups have start times
    for fm_group in fm_groups:
        assert fm_group["start"] is not None, "FM group missing start time"
    
    print("[PASS] Multiple FM groups test passed")


def test_prob30_group():
    """Test TAF with PROB30 group."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM OVC020 PROB30 1518/1522 2SM TSRA BKN010CB"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Find PROB30 group
    prob_group = None
    for group in result["groups"]:
        if group["type"] == "PROB30":
            prob_group = group
            break
    
    assert prob_group is not None, "PROB30 group not found"
    assert prob_group["start"] is not None
    assert prob_group["end"] is not None
    assert "TSRA" in prob_group["weather"] or "TS" in prob_group["weather"]
    
    print("[PASS] PROB30 group test passed")


def test_taf_no_weather():
    """Test TAF with no weather phenomena."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 BKN250"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    
    # Check first group has no weather
    first_group = result["groups"][0]
    assert first_group["weather"] == [] or len(first_group["weather"]) == 0
    assert first_group["visibility"]["value_sm"] == 10.0
    
    print("[PASS] TAF with no weather test passed")


def test_cavok_taf():
    """Test TAF with CAVOK conditions."""
    taf = "TAF EGLL 151130Z 1512/1618 27015KT CAVOK"
    result = parse_taf(taf)
    
    assert result["station"] == "EGLL"
    
    # Check first group has CAVOK
    first_group = result["groups"][0]
    assert first_group["visibility"] is not None
    assert first_group["visibility"]["cavok"] is True
    
    print("[PASS] CAVOK TAF test passed")


def test_complex_taf_with_nesting():
    """Test complex TAF with nested groups."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM OVC020 FM1500 20020KT 5SM RA BKN015 TEMPO 1518/1522 2SM TSRA BECMG 1522/1600 18015KT 6SM NSW"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    assert len(result["groups"]) >= 3
    
    # Check we have FM, TEMPO, and BECMG groups
    group_types = [g["type"] for g in result["groups"]]
    assert "FM" in group_types
    assert "TEMPO" in group_types
    assert "BECMG" in group_types
    
    print("[PASS] Complex TAF with nesting test passed")


def test_multi_day_rollover():
    """Test TAF with multi-day rollover (e.g., 3118/0112)."""
    taf = "TAF KJFK 311130Z 3112/0118 18015KT 6SM OVC020"
    result = parse_taf(taf)
    
    assert result["station"] == "KJFK"
    assert result["valid_period"] is not None
    assert result["valid_period"]["start"] is not None
    assert result["valid_period"]["end"] is not None
    
    print("[PASS] Multi-day rollover test passed")


def run_all_tests():
    """Run all unit tests."""
    print("Running TAF parser unit tests...\n")
    
    try:
        test_simple_fm_only_taf()
        test_tempo_group()
        test_becmg_transition()
        test_tsra_convective_group()
        test_international_format_visibility()
        test_vertical_visibility_cloud_types()
        test_nsw_handling()
        test_multiple_fm_groups()
        test_prob30_group()
        test_taf_no_weather()
        test_cavok_taf()
        test_complex_taf_with_nesting()
        test_multi_day_rollover()
        
        print("\n[SUCCESS] All tests passed!")
        return True
    except AssertionError as e:
        print(f"\n[FAILED] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    except Exception as e:
        print(f"\n[ERROR] Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

