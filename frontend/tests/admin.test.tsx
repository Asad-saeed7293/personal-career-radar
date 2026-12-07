import { fireEvent, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import AdminPage from "@/app/admin/admin-content";

import { server } from "./mocks/server";
import { renderWithProviders } from "./test-utils";

describe("AdminPage", () => {
  it("shows operational status and submits account status changes", async () => {
    let changedStatus: boolean | null = null;
    server.use(
      http.get("http://localhost:8000/api/admin/overview", () =>
        HttpResponse.json({
          users: { total: 2, active: 2, disabled: 0 },
          recent_sign_ins: [],
          research_sources: [{ source: "github", status: "success", last_run_at: "2026-10-16T00:00:00Z", items_new: 3 }],
          recent_source_failures: [],
        }),
      ),
      http.get("http://localhost:8000/api/admin/users", () =>
        HttpResponse.json([
          {
            id: 2,
            email: "analyst@example.com",
            display_name: "Analyst",
            role: "user",
            is_active: true,
            created_at: "2026-10-16T00:00:00Z",
            last_login_at: null,
          },
        ]),
      ),
      http.patch("http://localhost:8000/api/admin/users/2", async ({ request }) => {
        const body = (await request.json()) as { is_active?: boolean };
        changedStatus = body.is_active ?? null;
        return HttpResponse.json({
          id: 2,
          email: "analyst@example.com",
          display_name: "Analyst",
          role: "user",
          is_active: false,
          created_at: "2026-10-16T00:00:00Z",
          last_login_at: null,
        });
      }),
    );

    renderWithProviders(<AdminPage />);

    expect(await screen.findByText("Research service status")).toBeInTheDocument();
    expect(await screen.findByText("analyst@example.com")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Disable" }));

    await waitFor(() => expect(changedStatus).toBe(false));
  });
});
