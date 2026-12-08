export interface Service {
  id: number
  category: number
  category_name: string
  category_slug: string
  name: string
  slug: string
  description: string
  is_active: boolean
  is_featured: boolean
  display_order: number
}

export interface ServiceCategory {
  id: number
  name: string
  slug: string
  description: string
  is_active: boolean
  display_order: number
  service_count: number
  services: Service[]
}
