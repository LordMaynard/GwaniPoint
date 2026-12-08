import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  BriefcaseBusiness,
  MapPin,
  ShieldCheck,
} from 'lucide-react'
import { apiRequest } from '../../services/api'
import type { Service } from '../../types/catalog'

export default function ServiceDetailsPage() {
  const { slug } = useParams<{ slug: string }>()

  const [service, setService] = useState<Service | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    let active = true

    setLoading(true)
    setError('')
    setService(null)

    if (!slug) {
      setError('The requested service could not be identified.')
      setLoading(false)
      return
    }

    apiRequest<Service>(`/catalog/services/${encodeURIComponent(slug)}/`)
      .then((data) => {
        if (active) {
          if (data.is_active) {
            setService(data)
          } else {
            setError('This service is currently unavailable.')
          }
        }
      })
      .catch(() => {
        if (active) {
          setError(
            'We could not load this service. Please check your connection and try again.',
          )
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [slug, retryCount])

  if (loading) {
    return (
      <main className="service-detail-state" aria-live="polite">
        <div className="service-detail-loader" />
        <p>Loading service information...</p>
      </main>
    )
  }

  if (error || !service) {
    return (
      <main className="service-detail-state">
        <span className="eyebrow">SERVICE INFORMATION</span>
        <h1>We couldn't load this service.</h1>
        <p>{error || 'The requested service could not be found.'}</p>

        <div className="service-detail-state-actions">
          <button
            type="button"
            className="button button-primary"
            onClick={() => setRetryCount((count) => count + 1)}
          >
            Try again
          </button>

          <Link className="button button-secondary" to="/services">
            Back to services
          </Link>
        </div>
      </main>
    )
  }

  return (
    <main className="service-detail-page">
      <div className="service-detail-breadcrumb">
        <Link to="/">Home</Link>
        <span>/</span>
        <Link to="/services">Services</Link>
        <span>/</span>
        <Link to={`/services?category=${service.category_slug}`}>
          {service.category_name}
        </Link>
        <span>/</span>
        <span>{service.name}</span>
      </div>

      <section className="service-detail-hero">
        <div className="service-detail-copy">
          <Link
            className="service-detail-back"
            to="/services"
          >
            <ArrowLeft size={15} />
            All services
          </Link>

          <span className="eyebrow">{service.category_name}</span>

          <h1>{service.name}</h1>

          <p className="service-detail-description">
            {service.description}
          </p>

          <div className="service-detail-location">
            <MapPin size={17} />
            <span>Available across Port Harcourt, Rivers State</span>
          </div>

          <Link className="button button-primary" to="/providers">
            Explore professionals
            <ArrowRight size={17} />
          </Link>
        </div>

        <div className="service-detail-aside">
          <div className="service-detail-aside-top">
            <span className="eyebrow">GWANI POINT MARKETPLACE</span>
            <BriefcaseBusiness size={29} strokeWidth={1.5} />
          </div>

          <h2>Find the right professional for the job.</h2>

          <p>
            Explore the professional directory and find service providers
            listed on GWANI POINT.
          </p>

          <div className="service-detail-aside-footer">
            <ShieldCheck size={18} />
            <span>Make informed booking decisions</span>
          </div>
        </div>
      </section>

      <section className="service-detail-information">
        <div>
          <span className="eyebrow">ABOUT THIS SERVICE</span>
          <h2>What this service covers</h2>
          <p>{service.description}</p>
        </div>

        <div className="service-detail-information-note">
          <span className="eyebrow">NEXT STEP</span>
          <h3>Ready to find help?</h3>
          <p>
            Browse the professional directory to see who is currently
            listed on the marketplace.
          </p>
          <Link to="/providers">
            View professionals <ArrowRight size={16} />
          </Link>
        </div>
      </section>
    </main>
  )
}
