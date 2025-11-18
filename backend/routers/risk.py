from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from core.aviation_logic.risk_engine_stub import compute_risk_from_metar, compute_risk
from core.aviation_logic.parser_stub import parse_metar

router = APIRouter()


@router.get("/compute")
async def compute_risk_assessment(metar_text: Optional[str] = Query(None, description="Raw METAR text to analyze")):
    """
    Compute risk assessment based on METAR data.
    
    If metar_text is provided, it will be parsed and analyzed.
    If not provided, returns a sample risk assessment for demonstration.
    """
    if metar_text:
        try:
            # Parse the METAR
            parsed_metar = parse_metar(metar_text)
            
            # Compute risk from parsed METAR
            risk_result = compute_risk_from_metar(parsed_metar)
            
            # Format response to match frontend expectations
            return {
                "overall_risk": risk_result["overall_risk"],
                "details": {
                    "visibility": risk_result["components"]["visibility"].get("risk", "unknown"),
                    "wind": risk_result["components"]["wind"].get("risk", "unknown"),
                    "cloud": risk_result["components"]["ceiling"].get("risk", "unknown"),
                    "weather": risk_result["components"]["weather"].get("risk", "unknown")
                },
                "reasons": risk_result["reasons"],
                "components": risk_result["components"]
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error processing METAR: {str(e)}")
    else:
        # Return sample risk assessment for demonstration
        # This matches the original placeholder format
        return {
            "overall_risk": "yellow",
            "details": {
                "visibility": "green",
                "wind": "yellow",
                "cloud": "green",
                "weather": "green"
            },
            "reasons": ["Sample data - upload a METAR file for real analysis"],
            "components": {
                "ceiling": {"risk": "green", "category": "VFR"},
                "visibility": {"risk": "green", "category": "VFR"},
                "wind": {"risk": "yellow", "speed_kt": 18},
                "weather": {"risk": "green", "codes": []}
            }
        }

