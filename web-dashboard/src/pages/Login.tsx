import { Alert, TextField } from "@mui/material";
import { useState, type FormEvent } from "react";
import { LogoMark } from "../design/LogoMark";
import { useAuth } from "../auth";
import { i18nText, useI18n } from "../i18n";

export default function Login() {
  const { signIn } = useAuth();
  const { language, toggleLanguage } = useI18n();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await signIn(email.trim(), password);
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-layout">
      <section className="login-visual">
        <div className="login-brand">
          <span className="brand-mark"><LogoMark size={29} fg="#B9EF75" accent="#B9EF75" /></span>
          <div><div className="login-brand-title">{i18nText("PSS — أنظمة الطاقة")}</div><div className="login-brand-sub">POWER SYSTEMS SUITE</div></div>
        </div>
        <div className="login-visual-content">
          <div className="login-visual-kicker">{i18nText("منصة تشغيل ذكية لشبكات الكهرباء")}</div>
          <h1 className="login-visual-heading">{i18nText("رؤية أوضح.")}<br />{i18nText("تشغيل أكثر كفاءة.")}</h1>
          <p className="login-visual-text">{i18nText("من استقبال قراءة العداد إلى احتساب الاستهلاك ومتابعة الفاتورة والتحصيل، اجمع تفاصيل الشبكة في مساحة تشغيل واحدة.")}</p>
          <div className="login-feature-list">
            {["مراقبة العدادات", "قراءات MQTT", "الفوترة بالشرائح", "التحصيل والإيصالات", "التنبيهات الذكية"].map((item) => <span className="login-feature" key={item}><i className="login-feature-dot" />{i18nText(item)}</span>)}
          </div>
          <div style={{ marginTop: 38, maxWidth: 490 }}>
            <svg viewBox="0 0 510 120" width="100%" role="img" aria-label={i18nText("تصوير تجريدي لتدفق الطاقة والبيانات")}>
              <path d="M0 88 C72 88 72 30 145 30 S218 88 288 88 365 20 435 20 468 50 510 50" fill="none" stroke="#B9EF75" strokeWidth="2.4" strokeLinecap="round" />
              <path d="M0 105 C70 105 86 64 150 64 S224 105 294 105 370 48 442 48 474 72 510 72" fill="none" stroke="#6C9B87" strokeWidth="1.2" strokeDasharray="5 7" />
              {[145,288,435].map((x, index) => <g key={x}><circle cx={x} cy={index === 0 ? 30 : index === 1 ? 88 : 20} r="5" fill="#B9EF75" /><circle cx={x} cy={index === 0 ? 30 : index === 1 ? 88 : 20} r="11" fill="none" stroke="#B9EF75" strokeOpacity=".22" /></g>)}
            </svg>
          </div>
        </div>
        <div className="login-foot">{i18nText("محطة إب · IBB-01 · بيئة محاكاة وتجهيز ميداني")}</div>
      </section>
      <section className="login-form-side">
        <button className="language-switch login-language-switch" type="button" onClick={toggleLanguage}>{language === "ar" ? "EN" : "عربي"}</button>
        <form className="login-card" onSubmit={submit}>
          <div className="login-card-top">
            <div className="login-card-eyebrow">{i18nText("مرحبًا بعودتك")}</div>
            <div className="login-card-title">{i18nText("تسجيل الدخول")}</div>
            <div className="login-card-copy">{i18nText("أدخل بيانات حسابك للوصول إلى مركز مراقبة وإدارة شبكة الكهرباء.")}</div>
          </div>
          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
          <TextField label={i18nText("البريد الإلكتروني")} type="email" fullWidth margin="normal" value={email}
            onChange={(event) => setEmail(event.target.value)} required autoComplete="username" />
          <TextField label={i18nText("كلمة المرور")} type="password" fullWidth margin="normal" value={password}
            onChange={(event) => setPassword(event.target.value)} required autoComplete="current-password" />
          <button className="login-submit" type="submit" disabled={busy || !email.trim() || !password}>
            {i18nText(busy ? "جارٍ التحقق من الحساب..." : "الدخول إلى مساحة العمل")}
          </button>
          <div className="login-help">{i18nText("الدخول مخصص للمستخدمين المصرح لهم من إدارة النظام.")}</div>
        </form>
      </section>
    </div>
  );
}
