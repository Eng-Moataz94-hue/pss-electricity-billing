import { Alert, Button, Paper, TextField, Typography } from "@mui/material";
import { useState, type FormEvent } from "react";
import { useAuth } from "../auth";

export default function Login() {
  const { signIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try { await signIn(email, password); } catch (err) { setError((err as Error).message); }
    setBusy(false);
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100">
      <Paper className="p-8 w-96" component="form" onSubmit={submit} sx={{ p: 4, width: 380 }}>
        <Typography variant="h5" gutterBottom>PSS - تسجيل الدخول</Typography>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
        <TextField label="البريد الإلكتروني" type="email" fullWidth margin="normal" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <TextField label="كلمة المرور" type="password" fullWidth margin="normal" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <Button type="submit" variant="contained" fullWidth disabled={busy} sx={{ mt: 2 }}>دخول</Button>
      </Paper>
    </div>
  );
}
