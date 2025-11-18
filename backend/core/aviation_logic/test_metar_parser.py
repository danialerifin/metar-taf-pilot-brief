"""
Unit tests for METAR parser.
Tests various METAR formats including VFR, IFR, CAVOK, and edge cases.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from parser_stub import parse_metar


def test_vfr_metar():
    """Test a standard VFR METAR."""
    metar = "KJFK 231451Z 18012KT 10SM FEW035 SCT100 BKN250 18/12 A2992 RMK AO2 SLP123"
    result = parse_metar(metar)
    
    assert result["station"] == "KJFK"
    assert result["time"]["day"] == 23
    assert result["time"]["hour"] == 14
    assert result["time"]["minute"] == 51
    assert result["wind"]["direction"] == 180
    assert result["wind"]["speed_kt"] == 12
    assert result["wind"]["gust_kt"] is None
    assert result["visibility"]["value_sm"] == 10.0
    assert result["visibility"]["cavok"] is False
    assert len(result["clouds"]) == 3
    assert result["clouds"][0]["amount"] == "FEW"
    assert result["clouds"][0]["height_ft"] == 3500
    assert result["temperature"] == 18
    assert result["dewpoint"] == 12
    assert result["altimeter"] == 29.92
    assert "RMK" in result["remarks"] or result["remarks"] is not None
    
    print("[PASS] VFR METAR test passed")


def test_gusty_variable_wind_metar():
    """Test METAR with gusty winds and variable direction."""
    metar = "KORD 231500Z 18012G20KT 180V240 10SM BKN040 OVC080 22/15 A3001"
    result = parse_metar(metar)
    
    assert result["station"] == "KORD"
    assert result["wind"]["direction"] == 180
    assert result["wind"]["speed_kt"] == 12
    assert result["wind"]["gust_kt"] == 20
    assert result["wind"]["variable_from"] == 180
    assert result["wind"]["variable_to"] == 240
    assert result["visibility"]["value_sm"] == 10.0
    assert result["temperature"] == 22
    assert result["dewpoint"] == 15
    
    print("[PASS] Gusty/Variable Wind METAR test passed")


def test_low_visibility_metar():
    """Test METAR with low visibility and weather phenomena."""
    metar = "KLAX 231520Z VRB03KT 1/2SM R18R/4000FT -RA BR BKN008 OVC015 15/14 A2995"
    result = parse_metar(metar)
    
    assert result["station"] == "KLAX"
    assert result["wind"]["direction"] is None
    assert result["wind"]["variable"] is True
    assert result["wind"]["speed_kt"] == 3
    assert abs(result["visibility"]["value_sm"] - 0.5) < 0.01  # 1/2 = 0.5
    assert "-RA" in result["weather"]
    assert "BR" in result["weather"]
    assert result["clouds"][0]["amount"] == "BKN"
    assert result["clouds"][0]["height_ft"] == 800
    assert result["temperature"] == 15
    assert result["dewpoint"] == 14
    
    print("[PASS] Low Visibility METAR test passed")


def test_cavok_metar():
    """Test CAVOK METAR (Ceiling and Visibility OK)."""
    metar = "EGLL 231530Z 27015KT CAVOK 12/08 Q1013 NOSIG"
    result = parse_metar(metar)
    
    assert result["station"] == "EGLL"
    assert result["wind"]["direction"] == 270
    assert result["wind"]["speed_kt"] == 15
    assert result["visibility"]["cavok"] is True
    assert result["visibility"]["value_sm"] is None
    assert len(result["clouds"]) == 0
    assert result["temperature"] == 12
    assert result["dewpoint"] == 8
    assert result["altimeter"] == 10.13  # Q1013 / 100
    
    print("[PASS] CAVOK METAR test passed")


def test_fractional_visibility():
    """Test fractional visibility parsing."""
    metar = "KJFK 231600Z 18010KT 3/4SM BR OVC003 16/15 A2998"
    result = parse_metar(metar)
    
    assert abs(result["visibility"]["value_sm"] - 0.75) < 0.01  # 3/4 = 0.75
    
    metar2 = "KJFK 231600Z 18010KT 1 3/4SM BR OVC003 16/15 A2998"
    result2 = parse_metar(metar2)
    
    assert abs(result2["visibility"]["value_sm"] - 1.75) < 0.01  # 1 3/4 = 1.75
    
    print("[PASS] Fractional Visibility test passed")


def test_negative_temperature():
    """Test METAR with negative temperature."""
    metar = "CYVR 231700Z 30020KT 10SM FEW030 SCT100 M05/M10 A2990"
    result = parse_metar(metar)
    
    assert result["temperature"] == -5
    assert result["dewpoint"] == -10
    
    print("[PASS] Negative Temperature test passed")


def test_vertical_visibility():
    """Test METAR with vertical visibility."""
    metar = "KORD 231800Z 18015KT 1SM FG VV003 10/09 A2992"
    result = parse_metar(metar)
    
    assert result["clouds"][0]["amount"] == "VV"
    assert result["clouds"][0]["vertical_visibility_ft"] == 300
    
    print("[PASS] Vertical Visibility test passed")


def test_cloud_types():
    """Test METAR with cloud types (CB, TCU)."""
    metar = "KJFK 231900Z 20015G25KT 10SM SCT035TCU BKN080CB OVC200 20/15 A2995"
    result = parse_metar(metar)
    
    assert result["clouds"][0]["type"] == "TCU"
    assert result["clouds"][1]["type"] == "CB"
    
    print("[PASS] Cloud Types test passed")


def test_international_format():
    """Test international METAR format."""
    metar = "EDDM 232000Z 24012KT 9999 FEW030 SCT080 15/10 Q1015"
    result = parse_metar(metar)
    
    assert result["station"] == "EDDM"
    assert result["visibility"]["value_m"] == 9999
    assert result["altimeter"] == 10.15  # Q1015 / 100
    
    print("[PASS] International Format test passed")


def test_remarks_section():
    """Test that remarks section is properly captured."""
    metar = "KJFK 232100Z 18010KT 10SM CLR 18/12 A2992 RMK AO2 SLP123 T01780123"
    result = parse_metar(metar)
    
    assert result["remarks"] is not None
    assert "AO2" in result["remarks"] or "SLP123" in result["remarks"]
    
    print("[PASS] Remarks Section test passed")


def test_skc_clr():
    """Test SKC and CLR cloud conditions."""
    metar1 = "KJFK 232200Z 18010KT 10SM SKC 18/12 A2992"
    result1 = parse_metar(metar1)
    assert result1["clouds"][0]["amount"] == "SKC"
    
    metar2 = "KJFK 232200Z 18010KT 10SM CLR 18/12 A2992"
    result2 = parse_metar(metar2)
    assert result2["clouds"][0]["amount"] == "CLR"
    
    print("[PASS] SKC/CLR test passed")


def run_all_tests():
    """Run all unit tests."""
    print("Running METAR parser unit tests...\n")
    
    try:
        test_vfr_metar()
        test_gusty_variable_wind_metar()
        test_low_visibility_metar()
        test_cavok_metar()
        test_fractional_visibility()
        test_negative_temperature()
        test_vertical_visibility()
        test_cloud_types()
        test_international_format()
        test_remarks_section()
        test_skc_clr()
        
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

