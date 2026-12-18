import uuid
from fastapi import APIRouter, Depends
from app.api.deps import get_current_user
from app.db.models.users import User
from app.services.care_assignment import CareAssignmentService
from app.services.summary_client import SummaryClient, get_summary_client, SummaryUnavailable
from app.services.summary import SummaryService
from datetime import datetime
from app.core.months import month_bounds, CLINIC_TZ
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{patient_id}/summary")
async def get_patient_summary(
    patient_id: uuid.UUID,
    month: str | None = None,
    current_user: User = Depends(get_current_user),
    care_service: CareAssignmentService = Depends(CareAssignmentService),
    summary_service: SummaryService = Depends(SummaryService),
    summary_client: SummaryClient = Depends(get_summary_client),
):
    await care_service.verify_caregiver_access(caregiver_id=current_user.id, patient_id=patient_id)
    if month is None:
        month = datetime.now(CLINIC_TZ).strftime("%Y-%m")
    start, end = month_bounds(month)
    data = await summary_service.gather_data(patient_id, start=start, end=end)
    
    try:
        summary = await summary_client.summarize({"month": month, **data})
        summary_error = None
    except SummaryUnavailable:
        logger.exception("Summary could not be generated")
        summary = None
        summary_error = "Summary could not be generated."
    patient = await summary_service.get_patient(patient_id)
    emergency_contacts = await summary_service.get_emergency_contacts(patient_id)
    return {
            "patient": patient,
            "emergency_contacts": emergency_contacts,
            "month": month,
            "data": data,
            "summary": summary,
            "summary_error": summary_error
            }