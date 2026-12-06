import uuid

from sqlalchemy import Boolean, Column, Date, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Tariff(Base):
    __tablename__ = "tariffs"

    tariff_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"))
    tariff_code = Column(String, nullable=False, unique=True)
    tariff_name = Column(String, nullable=False)
    pricing_type = Column(String, nullable=False)
    fixed_fee_1phase = Column(Numeric, nullable=False)
    fixed_fee_3phase = Column(Numeric, nullable=False)
    other_fixed_fees = Column(Numeric)
    max_expected_increase_pct = Column(Numeric)
    effective_from = Column(Date)
    effective_to = Column(Date)
    is_active = Column(Boolean)


class TariffSlab(Base):
    __tablename__ = "tariff_slabs"

    slab_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    tariff_id = Column(UUID(as_uuid=True), ForeignKey("tariffs.tariff_id"), nullable=False)
    slab_order = Column(Integer, nullable=False)
    from_kwh = Column(Numeric, nullable=False)
    to_kwh = Column(Numeric)
    price_per_kwh = Column(Numeric, nullable=False)
