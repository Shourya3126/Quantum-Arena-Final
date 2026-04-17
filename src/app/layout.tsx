import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Qarena — AI Exam Paper Generator',
  description: 'Build and manage university exam question banks with AI assistance.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
