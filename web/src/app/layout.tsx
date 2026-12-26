import { Manrope, Noto_Sans_Georgian } from 'next/font/google';
import { ThemeProvider } from 'next-themes';
import { type ReactNode } from 'react';

import { Toaster } from '@/shared/components/ui/sonner';
import { APP_NAME } from '@/shared/constants/app';

import type { Metadata, Viewport } from 'next';

import './globals.css';

const manrope = Manrope({ variable: '--font-manrope', subsets: ['latin', 'latin-ext', 'cyrillic'] });
const georgian = Noto_Sans_Georgian({ variable: '--font-georgian', subsets: ['georgian'] });

export const metadata: Metadata = {
  title: { default: `${APP_NAME} demo`, template: `%s · ${APP_NAME} demo` },
  description: 'A demo with invented jobs: a daily job search that reads thousands of posts and shows the few worth your time.',
  robots: { index: false, follow: false, nocache: true },
};
export const viewport: Viewport = {
  themeColor: [{ media: '(prefers-color-scheme: light)', color: '#f4f6f5' }, { media: '(prefers-color-scheme: dark)', color: '#191d1c' }],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${manrope.variable} ${georgian.variable} antialiased`} suppressHydrationWarning>
      <body className="min-h-dvh">
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
          {children}
          <Toaster position="bottom-center" offset={24} mobileOffset={{ bottom: 88 }} />
        </ThemeProvider>
      </body>
    </html>
  );
}
