import { Link, Navigate, Route, Routes } from 'react-router-dom'
import CustomerLayout from './layouts/CustomerLayout'
import ProviderLayout from './layouts/ProviderLayout'
import HomePage from './pages/home/HomePage'
import ServicesPage from './pages/services/ServicesPage'
import ServiceDetailsPage from './pages/services/ServiceDetailsPage'
import ProvidersPage from './pages/providers/ProvidersPage'

function ComingSoon({ title }: { title: string }) {
  return (
    <div className="page-placeholder">
      <span className="eyebrow">GWANI POINT</span>
      <h1>{title}</h1>
      <p>This section is being built. Its functionality will be added next.</p>
    </div>
  )
}

function NotFoundPage() {
  return (
    <div className="page-placeholder">
      <span className="eyebrow">404</span>
      <h1>Page not found.</h1>
      <p>The page you're looking for doesn't exist.</p>
      <Link className="button button-primary" to="/">
        Return to marketplace
      </Link>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route element={<CustomerLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/services" element={<ServicesPage />} />
        <Route path="/services/:slug" element={<ServiceDetailsPage />} />
        <Route path="/providers" element={<ProvidersPage />} />
        <Route path="/providers/:providerId" element={<ComingSoon title="Professional profile" />} />
        <Route path="/login" element={<ComingSoon title="Sign in" />} />
        <Route path="/register" element={<ComingSoon title="Create your account" />} />
        <Route path="/bookings" element={<ComingSoon title="My bookings" />} />
        <Route path="/account" element={<ComingSoon title="Your account" />} />
      </Route>

      <Route path="/provider" element={<ProviderLayout />}>
        <Route index element={<Navigate to="/provider/dashboard" replace />} />
        <Route path="dashboard" element={<ComingSoon title="Professional dashboard" />} />
        <Route path="bookings" element={<ComingSoon title="Professional bookings" />} />
        <Route path="services" element={<ComingSoon title="Manage your services" />} />
        <Route path="profile" element={<ComingSoon title="Professional profile" />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
