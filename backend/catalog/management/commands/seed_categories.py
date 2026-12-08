
"""
Seed the initial GWANI POINT service categories.

Usage:
    python manage.py seed_categories

The command is safe to run multiple times.
Existing categories are preserved and are not duplicated.
"""

from django.core.management.base import BaseCommand

from catalog.models import ServiceCategory


CATEGORIES = [
    {
        "name": "Plumbing",
        "slug": "plumbing",
        "description": (
            "Professional plumbing services, including pipe "
            "installation, leak repairs, drainage and water systems."
        ),
        "display_order": 1,
    },
    {
        "name": "Electrical Services",
        "slug": "electrical-services",
        "description": (
            "Residential and commercial electrical installation, "
            "repairs, wiring and maintenance."
        ),
        "display_order": 2,
    },
    {
        "name": "Generator Repairs and Maintenance",
        "slug": "generator-repairs-maintenance",
        "description": (
            "Generator installation, troubleshooting, servicing "
            "and maintenance."
        ),
        "display_order": 3,
    },
    {
        "name": "Air Conditioning and Refrigeration",
        "slug": "air-conditioning-refrigeration",
        "description": (
            "Air conditioner and refrigeration installation, "
            "repairs, servicing and maintenance."
        ),
        "display_order": 4,
    },
    {
        "name": "Cleaning Services",
        "slug": "cleaning-services",
        "description": (
            "Residential, commercial, office and post-construction "
            "cleaning services."
        ),
        "display_order": 5,
    },
    {
        "name": "Painting and Decoration",
        "slug": "painting-decoration",
        "description": (
            "Interior and exterior painting, wall finishing "
            "and decorative services."
        ),
        "display_order": 6,
    },
    {
        "name": "Carpentry and Furniture",
        "slug": "carpentry-furniture",
        "description": (
            "Furniture making, woodwork, carpentry, repairs "
            "and installation."
        ),
        "display_order": 7,
    },
    {
        "name": "Welding and Metal Fabrication",
        "slug": "welding-metal-fabrication",
        "description": (
            "Metal fabrication, welding, gates, railings "
            "and structural metalwork."
        ),
        "display_order": 8,
    },
    {
        "name": "Tiling and Flooring",
        "slug": "tiling-flooring",
        "description": (
            "Floor and wall tiling, flooring installation, "
            "repairs and finishing."
        ),
        "display_order": 9,
    },
    {
        "name": "Roofing and Ceiling",
        "slug": "roofing-ceiling",
        "description": (
            "Roof installation, roof repairs, ceiling installation "
            "and ceiling repairs."
        ),
        "display_order": 10,
    },
    {
        "name": "Building and Construction",
        "slug": "building-construction",
        "description": (
            "Building construction, masonry, renovation "
            "and general construction services."
        ),
        "display_order": 11,
    },
    {
        "name": "Automotive Repairs",
        "slug": "automotive-repairs",
        "description": (
            "Vehicle diagnostics, mechanical repairs, "
            "maintenance and related automotive services."
        ),
        "display_order": 12,
    },
    {
        "name": "Solar Installation and Maintenance",
        "slug": "solar-installation-maintenance",
        "description": (
            "Solar panel installation, inverter systems, "
            "battery installation and solar maintenance."
        ),
        "display_order": 13,
    },
    {
        "name": "Laundry and Dry Cleaning",
        "slug": "laundry-dry-cleaning",
        "description": (
            "Laundry, washing, ironing, garment care "
            "and dry-cleaning services."
        ),
        "display_order": 14,
    },
    {
        "name": "Moving and Relocation",
        "slug": "moving-relocation",
        "description": (
            "Household and office moving, packing, loading "
            "and relocation assistance."
        ),
        "display_order": 15,
    },
]


class Command(BaseCommand):
    help = "Create the initial GWANI POINT service categories."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        for category_data in CATEGORIES:
            category, created = ServiceCategory.objects.get_or_create(
                slug=category_data["slug"],
                defaults=category_data,
            )

            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created category: {category.name}"
                    )
                )
            else:
                existing_count += 1
                self.stdout.write(
                    f"Already exists: {category.name}"
                )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "Category seeding completed successfully."
            )
        )

        self.stdout.write(
            f"New categories created: {created_count}"
        )

        self.stdout.write(
            f"Existing categories preserved: {existing_count}"
        )

        self.stdout.write(
            f"Total categories in database: "
            f"{ServiceCategory.objects.count()}"
        )
