from fastapi import APIRouter, UploadFile, File, HTTPException
from core.aviation_logic.parser_stub import parse_taf

router = APIRouter()


@router.post("/upload")
async def upload_taf(file: UploadFile = File(...)):
    """
    Upload and parse a TAF file.
    Returns placeholder parsed data.
    """
    try:
        # Read file content
        content = await file.read()
        text = content.decode("utf-8")
        
        # Parse TAF (placeholder)
        parsed_data = parse_taf(text)
        
        return {
            "filename": file.filename,
            "parsed_taf": parsed_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing TAF file: {str(e)}")

