import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { InventoryWorkspace } from "./InventoryWorkspace";

describe("InventoryWorkspace", () => {
  it("exposes explicit tenant-scoped authoring and lifecycle actions without inventing stock", () => {
    const html = renderToStaticMarkup(createElement(InventoryWorkspace, {
      apiBaseUrl: "https://api.example.test",
      tenantId: "tenant-123",
      accessToken: "test-token"
    }));
    expect(html).toContain("محل‌های نگهداری");
    expect(html).toContain("ثبت محل انبار جدید");
    expect(html).toContain("ثبت پیش‌نویس واریانت ماده اولیه");
    expect(html).toContain("هش SHA-256 منبع");
    expect(html).toContain("بازبینی مستقل");
    expect(html).toContain("این فرم هیچ محموله‌ای را به واریانت متصل نمی‌کند.");
    expect(html).toContain("تخصیص بازبین مستقل واریانت");
    expect(html).toContain("بازبینی و تصمیم درباره واریانت");
    expect(html).toContain("اتصال محموله به واریانت تأییدشده");
    expect(html).toContain("محموله تأییدشده با COA معتبر");
    expect(html).toContain('value="COA"');
    expect(html).toContain('value="laboratory"');
    expect(html).not.toContain('value="farm_observation"');
    expect(html).toContain("اتصال lot با مدرک");
    expect(html).toContain("ثبت محل انبار");
    expect(html).toContain("فقط برای فضای کاری انتخاب‌شده");
    expect(html).toContain("هنوز اطلاعاتی بارگذاری نشده است");
    expect(html).not.toContain("موجودی قابل استفاده: 0");
  });

  it("exposes provenance requirements and does not present a draft as approved", () => {
    const html = renderToStaticMarkup(createElement(InventoryWorkspace, {
      apiBaseUrl: "https://api.example.test", tenantId: "tenant-123", accessToken: "test-token"
    }));
    expect(html).toContain("ثبت پیش‌نویس واریانت");
    expect(html).toContain("laboratory");
    expect(html).toContain("commercial_permitted");
    expect(html).not.toContain("تأییدشده و فعال");
    expect(html).not.toContain("تأییدشده و فعال");
  });

  it("fails closed when the workspace credentials are absent", () => {
    const html = renderToStaticMarkup(createElement(InventoryWorkspace, {
      apiBaseUrl: "",
      tenantId: "",
      accessToken: ""
    }));
    expect(html).toContain("دریافت اطلاعات از سرور");
    expect(html).toContain("disabled");
  });
  it("shows a guarded stock-coverage form only when a candidate is supplied", () => {
    const html = renderToStaticMarkup(createElement(InventoryWorkspace, {
      apiBaseUrl: "https://api.example.test",
      tenantId: "tenant-123",
      accessToken: "test-token",
      candidateInclusions: { MAIZE_GRAIN: 0.6, SOYBEAN_MEAL: 0.4 },
      candidateOffline: true
    }));
    expect(html).toContain("برآورد پوشش موجودی برای Candidate اخیر");
    expect(html).toContain("تولید روزانه خوراک");
    expect(html).toContain("افق بررسی (روز)");
    expect(html).toContain("Candidate محلی / آفلاین است");
    expect(html).toContain("بدون پیشنهاد خرید ساختگی");
    expect(html).not.toContain("خرید پیشنهادی: 0");
  });

});
