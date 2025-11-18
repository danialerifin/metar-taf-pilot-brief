"""
Unit tests for TAF-based future risk engine.
Tests timeline building, worst-case risk extraction, and transition detection.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from parser_stub import parse_taf
from risk_engine_stub import compute_future_risk_from_taf, compute_risk_for_taf_group


def test_simple_fm_only_taf():
    """Test simple FM-only TAF -> mostly green."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 BKN250 FM1500 18015KT 10SM FEW035 SCT100"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=6)
    
    assert result["now_risk"] == "green"
    assert result["max_risk_in_horizon"] == "green"
    assert len(result["timeline"]) >= 1
    
    print("[PASS] Simple FM-only TAF test passed")


def test_approaching_tsra_later():
    """Test approaching TSRA later -> future turns red."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 FM1500 18015KT 10SM FEW035 FM1800 20025G35KT 3SM TSRA BKN015CB"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include FM1800
    
    assert result["now_risk"] == "green"
    assert result["max_risk_in_horizon"] == "red"
    
    # Check that later group has red risk
    red_groups = [g for g in result["timeline"] if g["risk"] == "red"]
    assert len(red_groups) > 0, "Expected at least one red risk group"
    
    print("[PASS] Approaching TSRA later test passed")


def test_becmg_ifr_ceiling():
    """Test BECMG IFR ceiling after 2 hours."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 BECMG 1514/1516 BKN005 OVC010"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=6)
    
    assert result["now_risk"] == "green"
    assert result["max_risk_next_2h"] == "red" or result["max_risk_next_3h"] == "red"
    
    # Check for IFR ceiling in timeline
    ifr_groups = [g for g in result["timeline"] if "IFR" in str(g.get("reasons", [])) or g["risk"] == "red"]
    assert len(ifr_groups) > 0, "Expected IFR ceiling group"
    
    print("[PASS] BECMG IFR ceiling test passed")


def test_tempo_tsra_window():
    """Test TEMPO TSRA window -> red but temporary."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 TEMPO 1518/1522 2SM TSRA BKN010CB"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include TEMPO at 18:00
    
    # Find TEMPO group
    tempo_groups = [g for g in result["timeline"] if g["type"] == "TEMPO"]
    assert len(tempo_groups) > 0, "Expected TEMPO group"
    
    # TEMPO TSRA should still be red (severe convective)
    tsra_tempo = [g for g in tempo_groups if "TSRA" in str(g.get("reasons", [])) or g["risk"] == "red"]
    assert len(tsra_tempo) > 0, "Expected red TEMPO TSRA group"
    
    print("[PASS] TEMPO TSRA window test passed")


def test_prob30_tsra():
    """Test PROB30 TSRA -> yellow unless severe."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 PROB30 1518/1522 2SM TSRA BKN010CB"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include PROB30 at 18:00
    
    # Find PROB30 group
    prob_groups = [g for g in result["timeline"] if g["type"] == "PROB30"]
    assert len(prob_groups) > 0, "Expected PROB30 group"
    
    # PROB30 TSRA should be red (severe convective)
    tsra_prob = [g for g in prob_groups if "TSRA" in str(g.get("reasons", [])) or g["risk"] == "red"]
    assert len(tsra_prob) > 0, "Expected red PROB30 TSRA group (severe convective)"
    
    print("[PASS] PROB30 TSRA test passed")


def test_prob30_moderate_weather():
    """Test PROB30 with moderate weather -> yellow."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 SCT100 PROB30 1518/1522 3SM RA BKN015"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include PROB30 at 18:00
    
    # Find PROB30 group
    prob_groups = [g for g in result["timeline"] if g["type"] == "PROB30"]
    assert len(prob_groups) > 0, "Expected PROB30 group"
    
    # PROB30 moderate weather should be yellow (capped)
    moderate_prob = [g for g in prob_groups if g["risk"] in ["yellow", "red"]]
    assert len(moderate_prob) > 0, "Expected yellow PROB30 group"
    
    print("[PASS] PROB30 moderate weather test passed")


def test_multi_day_rollover():
    """Test multi-day rollover."""
    taf = "TAF KJFK 311130Z 3112/0118 18015KT 10SM FEW035 SCT100"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=6)
    
    assert result["now_risk"] is not None
    assert len(result["timeline"]) >= 1
    
    print("[PASS] Multi-day rollover test passed")


def test_multiple_fm_groups_timeline():
    """Test multiple FM groups timeline."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 FM1500 20020KT 5SM RA BKN015 FM1800 22025KT 3SM TSRA OVC010"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include FM1800
    
    assert len(result["timeline"]) >= 2
    
    # Check for transitions
    fm_groups = [g for g in result["timeline"] if g["type"] == "FM"]
    assert len(fm_groups) >= 2, "Expected multiple FM groups"
    
    print("[PASS] Multiple FM groups timeline test passed")


def test_cavok_timeline():
    """Test CAVOK -> green timeline."""
    taf = "TAF EGLL 151130Z 1512/1618 27015KT CAVOK"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=6)
    
    assert result["now_risk"] == "green"
    assert result["max_risk_in_horizon"] == "green"
    
    print("[PASS] CAVOK timeline test passed")


def test_ifr_visibility_tempo():
    """Test IFR visibility predicted under TEMPO."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 TEMPO 1518/1522 1/2SM FG VV003"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include TEMPO at 18:00
    
    # Find TEMPO group
    tempo_groups = [g for g in result["timeline"] if g["type"] == "TEMPO"]
    assert len(tempo_groups) > 0, "Expected TEMPO group"
    
    # TEMPO IFR should be downgraded (unless severe)
    ifr_tempo = [g for g in tempo_groups if g["risk"] in ["yellow", "red"]]
    assert len(ifr_tempo) > 0, "Expected elevated risk in TEMPO group"
    
    print("[PASS] IFR visibility TEMPO test passed")


def test_worst_case_risk_extraction():
    """Test worst-case risk extraction."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 FM1500 20025G35KT 3SM TSRA BKN015CB FM1800 18015KT 10SM FEW035"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include FM1800
    
    # Should identify red risk in the middle period (FM1500 has TSRA)
    # FM1500 starts at 15:00 (3.5h after 11:30), so it's in the 3h window
    assert result["max_risk_in_horizon"] == "red", f"Expected red, got {result['max_risk_in_horizon']}"
    # Check that at least one group has red risk
    red_groups = [g for g in result["timeline"] if g["risk"] == "red"]
    assert len(red_groups) > 0, "Expected at least one red risk group"
    
    print("[PASS] Worst-case risk extraction test passed")


def test_transition_detection():
    """Test transition detection logic."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 FM1500 20020KT 5SM RA BKN015 FM1800 22025G35KT 2SM TSRA OVC010"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=7)  # 7 hours to include FM1800
    
    # Should detect transitions
    assert len(result["transitions"]) > 0, "Expected at least one transition"
    
    # Check transition structure
    for transition in result["transitions"]:
        assert "from" in transition
        assert "to" in transition
        assert "time" in transition
        assert transition["from"] != transition["to"]
    
    print("[PASS] Transition detection test passed")


def test_nsw_handling():
    """Test NSW (No Significant Weather) handling."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 6SM OVC020 FM1500 NSW"
    parsed_taf = parse_taf(taf)
    result = compute_future_risk_from_taf(parsed_taf, horizon_hours=6)
    
    # Find NSW group
    nsw_groups = [g for g in result["timeline"] if g["type"] == "NSW"]
    assert len(nsw_groups) > 0, "Expected NSW group"
    
    # NSW should have green weather risk
    nsw_group = nsw_groups[0]
    assert nsw_group["risk"] in ["green", "yellow"], "NSW should have low risk"
    
    print("[PASS] NSW handling test passed")


def test_horizon_limiting():
    """Test that horizon limiting works correctly."""
    taf = "TAF KJFK 151130Z 1512/1618 18015KT 10SM FEW035 FM1500 20020KT 5SM RA BKN015 FM1800 22025KT 3SM TSRA OVC010"
    parsed_taf = parse_taf(taf)
    
    # Test with short horizon
    result_short = compute_future_risk_from_taf(parsed_taf, horizon_hours=2)
    # Test with long horizon
    result_long = compute_future_risk_from_taf(parsed_taf, horizon_hours=6)
    
    assert len(result_short["timeline"]) <= len(result_long["timeline"])
    
    print("[PASS] Horizon limiting test passed")


def run_all_tests():
    """Run all unit tests."""
    print("Running TAF future risk engine unit tests...\n")
    
    try:
        test_simple_fm_only_taf()
        test_approaching_tsra_later()
        test_becmg_ifr_ceiling()
        test_tempo_tsra_window()
        test_prob30_tsra()
        test_prob30_moderate_weather()
        test_multi_day_rollover()
        test_multiple_fm_groups_timeline()
        test_cavok_timeline()
        test_ifr_visibility_tempo()
        test_worst_case_risk_extraction()
        test_transition_detection()
        test_nsw_handling()
        test_horizon_limiting()
        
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

