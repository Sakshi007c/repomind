import { describe, it, expect } from "vitest";
import { apiErrorMessage } from "@/lib/api";

describe("apiErrorMessage", () => {
  it("prefers the structured API error message", () => {
    const err = { response: { data: { error: { code: "conflict", message: "Repo already connected" } } } };
    expect(apiErrorMessage(err)).toBe("Repo already connected");
  });

  it("reads a FastAPI string detail", () => {
    const err = { response: { data: { detail: "Not authenticated" } } };
    expect(apiErrorMessage(err)).toBe("Not authenticated");
  });

  it("reads the first message of a FastAPI validation detail array", () => {
    const err = { response: { data: { detail: [{ msg: "field required", loc: ["body", "email"] }] } } };
    expect(apiErrorMessage(err)).toBe("field required");
  });

  it("falls back to the axios message, then the default", () => {
    expect(apiErrorMessage({ message: "Network Error" })).toBe("Network Error");
    expect(apiErrorMessage({}, "boom")).toBe("boom");
    expect(apiErrorMessage(undefined)).toBe("Something went wrong");
  });
});
