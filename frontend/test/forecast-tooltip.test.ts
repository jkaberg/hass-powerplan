// The forecast's tooltip goes into the page through ECharts' innerHTML: a name is text there, never markup.

import { describe, expect, it } from "vitest";

import { type Bucket, FORECAST_LABELS, forecastOption, type ForecastOpts } from "../src/forecast";

const T0 = Date.parse("2026-09-24T20:00:00Z");
const nf = new Intl.NumberFormat("nb");

const opts: ForecastOpts = {
  now: T0, a0: T0, hours: 1, windowMin: 60, rail: 0, compact: false, fs: 12,
  tf: new Intl.DateTimeFormat("nb", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Oslo" }), nf, nf1: nf,
  labels: FORECAST_LABELS.nb!,
  css: { text: "", text2: "", text3: "", divider: "", card: "", primary: "", error: "", base: "", hold: "", holdLine: "", cheap: "", cheapLine: "", warn: "", priceHi: "", priceLo: "" },
  currency: "NOK", fixedPrice: false,
};

describe("the forecast tooltip", () => {
  it("escapes an appliance name", () => {
    const bucket = { start: T0, end: T0 + 3_600_000, price: 1, estimated: false, baseline: 1, p90: null, hold: 0, moved: { ev: 2 }, ceiling: null } as unknown as Bucket;
    const load = { id: "ev", name: 'Gulvvarme <img src=x onerror="alert(1)">', color: "#123456" };

    const html: string = forecastOption([bucket], [load], opts).tooltip.formatter([{ seriesId: "baseline", value: [0.5, 1] }]);

    expect(html).not.toContain("<img");
    expect(html).toContain("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;");
  });
});
