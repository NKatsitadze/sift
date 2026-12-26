import type { NextConfig } from 'next';

const isProduction = process.env.NODE_ENV === 'production';

const headers = [
  { key: 'X-Robots-Tag', value: 'noindex, nofollow' },   // nobody should find an invented job in a search engine
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  { key: 'X-Frame-Options', value: 'DENY' },
  { key: 'Referrer-Policy', value: 'no-referrer' },
  { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
  ...(isProduction ? [
    // The demo has no server to talk to, so the browser is told not to contact any other address.
    {
      key: 'Content-Security-Policy',
      value: "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        + "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'",
    },
    { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains' },
  ] : []),
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  reactCompiler: true,
  typedRoutes: true,
  headers: () => Promise.resolve([{ source: '/:path*', headers }]),
};

export default nextConfig;
