# أشكال استجابات API (مولّد من OpenAPI)

قوائم GET ترجع مصفوفة مباشرة (بلا غلاف items/total). الترقيم: skip وlimit (الافتراضي 50، الأقصى 200). المبالغ سلاسل نصية Decimal، والتواريخ ISO.

## GET /api/v1/alerts/ (مصفوفة AlertOut)
`alert_id, station_id, meter_id, alert_type, severity, message, is_resolved, resolved_at, resolution_note, created_at`

## GET /api/v1/areas/ (مصفوفة AreaOut)
`area_id, station_id, area_code, area_name, parent_area_id, is_active`

## GET /api/v1/auth/me (كائن IdentityResponse)
`user_id, email, username, full_name, user_type, is_super_admin, status, roles, permissions, station_ids`

## GET /api/v1/billing-periods/ (مصفوفة BillingPeriodOut)
`period_id, station_id, period_code, period_name, fiscal_year, period_number, start_date, end_date, period_days, status`

## GET /api/v1/complaints/ (مصفوفة ComplaintOut)
`complaint_id, station_id, ticket_number, subscriber_id, subscription_id, meter_id, handled_by_user_id, complaint_type, description, status, created_at`

## GET /api/v1/distribution-boxes/ (مصفوفة DistributionBoxOut)
`box_id, station_id, area_id, box_code, area_name, neighborhood, street_address, cable_type, gateway_mac, gps_lat, gps_lng, feeder_meter_id`

## GET /api/v1/invoices/ (مصفوفة InvoiceOut)
`invoice_id, station_id, invoice_number, barcode, subscription_id, tariff_id, period_id, reading_id, issue_date, due_date, consumed_kwh, slabs_breakdown, energy_charge, fixed_service_charge, extra_fines_or_services, previous_balance, discount_amount, total_amount, status, void_reason`

## GET /api/v1/maintenance/ (مصفوفة MaintenanceOut)
`maintenance_id, station_id, meter_id, issue_id, executed_by_user_id, action_type, notes, executed_at`

## GET /api/v1/meters/ (مصفوفة MeterOut)
`meter_id, station_id, box_id, subscription_id, meter_serial, product_key, iot_device_name, meter_model, is_feeder_meter, ct_ratio, pt_ratio, digits_count, security_seal_no, initial_reading_kwh, relay_status, last_seen_at, rssi, status, installed_at`

## GET /api/v1/notifications/me (مصفوفة NotificationOut)
`notification_id, title, body, channel, reference_type, reference_id, is_read, sent_at`

## GET /api/v1/payments/ (مصفوفة PaymentOut)
`payment_id, station_id, receipt_number, recorded_by_user_id, amount_paid, overpayment_credit, payment_method, sender_name, claim_status, paid_at`

## GET /api/v1/rbac/permissions (مصفوفة PermissionOut)
`permission_id, permission_code, module_name, description`

## GET /api/v1/rbac/roles (مصفوفة RoleOut)
`role_id, role_code, role_name, description, permission_codes`

## GET /api/v1/readings/ (مصفوفة ReadingOut)
`reading_id, station_id, meter_id, period_id, entered_by_user_id, previous_reading_kwh, current_reading_kwh, ct_ratio_applied, consumed_kwh, reading_source, is_blind_mode, is_exceptional, exception_reason, recorded_at`

## GET /api/v1/stations/ (مصفوفة StationOut)
`station_id, station_code, station_name, city, complaints_phone, grace_period_days, access_status, suspended_reason, suspended_at, suspended_by_user_id, created_at`

## GET /api/v1/subscribers/ (مصفوفة SubscriberOut)
`subscriber_id, station_id, user_id, subscriber_code, full_name, national_id_or_cr, id_card_photo_url, primary_mobile, secondary_phone, occupancy_type, address_details, created_at`

## GET /api/v1/subscriptions/ (مصفوفة SubscriptionOut)
`subscription_id, station_id, account_number, subscriber_id, tariff_id, route_sequence, neighbor_account_no, phase_type, insurance_deposit, opening_balance, budget_cap_amount, budget_mode, is_away_mode, away_since, status, created_at`

## GET /api/v1/tariffs/ (مصفوفة TariffOut)
`tariff_id, station_id, tariff_code, tariff_name, pricing_type, fixed_fee_1phase, fixed_fee_3phase, other_fixed_fees, max_expected_increase_pct, effective_from, effective_to, is_active`

## GET /api/v1/technical-issues/ (مصفوفة IssueOut)
`issue_id, station_id, meter_id, complaint_id, assigned_to_user_id, issue_category, severity_level, estimated_loss_kwh, fine_amount, status, created_at`

## GET /api/v1/users/ (مصفوفة UserOut)
`user_id, username, full_name, phone, user_type, is_super_admin, status, created_at, roles, station_ids`
