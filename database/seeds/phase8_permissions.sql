-- PROPOSED, NOT APPLIED. Needs the user's approval before running on the live DB.
INSERT INTO permissions (permission_code, module_name, description) VALUES
 ('complaints.view','complaints','View complaints'),
 ('complaints.manage','complaints','Create and update complaints'),
 ('issues.view','technical_issues','View technical issues'),
 ('issues.manage','technical_issues','Create and update technical issues'),
 ('maintenance.view','maintenance','View maintenance records'),
 ('maintenance.manage','maintenance','Record maintenance'),
 ('alerts.view','alerts','View alerts'),
 ('alerts.manage','alerts','Create and resolve alerts'),
 ('reports.view','reports','View summary reports')
ON CONFLICT (permission_code) DO NOTHING;
