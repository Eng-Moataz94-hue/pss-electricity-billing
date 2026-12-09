from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.meter import MeterOut


class ManualReadingCreate(BaseModel):
    meter_id: UUID
    current_reading_kwh: Decimal = Field(ge=0)
    recorded_at: datetime | None = None
    is_blind_mode: bool = False
    meter_image_url: str | None = None
    gps_lat: Decimal | None = Field(default=None, ge=-90, le=90)
    gps_lng: Decimal | None = Field(default=None, ge=-180, le=180)


class ReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reading_id: UUID
    station_id: UUID
    meter_id: UUID
    period_id: UUID
    entered_by_user_id: UUID | None
    previous_reading_kwh: Decimal
    current_reading_kwh: Decimal
    ct_ratio_applied: Decimal
    consumed_kwh: Decimal
    reading_source: str
    is_blind_mode: bool | None
    is_exceptional: bool | None
    exception_reason: str | None
    recorded_at: datetime | None
    # G3: القيم الكهربائية المخزَّنة فعلًا (طور واحد فقط في القاعدة).
    # تبقى None إن لم يرسلها العداد؛ الواجهة تعرضها «غير متوفر» ولا تخترع قيمًا.
    # لا أعمدة أطوار B/C في المخطط ولا تنبيه phase_loss — لا تُضاف.
    voltage_ua: Decimal | None = None
    current_ia: Decimal | None = None
    power_factor: Decimal | None = None


class MeterDetailOut(BaseModel):
    """G3: تفاصيل العداد من القيم المخزّنة فقط — بلا استنتاج ولا قيم مصطنعة.

    - `last_reading` آخر قراءة مخزّنة (أو None إن لم يرسل العداد شيئًا بعد).
    - `stored_fields_missing` أسماء الحقول الفارغة فعلًا في القاعدة لعرضها «غير متوفر».
    """

    meter: MeterOut
    last_reading: ReadingOut | None
    has_readings: bool
    stored_fields_missing: list[str]


class MeterAccountOut(BaseModel):
    """G4: سطر واحد في تبويب «حسابات العدادات» داخل شاشة الفواتير (قراءة فقط)."""

    subscription_id: UUID
    subscriber_id: UUID
    station_id: UUID
    account_number: str
    subscriber_code: str | None
    subscriber_name: str | None
    meter_id: UUID | None
    meter_serial: str | None
    tariff_id: UUID
    tariff_name: str | None
    reading_id: UUID | None
    period_id: UUID | None
    period_code: str | None
    consumed_kwh: Decimal
    unbilled_kwh: Decimal
    estimated_amount: Decimal | None
    estimated_breakdown: list
    arrears: Decimal
    paid: Decimal
    due: Decimal
    estimation_unavailable_reason: str | None
    invoice_id: UUID | None
    invoice_number: str | None
