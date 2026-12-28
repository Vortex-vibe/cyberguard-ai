import { beforeEach, describe, expect, it } from "vitest";
import {
  ACCESS_KEY, REFRESH_KEY, buildQuery, clearTokens, getAccessToken, getRefreshToken, hasToken, setTokens,
} from "./api";

describe("api token helpers (no network)", () => {
  beforeEach(() => window.localStorage.clear());

  it("stores, reads and clears tokens", () => {
    expect(hasToken()).toBe(false);
    setTokens("access-123", "refresh-456");
    expect(getAccessToken()).toBe("access-123");
    expect(getRefreshToken()).toBe("refresh-456");
    expect(window.localStorage.getItem(ACCESS_KEY)).toBe("access-123");
    expect(window.localStorage.getItem(REFRESH_KEY)).toBe("refresh-456");
    expect(hasToken()).toBe(true);
    clearTokens();
    expect(getAccessToken()).toBeNull();
    expect(hasToken()).toBe(false);
  });

  it("keeps refresh token when only access is rotated", () => {
    setTokens("a1", "r1");
    setTokens("a2");
    expect(getAccessToken()).toBe("a2");
    expect(getRefreshToken()).toBe("r1");
  });

  it("builds query strings skipping empty values", () => {
    expect(buildQuery({ search: "bot", page: 2, label: "", anomaly: undefined, flag: false }))
      .toBe("?search=bot&page=2&flag=false");
    expect(buildQuery({})).toBe("");
  });
});
