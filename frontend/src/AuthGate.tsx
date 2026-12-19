import { useState, type FormEvent, type ReactNode } from "react";
import { Cloud, LockKeyhole, Sprout, Users } from "lucide-react";
import { useAuthWorkspace } from "./lib/auth";

export default function AuthGate({ children }: { children: ReactNode }) {
  const { session, workspace, loading, localOnly } = useAuthWorkspace();
  if (loading) return <GateShell><div className="gate-card"><div className="gate-mark"><Sprout size={24} /></div><strong>در حال آماده‌سازی فضای کاری…</strong></div></GateShell>;
  if (!session && !localOnly) return <AuthScreen />;
  if (session && !workspace && !localOnly) return <WorkspaceScreen />;
  return <>{children}</>;
}

function AuthScreen() {
  const { signIn, signUp, continueLocalOnly, error, clearError } = useAuthWorkspace();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [success, setSuccess] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    setSuccess("");
    clearError();
    try {
      if (mode === "signin") {
        await signIn(email, password);
      } else {
        const hasSession = await signUp(email, password);
        if (!hasSession) {
          setSuccess("درخواست ثبت‌نام پردازش شد. اگر این ایمیل برای حساب جدید قابل ثبت باشد، پیام تأیید ارسال می‌شود. صندوق ورودی و هرزنامه را بررسی کنید؛ سپس وارد شوید.");
        }
      }
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : "ورود یا ثبت‌نام ناموفق بود.");
    } finally {
      setBusy(false);
    }
  }

  return <GateShell>
    <div className="gate-card">
      <div className="gate-brand"><span className="gate-mark"><Sprout size={24} /></span><div><strong>آدینه</strong><small>سامانه تخصصی جیره طیور</small></div></div>
      <p className="gate-eyebrow">فضای کاری امن</p>
      <h1>{mode === "signin" ? "ورود به حساب کاربری" : "ایجاد حساب کاربری"}</h1>
      <p className="gate-description">برای همگام‌سازی داده‌ها و دسترسی به فضای کاری، وارد حساب خود شوید.</p>
      <form className="gate-form" onSubmit={submit}>
        <label>ایمیل<input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="name@example.com" required /></label>
        <label>رمز عبور<input type="password" autoComplete={mode === "signin" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} minLength={8} required /></label>
        {(message || error) && <div className="gate-error" role="alert">{message || error}</div>}
        {success && <div className="gate-success" role="status">{success}</div>}
        <button className="primary-button gate-submit" disabled={busy}>{busy ? "در حال بررسی…" : mode === "signin" ? "ورود" : "ثبت‌نام"}</button>
      </form>
      <button className="gate-switch" onClick={() => { setMode(mode === "signin" ? "signup" : "signin"); setMessage(""); setSuccess(""); clearError(); }}>
        {mode === "signin" ? "حساب ندارید؟ ثبت‌نام کنید" : "قبلاً حساب ساخته‌اید؟ وارد شوید"}
      </button>
      <div className="gate-divider"><span>یا</span></div>
      <button className="secondary-button gate-local" onClick={continueLocalOnly}><Cloud size={16} /> ادامه فقط با حافظه محلی</button>
      <p className="gate-footnote"><LockKeyhole size={13} /> اطلاعات ورود در این برنامه ذخیره یا نمایش داده نمی‌شود.</p>
    </div>
  </GateShell>;
}

function WorkspaceScreen() {
  const { workspaces, createWorkspace, selectWorkspace, signOut, continueLocalOnly } = useAuthWorkspace();
  const [name, setName] = useState("مرکز تخصصی سلامت طیور آدینه");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function create(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await createWorkspace(name);
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : "ساخت فضای کاری انجام نشد.");
    } finally {
      setBusy(false);
    }
  }

  return <GateShell>
    <div className="gate-card">
      <div className="gate-brand"><span className="gate-mark"><Users size={23} /></span><div><strong>فضای کاری</strong><small>انتخاب یا ایجاد محیط اختصاصی</small></div></div>
      <h1>فضای کاری خود را مشخص کنید</h1>
      {workspaces.length > 0 && <div className="workspace-choices">{workspaces.map((item) => <button key={item.tenantId} className="workspace-choice" onClick={() => void selectWorkspace(item.tenantId)}><span><strong>{item.name}</strong><small>نقش: {item.role}</small></span><span>ورود</span></button>)}</div>}
      <form className="gate-form" onSubmit={create}>
        <label>نام فضای کاری جدید<input value={name} onChange={(event) => setName(event.target.value)} minLength={2} maxLength={120} required /></label>
        {message && <div className="gate-error">{message}</div>}
        <button className="primary-button gate-submit" disabled={busy}>{busy ? "در حال ایجاد…" : "ایجاد فضای کاری"}</button>
      </form>
      <button className="secondary-button gate-local" onClick={continueLocalOnly}><Cloud size={16} /> ادامه با حافظه محلی</button>
      <button className="gate-switch" onClick={() => void signOut()}>خروج از حساب</button>
    </div>
  </GateShell>;
}

function GateShell({ children }: { children: React.ReactNode }) {
  return <main className="gate-shell" dir="rtl"><div className="gate-background-mark"><Sprout size={210} /></div>{children}</main>;
}