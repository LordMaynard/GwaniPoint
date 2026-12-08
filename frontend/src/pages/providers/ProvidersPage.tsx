import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, UserRoundSearch, RefreshCw } from 'lucide-react'
import { apiRequest } from '../../services/api'

interface Provider {
  id: number
  [key: string]: unknown
}

interface ProviderResponse {
  count: number
  next: string | null
  previous: string | null
  results: Provider[]
}

export default function ProvidersPage() {
  const [providers, setProviders] = useState<Provider[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadProviders() {
    setLoading(true)
    setError('')

    try {
      const data = await apiRequest<ProviderResponse>('/providers/')
      setProviders(data.results)
    } catch {
      setError('We could not load professionals right now. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadProviders()
  }, [])

  return (
    <div className="providers-page">
      <section className="providers-heading">
        <span className="eyebrow">YOUR LOCAL SERVICE NETWORK</span>
        <h1>Find skilled professionals.</h1>
        <p>
          Discover service professionals for your home, vehicle and
          business in Port Harcourt.
        </p>

        <div className="providers-search-note">
          <Search size={19} />
          <span>Professional listings are sourced from registered providers.</span>
        </div>
      </section>

      <section className="providers-results">
        <div className="section-heading">
          <div>
            <span className="eyebrow">PROFESSIONAL DIRECTORY</span>
            <h2>Available professionals</h2>
          </div>
          {!loading && !error && (
            <span className="catalogue-count">
              {providers.length} listed
            </span>
          )}
        </div>

        {loading && (
          <div className="catalogue-message">
            <span className="loading-icon">
              <RefreshCw size={23} />
            </span>
            <p>Finding registered professionals...</p>
          </div>
        )}

        {error && (
          <div className="catalogue-message catalogue-error">
            <p>{error}</p>
            <button type="button" onClick={() => void loadProviders()}>
              Try again
            </button>
          </div>
        )}

        {!loading && !error && providers.length === 0 && (
          <div className="providers-empty-state">
            <div className="providers-empty-icon">
              <UserRoundSearch size={30} />
            </div>
            <h3>Professional listings are coming soon.</h3>
            <p>
              There are no public professional profiles available yet.
              You can explore our service directory while more
              professionals join GWANI POINT.
            </p>
            <Link to="/services" className="button button-primary">
              Explore services
            </Link>
          </div>
        )}
      </section>
    </div>
  )
}
