import uuid
from fastapi import Depends
from app.db.crud.habit import HabitCRUD
from app.schemas.habit import HabitRead
from app.db.crud.medication import MedicationCRUD
from app.schemas.medication import MedicationRead
from app.db.crud.note import NoteCRUD
from app.schemas.note import NoteRead
from app.db.crud.journal import JournalCRUD
from app.schemas.journal import JournalRead
from app.db.crud.users import UserCRUD
from app.schemas.users import UserRead
from app.db.crud.emergency_contact import EmergencyContactsCRUD
from app.schemas.emergency_contact import EmergencyContactRead
from datetime import datetime
from fastapi import HTTPException, status

# Internal identifiers the LLM never needs.
ID_FIELDS = {"id", "user_id", "author_id"}

def strip_ids(record: dict) -> dict:
    """Return a copy of the record without internal identifiers."""
    return {key: value for key, value in record.items() if key not in ID_FIELDS}


class SummaryService:
    def __init__(
        self,
        habit_crud: HabitCRUD = Depends(HabitCRUD),
        medication_crud: MedicationCRUD = Depends(MedicationCRUD),
        note_crud: NoteCRUD = Depends(NoteCRUD),
        journal_crud: JournalCRUD = Depends(JournalCRUD),
        user_crud: UserCRUD = Depends(UserCRUD),
        emergency_contact: EmergencyContactsCRUD = Depends(EmergencyContactsCRUD)
        ):
        self.habit_crud = habit_crud
        self.medication_crud = medication_crud
        self.note_crud = note_crud
        self.journal_crud = journal_crud
        self.user_crud = user_crud
        self.emergency_contact = emergency_contact

    async def get_habits(self, patient_id: uuid.UUID) -> list[dict]:
        habits = await self.habit_crud.habit_for_user(user_id=patient_id)
        return [strip_ids(HabitRead.model_validate(h).model_dump(mode="json")) for h in habits]

    async def get_medications(self, patient_id: uuid.UUID) -> list[dict]:
        medications = await self.medication_crud.medication_for_user(user_id=patient_id)
        return [strip_ids(MedicationRead.model_validate(m).model_dump(mode="json")) for m in medications]

    async def get_notes(self, patient_id: uuid.UUID, start: datetime, end: datetime) -> list[dict]:
        notes = await self.note_crud.note_for_user(user_id=patient_id, start=start, end=end)
        return [strip_ids(NoteRead.model_validate(n).model_dump(mode="json")) for n in notes]
    
    async def get_journals(self, patient_id: uuid.UUID, start: datetime, end: datetime) -> list[dict]:
        journals = await self.journal_crud.journal_for_user(user_id=patient_id, start=start, end=end)
        return [strip_ids(JournalRead.model_validate(j).model_dump(mode="json")) for j in journals]

    async def gather_data(self, patient_id: uuid.UUID, start: datetime, end: datetime) -> dict:
        return {
            "habits": await self.get_habits(patient_id),
            "medications": await self.get_medications(patient_id),
            "notes": await self.get_notes(patient_id, start=start, end=end),
            "journals": await self.get_journals(patient_id, start=start, end=end)
            
        }

    async def get_patient(self, patient_id: uuid.UUID) -> dict:
        patient = await self.user_crud.get_by_id(patient_id)
        if patient is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient user not found")
        return {
            "first_name": patient.first_name,
            "last_name": patient.last_name
        }
        
    
    async def get_emergency_contacts(self, patient_id: uuid.UUID) -> list[dict]:
        emergency_contacts = await self.emergency_contact.emergency_contacts_for_user(user_id=patient_id)
        return [EmergencyContactRead.model_validate(e).model_dump(mode="json") for e in emergency_contacts]