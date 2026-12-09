from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.billing_period_service import BillingPeriodService
from app.services.invoice_service import InvoiceService
from app.services.meter_account_service import MeterAccountService
from app.services.reading_service import ReadingService
from app.services.payment_service import PaymentService
from app.services.ops_service import AlertService, ComplaintService, IssueService, MaintenanceService, NotificationService
from app.services.report_service import ReportService
from app.services.area_service import AreaService
from app.services.auth_service import AuthService
from app.services.distribution_box_service import DistributionBoxService
from app.services.meter_service import MeterService
from app.services.rbac_service import RbacService
from app.services.station_service import StationService
from app.services.subscriber_service import SubscriberService
from app.services.subscription_service import SubscriptionService
from app.services.tariff_service import TariffService
from app.services.user_service import UserService


def get_auth_service() -> AuthService:
    return AuthService()


def get_rbac_service(db: Session = Depends(get_db)) -> RbacService:
    return RbacService(db)


def get_user_service(
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserService:
    return UserService(db, auth_service)


def get_station_service(db: Session = Depends(get_db)) -> StationService:
    return StationService(db)


def get_area_service(db: Session = Depends(get_db)) -> AreaService:
    return AreaService(db)


def get_distribution_box_service(db: Session = Depends(get_db)) -> DistributionBoxService:
    return DistributionBoxService(db)


def get_tariff_service(db: Session = Depends(get_db)) -> TariffService:
    return TariffService(db)


def get_subscriber_service(db: Session = Depends(get_db)) -> SubscriberService:
    return SubscriberService(db)


def get_subscription_service(db: Session = Depends(get_db)) -> SubscriptionService:
    return SubscriptionService(db)


def get_meter_service(db: Session = Depends(get_db)) -> MeterService:
    return MeterService(db)


def get_billing_period_service(db: Session = Depends(get_db)) -> BillingPeriodService:
    return BillingPeriodService(db)


def get_reading_service(db: Session = Depends(get_db)) -> ReadingService:
    return ReadingService(db)


def get_invoice_service(db: Session = Depends(get_db)) -> InvoiceService:
    return InvoiceService(db)


def get_meter_account_service(db: Session = Depends(get_db)) -> MeterAccountService:
    return MeterAccountService(db)


def get_payment_service(db: Session = Depends(get_db)) -> PaymentService:
    return PaymentService(db)


def get_alert_service(db: Session = Depends(get_db)) -> AlertService:
    return AlertService(db)


def get_complaint_service(db: Session = Depends(get_db)) -> ComplaintService:
    return ComplaintService(db)


def get_issue_service(db: Session = Depends(get_db)) -> IssueService:
    return IssueService(db)


def get_maintenance_service(db: Session = Depends(get_db)) -> MaintenanceService:
    return MaintenanceService(db)


def get_notification_service(db: Session = Depends(get_db)) -> NotificationService:
    return NotificationService(db)


def get_report_service(db: Session = Depends(get_db)) -> ReportService:
    return ReportService(db)
