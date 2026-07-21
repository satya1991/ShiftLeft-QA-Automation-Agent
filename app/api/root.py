from fastapi import APIRouter

router=APIRouter()


@router.get("/")
def home():
    return{
        "application":"ShiftLeft QA Platform",
        "version":"1.0.0",
        "status":"Running"
    }