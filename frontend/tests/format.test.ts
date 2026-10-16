import { describe, expect, it } from "vitest";

import { formatKarachi } from "@/lib/format";

describe("formatKarachi", () => {
  it("adds the fixed 5-hour Karachi offset to a UTC ISO timestamp", () => {
    expect(formatKarachi("2026-01-02T00:00:00Z")).toBe("Jan 2, 2026, 05:00 PKT");
  });

  it("rolls over to the next day correctly near midnight UTC", () => {
    expect(formatKarachi("2026-01-01T20:30:00Z")).toBe("Jan 2, 2026, 01:30 PKT");
  });
});
