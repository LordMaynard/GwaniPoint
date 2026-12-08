import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  ArrowRight,
  LoaderCircle,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { apiRequest } from '../../services/api'
import type { ServiceCategory } from '../../types/catalog'

export default function ServicesPage() {
  const [searchParams, setSearchParams] = useSearchParams()

  const [categories, setCategories] = useState<ServiceCategory[]>([])
  const [search, setSearch] = useState(searchParams.get('search') ?? '')
  const [selectedCategory, setSelectedCategory] = useState(
    searchParams.get('category') ?? '',
  )
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    let active = true

    setLoading(true)
    setError('')

    apiRequest<ServiceCategory[]>('/catalog/categories/')
      .then((data) => {
        if (active) {
          setCategories(data.filter((category) => category.is_active))
        }
      })
      .catch(() => {
        if (active) {
          setError(
            'We could not load the service directory. Please check your connection and try again.',
          )
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [retryCount])

  const updateFilters = (nextSearch: string, nextCategory: string) => {
    setSearch(nextSearch)
    setSelectedCategory(nextCategory)

    const params = new URLSearchParams()

    if (nextSearch.trim()) {
      params.set('search', nextSearch)
    }

    if (nextCategory) {
      params.set('category', nextCategory)
    }

    setSearchParams(params, { replace: true })
  }

  const filteredCategories = useMemo(() => {
    const term = search.trim().toLowerCase()

    return categories
      .filter((category) => {
        return !selectedCategory || category.slug === selectedCategory
      })
      .map((category) => {
        const categoryMatches = category.name.toLowerCase().includes(term)

        const matchingServices = category.services.filter((service) => {
          if (!term || categoryMatches) return true

          return (
            service.name.toLowerCase().includes(term) ||
            service.description.toLowerCase().includes(term)
          )
        })

        return {
          ...category,
          services: matchingServices,
        }
      })
      .filter((category) => category.services.length > 0)
  }, [categories, search, selectedCategory])

  const matchingServiceCount = filteredCategories.reduce(
    (total, category) => total + category.services.length,
    0,
  )

  const hasActiveFilters = Boolean(search.trim() || selectedCategory)

  return (
    <div className="catalogue-page">
      <section className="catalogue-heading">
        <span className="eyebrow">THE GWANI POINT MARKETPLACE</span>

        <h1>Find the right service for the job.</h1>

        <p>
          Explore skilled services for your home, vehicle and business
          across Port Harcourt.
        </p>

        <div className="catalogue-search">
          <Search size={20} />
          <input
            type="search"
            value={search}
            onChange={(event) =>
              updateFilters(event.target.value, selectedCategory)
            }
            placeholder="Search plumbing, electrical repairs, cleaning..."
            aria-label="Search services"
          />
          {search && (
            <button
              type="button"
              className="catalogue-clear-search"
              aria-label="Clear search"
              onClick={() => updateFilters('', selectedCategory)}
            >
              <X size={17} />
            </button>
          )}
        </div>

        <span className="catalogue-location">
          Serving Port Harcourt, Rivers State
        </span>
      </section>

      <section className="catalogue-results">
        <div className="catalogue-toolbar">
          <div className="section-heading">
            <div>
              <span className="eyebrow">SERVICE DIRECTORY</span>
              <h2>Explore our services</h2>
            </div>

            {!loading && !error && (
              <span className="catalogue-count">
                {matchingServiceCount} services available
              </span>
            )}
          </div>

          <div className="catalogue-filter">
            <SlidersHorizontal size={17} />
            <label htmlFor="category-filter">Category</label>
            <select
              id="category-filter"
              value={selectedCategory}
              onChange={(event) =>
                updateFilters(search, event.target.value)
              }
            >
              <option value="">All categories</option>
              {categories.map((category) => (
                <option key={category.id} value={category.slug}>
                  {category.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {hasActiveFilters && (
          <div className="catalogue-active-filters">
            <span>
              Showing filtered results
              {selectedCategory
                ? ` in ${
                    categories.find(
                      (category) => category.slug === selectedCategory,
                    )?.name ?? 'selected category'
                  }`
                : ''}
            </span>

            <button
              type="button"
              onClick={() => updateFilters('', '')}
            >
              Clear filters <X size={14} />
            </button>
          </div>
        )}

        {loading && (
          <div className="catalogue-message" aria-live="polite">
            <LoaderCircle className="loading-icon" size={24} />
            <p>Loading available services...</p>
          </div>
        )}

        {error && (
          <div className="catalogue-message catalogue-error" role="alert">
            <p>{error}</p>
            <button
              type="button"
              onClick={() => setRetryCount((count) => count + 1)}
            >
              Try again
            </button>
          </div>
        )}

        {!loading && !error && filteredCategories.length === 0 && (
          <div className="catalogue-message">
            <Search size={25} />
            <h3>No matching services found</h3>
            <p>
              Try a different search term or select another category.
            </p>
            <button
              type="button"
              onClick={() => updateFilters('', '')}
            >
              Clear filters
            </button>
          </div>
        )}

        {!loading && !error && filteredCategories.length > 0 && (
          <div className="category-list">
            {filteredCategories.map((category) => (
              <article className="category-section" key={category.id}>
                <div className="category-heading">
                  <div>
                    <h3>{category.name}</h3>
                    <p>{category.description}</p>
                  </div>

                  <span>
                    {category.services.length}{' '}
                    {category.services.length === 1 ? 'service' : 'services'}
                  </span>
                </div>

                <div className="service-list">
                  {category.services.map((service) => (
                    <Link
                      className="service-list-item"
                      to={`/services/${service.slug}`}
                      key={service.id}
                    >
                      <span>{service.name}</span>
                      <ArrowRight size={17} />
                    </Link>
                  ))}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
