"""
Unit tests for METAR risk engine.
Tests risk evaluation across different weather scenarios.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from parser_stub import parse_metar
from risk_engine_stub import compute_risk_from_metar


def test_clear_vfr_case():
    """Test clear VFR conditions -> overall 'green'."""
    metar_text = "KJFK 231451Z 18012KT 10SM FEW035 SCT100 BKN250 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "green", f"Expected green, got {result['overall_risk']}"
    assert result["components"]["ceiling"]["risk"] == "green"
    assert result["components"]["visibility"]["risk"] == "green"
    assert result["components"]["wind"]["risk"] == "green"
    assert result["components"]["weather"]["risk"] == "green"
    
    print("[PASS] Clear VFR case test passed")


def test_mvfr_ceiling_good_vis():
    """Test MVFR ceiling with good visibility -> overall 'yellow'."""
    metar_text = "KJFK 231451Z 18012KT 10SM BKN015 OVC080 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "yellow", f"Expected yellow, got {result['overall_risk']}"
    assert result["components"]["ceiling"]["risk"] == "yellow"
    assert result["components"]["ceiling"]["category"] == "MVFR"
    assert result["components"]["visibility"]["risk"] == "green"
    
    print("[PASS] MVFR ceiling + good vis test passed")


def test_ifr_visibility():
    """Test IFR visibility -> overall 'red'."""
    metar_text = "KJFK 231451Z 18012KT 1SM BR BKN008 OVC015 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "red", f"Expected red, got {result['overall_risk']}"
    assert result["components"]["visibility"]["risk"] == "red"
    assert result["components"]["visibility"]["category"] in ["IFR", "LIFR"]
    
    print("[PASS] IFR visibility test passed")


def test_lifr_ceiling():
    """Test LIFR ceiling -> overall 'red'."""
    metar_text = "KJFK 231451Z 18012KT 5SM BKN003 OVC010 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "red", f"Expected red, got {result['overall_risk']}"
    assert result["components"]["ceiling"]["risk"] == "red"
    assert result["components"]["ceiling"]["category"] == "LIFR"
    
    print("[PASS] LIFR ceiling test passed")


def test_strong_wind_gusts():
    """Test strong wind with gusts -> 'red' for wind."""
    metar_text = "KJFK 231451Z 18030G40KT 10SM FEW035 SCT100 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "red", f"Expected red, got {result['overall_risk']}"
    assert result["components"]["wind"]["risk"] == "red"
    assert result["components"]["wind"]["effective_speed_kt"] == 40
    
    print("[PASS] Strong wind/gusts test passed")


def test_moderate_wind():
    """Test moderate wind -> 'yellow' for wind."""
    metar_text = "KJFK 231451Z 18020KT 10SM FEW035 SCT100 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["components"]["wind"]["risk"] == "yellow"
    assert result["components"]["wind"]["speed_kt"] == 20
    
    print("[PASS] Moderate wind test passed")


def test_convective_weather():
    """Test convective weather (TSRA) -> 'red' for weather."""
    metar_text = "KJFK 231451Z 18012KT 10SM TSRA BKN035 OVC080 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "red", f"Expected red, got {result['overall_risk']}"
    assert result["components"]["weather"]["risk"] == "red"
    assert "TSRA" in result["components"]["weather"]["codes"] or "TS" in result["components"]["weather"]["codes"]
    
    print("[PASS] Convective weather (TSRA) test passed")


def test_moderate_precipitation():
    """Test moderate precipitation -> 'yellow' for weather."""
    metar_text = "KJFK 231451Z 18012KT 10SM -RA BKN035 OVC080 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["components"]["weather"]["risk"] == "yellow"
    assert "-RA" in result["components"]["weather"]["codes"] or "RA" in result["components"]["weather"]["codes"]
    
    print("[PASS] Moderate precipitation test passed")


def test_fog_conditions():
    """Test fog conditions -> 'red' for weather."""
    metar_text = "KJFK 231451Z 18012KT 2SM FG BKN008 OVC015 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["components"]["weather"]["risk"] == "red"
    assert "FG" in result["components"]["weather"]["codes"]
    
    print("[PASS] Fog conditions test passed")


def test_cavok_conditions():
    """Test CAVOK conditions -> all green."""
    metar_text = "EGLL 231530Z 27015KT CAVOK 12/08 Q1013"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "green"
    assert result["components"]["visibility"]["risk"] == "green"
    assert result["components"]["visibility"]["category"] == "VFR"
    
    print("[PASS] CAVOK conditions test passed")


def test_multiple_risk_factors():
    """Test multiple risk factors combining correctly."""
    metar_text = "KJFK 231451Z 18025G35KT 2SM -RA BR BKN015 OVC030 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["overall_risk"] == "red"
    # Should have multiple reasons
    assert len(result["reasons"]) >= 2
    
    print("[PASS] Multiple risk factors test passed")


def test_no_ceiling_vfr():
    """Test METAR with no significant ceiling -> VFR."""
    metar_text = "KJFK 231451Z 18012KT 10SM FEW035 SCT100 18/12 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["components"]["ceiling"]["risk"] == "green"
    assert result["components"]["ceiling"]["category"] == "VFR"
    
    print("[PASS] No ceiling VFR test passed")


def test_vertical_visibility():
    """Test vertical visibility (VV) as ceiling."""
    metar_text = "KORD 231800Z 18015KT 1SM FG VV003 10/09 A2992"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    assert result["components"]["ceiling"]["risk"] == "red"
    assert result["components"]["ceiling"]["category"] == "LIFR"
    assert result["components"]["ceiling"]["ceiling_ft"] == 300
    
    print("[PASS] Vertical visibility test passed")


def test_international_visibility():
    """Test international format visibility (meters)."""
    metar_text = "EDDM 232000Z 24012KT 1500 FEW030 SCT080 15/10 Q1015"
    metar = parse_metar(metar_text)
    result = compute_risk_from_metar(metar)
    
    # 1500 meters = ~0.93 SM, which is LIFR
    assert result["components"]["visibility"]["risk"] == "red"
    assert result["components"]["visibility"]["category"] in ["IFR", "LIFR"]
    
    print("[PASS] International visibility test passed")


def run_all_tests():
    """Run all unit tests."""
    print("Running METAR risk engine unit tests...\n")
    
    try:
        test_clear_vfr_case()
        test_mvfr_ceiling_good_vis()
        test_ifr_visibility()
        test_lifr_ceiling()
        test_strong_wind_gusts()
        test_moderate_wind()
        test_convective_weather()
        test_moderate_precipitation()
        test_fog_conditions()
        test_cavok_conditions()
        test_multiple_risk_factors()
        test_no_ceiling_vfr()
        test_vertical_visibility()
        test_international_visibility()
        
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

