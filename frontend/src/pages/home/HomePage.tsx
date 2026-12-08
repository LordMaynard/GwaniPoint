import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowDown,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  MapPin,
  Search,
} from 'lucide-react'
import { apiRequest } from '../../services/api'
import type { ServiceCategory } from '../../types/catalog'
import './HomePage.css'

const heroSlides = [
  {
    eyebrow: 'SKILLED HANDS. QUALITY WORK.',
    title: 'Make room for better work.',
    description:
      'Find skilled professionals for the repairs, improvements and projects that keep your home moving.',
    image:
      'https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=2200&q=85',
    imageAlt: 'Construction professionals working on a building project',
    number: '01',
  },
  {
    eyebrow: 'YOUR HOME, WELL LOOKED AFTER.',
    title: 'The right help is closer.',
    description:
      'From everyday maintenance to the jobs you have been putting off, find the service you need.',
    image:
      'https://images.unsplash.com/photo-1581578731548-c64695cc6952?auto=format&fit=crop&w=2200&q=85',
    imageAlt: 'Professional home cleaning in progress',
    number: '02',
  },
  {
    eyebrow: 'GOOD WORK STARTS HERE.',
    title: 'Bring every project to life.',
    description:
      'Explore local services, discuss the details and book when you are ready to get started.',
    image:
      'https://images.unsplash.com/photo-1621905251189-08b45d6a269e?auto=format&fit=crop&w=2200&q=85',
    imageAlt: 'Electrician carrying out professional electrical work',
    number: '03',
  },
]

const categoryImages: Record<string, string> = {
  plumbing:
    'https://images.unsplash.com/photo-1607472586893-edb57bdc0e39?auto=format&fit=crop&w=900&q=80',
  'electrical-services':
    'https://images.unsplash.com/photo-1621905251189-08b45d6a269e?auto=format&fit=crop&w=900&q=80',
  'generator-repairs-and-maintenance':
    'https://images.unsplash.com/photo-1473341304170-971dccb5ac1e?auto=format&fit=crop&w=900&q=80',
  'air-conditioning-and-refrigeration':
    'https://images.unsplash.com/photo-1631545806609-3f8b7f7b1a3c?auto=format&fit=crop&w=900&q=80',
  'cleaning-services':
    'https://images.unsplash.com/photo-1581578731548-c64695cc6952?auto=format&fit=crop&w=900&q=80',
  'painting-and-decoration':
    'https://images.unsplash.com/photo-1562259949-e8e7689d7828?auto=format&fit=crop&w=900&q=80',
  'carpentry-and-furniture':
    'https://images.unsplash.com/photo-1504148455328-c376907d081c?auto=format&fit=crop&w=900&q=80',
  'welding-and-metal-fabrication':
    'https://images.unsplash.com/photo-1504917595217-d4dc5ebe6122?auto=format&fit=crop&w=900&q=80',
  'tiling-and-flooring':
    'https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=900&q=80',
  'roofing-and-ceiling':
    'https://images.unsplash.com/photo-1635424710928-4bafc7b8e8a4?auto=format&fit=crop&w=900&q=80',
  'building-and-construction':
    'https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=900&q=80',
  'automotive-repairs':
    'https://images.unsplash.com/photo-1486262715619-67b85e0b08d3?auto=format&fit=crop&w=900&q=80',
  'solar-installation-and-maintenance':
    'https://images.unsplash.com/photo-1509391366360-2e959784a276?auto=format&fit=crop&w=900&q=80',
  'laundry-and-dry-cleaning':
    'https://images.unsplash.com/photo-1517677208171-0bc6725a3e60?auto=format&fit=crop&w=900&q=80',
  'moving-and-relocation':
    'https://images.unsplash.com/photo-1600518464441-9154a4dea21b?auto=format&fit=crop&w=900&q=80',
}

export default function HomePage() {
  const navigate = useNavigate()
  const [categories, setCategories] = useState<ServiceCategory[]>([])
  const [search, setSearch] = useState('')
  const [activeSlide, setActiveSlide] = useState(0)
  const [paused, setPaused] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)

  useEffect(() => {
    apiRequest<ServiceCategory[]>('/catalog/categories/')
      .then(setCategories)
      .catch(() => setError(true))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (paused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return
    }

    const timer = window.setInterval(() => {
      setActiveSlide(current => (current + 1) % heroSlides.length)
    }, 6500)

    return () => window.clearInterval(timer)
  }, [paused])

  const featuredServices = useMemo(
    () =>
      categories
        .flatMap(category =>
          category.services
            .filter(service => service.is_featured)
            .map(service => ({
              ...service,
              category_name: category.name,
            })),
        )
        .slice(0, 6),
    [categories],
  )

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = search.trim()
    navigate(query ? `/services?search=${encodeURIComponent(query)}` : '/services')
  }

  function changeSlide(direction: number) {
    setActiveSlide(current =>
      (current + direction + heroSlides.length) % heroSlides.length,
    )
  }

  const slide = heroSlides[activeSlide]

  return (
    <main className="home-page">
      <section
        className="cinematic-hero"
        onMouseEnter={() => setPaused(true)}
        onMouseLeave={() => setPaused(false)}
        aria-label="GWANI POINT marketplace introduction"
      >
        {heroSlides.map((item, index) => (
          <div
            className={`cinematic-hero-slide ${index === activeSlide ? 'is-active' : ''}`}
            key={item.number}
            aria-hidden={index !== activeSlide}
          >
            <img src={item.image} alt={item.imageAlt} />
          </div>
        ))}

        <div className="cinematic-hero-shade" />

        <div className="cinematic-hero-content">
          <span className="cinematic-eyebrow">{slide.eyebrow}</span>
          <h1 key={slide.number}>{slide.title}</h1>
          <p>{slide.description}</p>

          <form className="cinematic-search" onSubmit={handleSearch}>
            <Search size={20} aria-hidden="true" />
            <input
              aria-label="Search for a service"
              value={search}
              onChange={event => setSearch(event.target.value)}
              placeholder="What do you need help with?"
            />
            <button type="submit">
              Explore services <ArrowUpRight size={18} />
            </button>
          </form>

          <div className="cinematic-location">
            <MapPin size={15} />
            <span>Serving Port Harcourt, Rivers State</span>
          </div>
        </div>

        <div className="cinematic-hero-bottom">
          <Link to="/services" className="hero-discover-link">
            Discover the marketplace <ArrowDown size={16} />
          </Link>

          <div className="hero-slide-controls" aria-label="Hero slideshow controls">
            <span className="hero-slide-count">
              {slide.number} <span>/ 03</span>
            </span>
            <div className="hero-slide-progress">
              {heroSlides.map((item, index) => (
                <button
                  key={item.number}
                  type="button"
                  className={index === activeSlide ? 'is-active' : ''}
                  onClick={() => setActiveSlide(index)}
                  aria-label={`Show slide ${index + 1}`}
                  aria-pressed={index === activeSlide}
                />
              ))}
            </div>
            <button
              type="button"
              className="hero-arrow"
              onClick={() => changeSlide(-1)}
              aria-label="Previous slide"
            >
              <ChevronLeft size={19} />
            </button>
            <button
              type="button"
              className="hero-arrow"
              onClick={() => changeSlide(1)}
              aria-label="Next slide"
            >
              <ChevronRight size={19} />
            </button>
          </div>
        </div>
      </section>

      <section className="home-intro-strip">
        <p>
          A better way to find the people who get things done.
        </p>
        <span>
          <MapPin size={15} /> PORT HARCOURT, NIGERIA
        </span>
      </section>

      <section className="home-category-section">
        <div className="editorial-section-heading">
          <div>
            <span className="section-kicker">EXPLORE WHAT YOU NEED</span>
            <h2>Find your kind of help.</h2>
          </div>
          <Link to="/services" className="editorial-link">
            View all services <ArrowUpRight size={17} />
          </Link>
        </div>

        {loading ? (
          <div className="category-loading">Loading service categories...</div>
        ) : error ? (
          <div className="category-feedback">
            <p>We couldn't load the service categories.</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
            >
              Try again
            </button>
          </div>
        ) : categories.length === 0 ? (
          <div className="category-feedback">
            Service categories will appear here when available.
          </div>
        ) : (
          <div className="category-rail">
            {categories.map(category => (
              <Link
                to={`/services?category=${encodeURIComponent(category.slug)}`}
                className="category-rail-card"
                key={category.id}
              >
                <div className="category-rail-image">
                  <img
                    src={
                      categoryImages[category.slug] ??
                      'https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=900&q=80'
                    }
                    alt=""
                    loading="lazy"
                  />
                  <span className="category-rail-arrow">
                    <ArrowUpRight size={19} />
                  </span>
                </div>
                <div className="category-rail-caption">
                  <div>
                    <h3>{category.name}</h3>
                    <span>
                      {category.service_count}{' '}
                      {category.service_count === 1 ? 'service' : 'services'}
                    </span>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="home-editorial-feature">
        <div className="editorial-feature-image">
          <img
            src="https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=1400&q=85"
            alt="Professionals working together on a construction project"
            loading="lazy"
          />
          <span className="editorial-image-caption">
            BUILT AROUND THE WORK THAT MATTERS
          </span>
        </div>
        <div className="editorial-feature-copy">
          <span className="section-kicker">A MORE CONSIDERED WAY TO BOOK</span>
          <h2>Know what you need. Find who can do it.</h2>
          <p>
            Explore the service catalogue, connect with professionals and
            discuss the details of your job before confirming a booking.
          </p>
          <Link to="/services" className="editorial-link">
            Explore the catalogue <ArrowUpRight size={17} />
          </Link>
        </div>
      </section>

      {featuredServices.length > 0 && (
        <section className="home-featured-section">
          <div className="editorial-section-heading">
            <div>
              <span className="section-kicker">A PLACE TO START</span>
              <h2>Services worth exploring.</h2>
            </div>
            <Link to="/services" className="editorial-link">
              Browse all services <ArrowUpRight size={17} />
            </Link>
          </div>

          <div className="featured-service-rail">
            {featuredServices.map(service => (
              <Link
                to={`/services/${service.slug}`}
                className="featured-service-item"
                key={service.id}
              >
                <span>{service.category_name}</span>
                <h3>{service.name}</h3>
                <p>
                  {service.description ||
                    'Explore this service and find out more.'}
                </p>
                <span className="featured-service-link">
                  Explore service <ArrowUpRight size={16} />
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}

      <section className="home-process-section">
        <div className="process-heading">
          <span className="section-kicker">HOW IT WORKS</span>
          <h2>Three steps to getting started.</h2>
          <p>
            A clear process from the first search to the start of your service.
          </p>
        </div>

        <div className="process-steps">
          <article>
            <span>01</span>
            <h3>Explore</h3>
            <p>Find the service that matches the work you need done.</p>
          </article>
          <article>
            <span>02</span>
            <h3>Agree</h3>
            <p>Discuss the job, schedule and price with your chosen professional.</p>
          </article>
          <article>
            <span>03</span>
            <h3>Book</h3>
            <p>Confirm the agreed details and pay securely before work begins.</p>
          </article>
        </div>
      </section>

      <section className="home-provider-banner">
        <div>
          <span className="section-kicker">FOR SERVICE PROFESSIONALS</span>
          <h2>Your skills deserve to be found.</h2>
          <p>
            Build your presence on GWANI POINT and connect with people looking
            for the work you do.
          </p>
        </div>
        <Link to="/register" className="provider-banner-link">
          Join the marketplace <ArrowUpRight size={19} />
        </Link>
      </section>
    </main>
  )
}


