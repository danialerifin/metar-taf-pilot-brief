from fastapi import APIRouter, UploadFile, File, HTTPException
from core.aviation_logic.parser_stub import parse_metar

router = APIRouter()


@router.post("/upload")
async def upload_metar(file: UploadFile = File(...)):
    """
    Upload and parse a METAR file.
    Returns placeholder parsed data.
    """
    try:
        # Read file content
        content = await file.read()
        text = content.decode("utf-8")
        
        # Parse METAR (placeholder)
        parsed_data = parse_metar(text)
        
        return {
            "filename": file.filename,
            "parsed_metar": parsed_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing METAR file: {str(e)}")

