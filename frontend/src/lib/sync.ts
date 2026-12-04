import { localDb } from "./db";

export interface SyncReadiness {
  ready: boolean;
  reason: string;
  pending: number;
}

export async function getSyncReadiness(hasSession: boolean, hasTenant: boolean): Promise<SyncReadiness> {
  const pending = await localDb.outbox.where("status").equals("pending").count();
  if (!navigator.onLine) return { ready: false, reason: "اتصال اینترنت برقرار نیست؛ اطلاعات در حافظه محلی صف می‌شوند.", pending };
  if (!hasSession) return { ready: false, reason: "برای همگام‌سازی باید وارد حساب کاربری شوید.", pending };
  if (!hasTenant) return { ready: false, reason: "فضای کاری فعالی برای این حساب انتخاب نشده است.", pending };
  return { ready: false, reason: "درگاه همگام‌سازی سمت سرور هنوز در این نسخه فعال نشده است؛ هیچ داده‌ای به‌عنوان همگام‌شده علامت نمی‌خورد.", pending };
}