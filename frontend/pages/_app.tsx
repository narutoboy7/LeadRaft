import "@/styles/globals.css";
import { ClerkProvider } from '@clerk/nextjs'
import type { AppProps } from 'next/app'
import '../styles/globals.css'
import Navigation from '../components/Navigation'
import Layout from '../components/Layout'
import { useRouter } from 'next/router'

export default function App({ Component, pageProps }: AppProps) {
  const router = useRouter()
  
  // Pages that should not use the layout
  const isNoLayoutPage = router.pathname.startsWith('/sign-in') || router.pathname.startsWith('/sign-up')
  const useLayout = !isNoLayoutPage
  
  return (
    <ClerkProvider>
      {useLayout ? (
        <Layout>
          <Component {...pageProps} />
        </Layout>
      ) : (
        <>
          <Navigation />
          <Component {...pageProps} />
        </>
      )}
    </ClerkProvider>
  )
}
