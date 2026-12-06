-- PSS - صلاحيات المرحلة 5 المقترحة (غير مطبقة على القاعدة الحية)
-- لا يُطبَّق هذا الملف إلا بعد موافقة المستخدم. الرموز مستخدمة في كود الخادم:
-- network.view / network.manage: المحطات والمناطق وصناديق التوزيع
-- tariffs.view / tariffs.manage: التعرفة والشرائح
-- subscribers.view / subscribers.create / subscribers.update: المشتركون والاشتراكات
-- meters.view / meters.manage: العدادات

INSERT INTO permissions (permission_code, module_name, description) VALUES
  ('network.view', 'network', 'عرض المحطات والمناطق وصناديق التوزيع'),
  ('network.manage', 'network', 'إنشاء وتعديل المحطات والمناطق وصناديق التوزيع'),
  ('tariffs.view', 'tariffs', 'عرض التعرفة والشرائح'),
  ('tariffs.manage', 'tariffs', 'إنشاء وتعديل التعرفة والشرائح وحذف الشرائح'),
  ('subscribers.view', 'subscribers', 'عرض المشتركين والاشتراكات'),
  ('subscribers.create', 'subscribers', 'إنشاء المشتركين والاشتراكات'),
  ('subscribers.update', 'subscribers', 'تعديل المشتركين والاشتراكات'),
  ('meters.view', 'meters', 'عرض العدادات'),
  ('meters.manage', 'meters', 'إنشاء وتعديل العدادات وربطها')
ON CONFLICT (permission_code) DO NOTHING;
