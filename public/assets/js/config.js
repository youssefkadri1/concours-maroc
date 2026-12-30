// Concours Maroc — public configuration.
// Monetization is intentionally DISABLED by default. Do not enable ads,
// payments, or external trackers without the project owner's explicit approval
// and the corresponding account setup (AdSense / analytics / payment provider).
window.CM_CONFIG = {
  siteName: "Concours Maroc",
  siteUrl: "https://wadifati.cv",
  ads: {
    enabled: false,
    provider: null, // e.g. "adsense" after owner approval + account approval
    slots: []      // no ad slots are rendered while enabled=false
  },
  analytics: {
    enabled: true, // owner enabled 2026-12-30; beacon script is in page templates
    provider: "cloudflare-web-analytics"
  }
};
