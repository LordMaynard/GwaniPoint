import { NavLink, Outlet } from 'react-router-dom'
import {
  LayoutDashboard,
  CalendarDays,
  BriefcaseBusiness,
  UserRound,
  ArrowLeft,
} from 'lucide-react'
import { Link } from 'react-router-dom'

export default function ProviderLayout() {
  return (
    <div className="provider-app">
      <aside className="provider-sidebar">
        <Link to="/" className="brand provider-brand">
          <span className="brand-mark">G</span>
          <span className="brand-name">GWANI<span>POINT</span></span>
        </Link>

        <div className="provider-sidebar-heading">
          PROFESSIONAL WORKSPACE
        </div>

        <nav className="provider-navigation">
          <NavLink to="/provider/dashboard">
            <LayoutDashboard size={19} />
            <span>Overview</span>
          </NavLink>

          <NavLink to="/provider/bookings">
            <CalendarDays size={19} />
            <span>Bookings</span>
          </NavLink>

          <NavLink to="/provider/services">
            <BriefcaseBusiness size={19} />
            <span>My services</span>
          </NavLink>

          <NavLink to="/provider/profile">
            <UserRound size={19} />
            <span>My profile</span>
          </NavLink>
        </nav>

        <div className="provider-sidebar-bottom">
          <Link to="/">
            <ArrowLeft size={18} />
            <span>Back to marketplace</span>
          </Link>
        </div>
      </aside>

      <div className="provider-workspace">
        <header className="provider-topbar">
          <div>
            <span className="provider-topbar-label">GWANI POINT</span>
            <span className="provider-topbar-title">Professional workspace</span>
          </div>
          <span className="provider-account-placeholder">
            <UserRound size={18} />
          </span>
        </header>

        <main className="provider-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
