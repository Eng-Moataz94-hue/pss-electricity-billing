-- PROPOSED, NOT APPLIED. Needs the user's approval before running on the live DB.
INSERT INTO permissions (permission_code, module_name, description) VALUES
 ('billing.view','billing','View billing periods'),
 ('billing.manage','billing','Create/update billing periods'),
 ('readings.view','readings','View meter readings'),
 ('readings.manual_entry','readings','Enter a manual meter reading'),
 ('invoices.view','invoices','View invoices'),
 ('invoices.issue','invoices','Issue invoices'),
 ('invoices.void','invoices','Void invoices'),
 ('payments.view','payments','View payments'),
 ('payments.record','payments','Record manual cash payments')
ON CONFLICT (permission_code) DO NOTHING;
