import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import {
  ArrowUpRight,
  CalendarDays,
  MapPin,
  Menu,
  Search,
  UserRound,
  X,
} from 'lucide-react'
import './CustomerLayout.css'

export default function CustomerLayout() {
  const [menuOpen, setMenuOpen] = useState(false)

  const closeMenu = () => setMenuOpen(false)

  return (
    <div className="gp-customer-app">
      <header className="gp-site-header">
        <div className="gp-announcement">
          <span>THE SERVICE MARKETPLACE FOR PORT HARCOURT</span>
          <span className="gp-announcement-location">
            <MapPin size={13} />
            RIVERS STATE, NIGERIA
          </span>
        </div>

        <div className="gp-navigation-wrap">
          <div className="gp-navigation-inner">
            <Link to="/" className="gp-brand" onClick={closeMenu}>
              <span className="gp-brand-symbol">G</span>
              <span className="gp-brand-wordmark">
                GWANI<span>POINT</span>
              </span>
            </Link>

            <button
              className="gp-mobile-toggle"
              type="button"
              aria-label={menuOpen ? 'Close navigation' : 'Open navigation'}
              aria-expanded={menuOpen}
              aria-controls="gp-main-navigation"
              onClick={() => setMenuOpen(current => !current)}
            >
              {menuOpen ? <X size={22} /> : <Menu size={22} />}
            </button>

            <nav
              id="gp-main-navigation"
              className={`gp-main-navigation ${menuOpen ? 'is-open' : ''}`}
              aria-label="Main navigation"
            >
              <div className="gp-nav-links">
                <NavLink to="/services" onClick={closeMenu}>
                  Explore services
                </NavLink>
                <NavLink to="/providers" onClick={closeMenu}>
                  Professionals
                </NavLink>
                <NavLink to="/bookings" onClick={closeMenu}>
                  My bookings
                </NavLink>
              </div>

              <div className="gp-nav-actions">
                <Link
                  to="/login"
                  className="gp-sign-in"
                  onClick={closeMenu}
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  className="gp-get-started"
                  onClick={closeMenu}
                >
                  Get started <ArrowUpRight size={16} />
                </Link>
              </div>
            </nav>
          </div>
        </div>
      </header>

      <main className="gp-customer-main">
        <Outlet />
      </main>

      <footer className="gp-site-footer">
        <div className="gp-footer-main">
          <div className="gp-footer-intro">
            <Link to="/" className="gp-brand gp-footer-brand">
              <span className="gp-brand-symbol">G</span>
              <span className="gp-brand-wordmark">
                GWANI<span>POINT</span>
              </span>
            </Link>

            <p>
              Skilled professionals. Everyday services. Better connections
              for homes and businesses.
            </p>

            <span className="gp-footer-location">
              <MapPin size={14} />
              PORT HARCOURT, NIGERIA
            </span>
          </div>

          <div className="gp-footer-column">
            <h2>Marketplace</h2>
            <Link to="/services">
              <Search size={15} /> Explore services
            </Link>
            <Link to="/providers">
              <UserRound size={15} /> Find professionals
            </Link>
            <Link to="/register">
              Become a professional <ArrowUpRight size={14} />
            </Link>
          </div>

          <div className="gp-footer-column">
            <h2>Your account</h2>
            <Link to="/login">Sign in</Link>
            <Link to="/register">Create an account</Link>
            <Link to="/bookings">
              <CalendarDays size={15} /> My bookings
            </Link>
          </div>
        </div>

        <div className="gp-footer-bottom">
          <span>© {new Date().getFullYear()} GWANI POINT. All rights reserved.</span>
          <span>Built for the people and businesses of Port Harcourt.</span>
        </div>
      </footer>
    </div>
  )
}
