/**
 * Centralized API utilities
 * Ensures consistent API_URL usage across the app
 */

export const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

export async function trackVisitor(pagePath?: string) {
  try {
    const userAgent = navigator.userAgent;
    const params = new URLSearchParams();
    params.append("user_agent", userAgent);
    if (pagePath) {
      params.append("page_path", pagePath);
    }
    
    await fetch(`${API_URL}/visitors?${params.toString()}`, {
      method: "POST",
    });
  } catch (error) {
    // Silent fail - visitor tracking shouldn't break the app
    console.debug("Visitor tracking failed:", error);
  }
}
