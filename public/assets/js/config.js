// Concours Maroc — public configuration.
// Monetization is intentionally DISABLED by default. Do not enable ads,
// payments, or external trackers without the project owner's explicit approval
// and the corresponding account setup (AdSense / analytics / payment provider).
window.CM_CONFIG = {
  siteName: "Concours Maroc",
  siteUrl: "https://concours-maroc.kadri-y657.workers.dev",
  ads: {
    enabled: false,
    provider: null, // e.g. "adsense" after owner approval + account approval
    slots: []      // no ad slots are rendered while enabled=false
  },
  analytics: {
    enabled: false,
    provider: null // e.g. "cloudflare-web-analytics" after owner setup
  }
};
