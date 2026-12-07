import "@testing-library/jest-dom/vitest";
import { afterAll, afterEach, beforeAll, beforeEach, vi } from "vitest";
import { http, HttpResponse } from "msw";
import { createElement, type ReactNode } from "react";

import { server } from "./mocks/server";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ replace: vi.fn() }),
}));
vi.mock("@/components/auth/auth-provider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => createElement("div", null, children),
  useAuth: () => ({
    user: { id: 1, email: "admin@example.com", display_name: "Test Admin", role: "admin" },
    loading: false,
    error: null,
    acceptUser: vi.fn(),
    signOut: vi.fn(),
    retry: vi.fn(),
  }),
}));

beforeAll(() => server.listen());
beforeEach(() => {
  server.use(
    http.get("http://localhost:8000/api/auth/me", () =>
      HttpResponse.json({
        user: { id: 1, email: "admin@example.com", display_name: "Test Admin", role: "admin" },
        csrf_token: "test-csrf-token",
      }),
    ),
    http.get("http://localhost:8000/api/auth/csrf", () => HttpResponse.json({ csrf_token: "test-csrf-token" })),
  );
});
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
