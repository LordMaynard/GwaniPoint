
"""
Seed the initial GWANI POINT individual service catalogue.

Usage:
    python manage.py seed_services

The command is safe to run multiple times.
Existing services are preserved and are not duplicated.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Service, ServiceCategory


SERVICE_DATA = [
    # --------------------------------------------------
    # PLUMBING
    # --------------------------------------------------
    {
        "category": "plumbing",
        "name": "Pipe Installation",
        "slug": "pipe-installation",
        "description": "Installation of water supply pipes and plumbing systems in residential and commercial properties.",
        "featured": True,
    },
    {
        "category": "plumbing",
        "name": "Pipe Leak Repair",
        "slug": "pipe-leak-repair",
        "description": "Inspection and repair of leaking water pipes, joints and plumbing connections.",
    },
    {
        "category": "plumbing",
        "name": "Drain Cleaning and Unblocking",
        "slug": "drain-cleaning-unblocking",
        "description": "Removal of blockages from sinks, drains, toilets and other drainage systems.",
    },
    {
        "category": "plumbing",
        "name": "Toilet Installation and Repair",
        "slug": "toilet-installation-repair",
        "description": "Installation, maintenance and repair of toilets, cisterns and flushing systems.",
    },
    {
        "category": "plumbing",
        "name": "Tap and Faucet Installation",
        "slug": "tap-faucet-installation",
        "description": "Installation and repair of water taps, faucets, shower fittings and related fixtures.",
    },

    # --------------------------------------------------
    # ELECTRICAL SERVICES
    # --------------------------------------------------
    {
        "category": "electrical-services",
        "name": "House Wiring",
        "slug": "house-wiring",
        "description": "Electrical wiring installation and replacement for residential and commercial buildings.",
        "featured": True,
    },
    {
        "category": "electrical-services",
        "name": "Electrical Fault Diagnosis",
        "slug": "electrical-fault-diagnosis",
        "description": "Inspection and troubleshooting of electrical faults, power interruptions and circuit problems.",
    },
    {
        "category": "electrical-services",
        "name": "Socket and Switch Installation",
        "slug": "socket-switch-installation",
        "description": "Installation and replacement of electrical sockets, switches and wall outlets.",
    },
    {
        "category": "electrical-services",
        "name": "Lighting Installation",
        "slug": "lighting-installation",
        "description": "Installation of indoor lights, outdoor lighting, security lights and lighting fixtures.",
    },
    {
        "category": "electrical-services",
        "name": "Electrical Panel and Distribution Board Repair",
        "slug": "electrical-panel-repair",
        "description": "Inspection, maintenance and repair of electrical distribution boards and circuit protection systems.",
    },

    # --------------------------------------------------
    # GENERATOR REPAIRS AND MAINTENANCE
    # --------------------------------------------------
    {
        "category": "generator-repairs-maintenance",
        "name": "Generator Servicing",
        "slug": "generator-servicing",
        "description": "Routine generator maintenance, inspection, oil replacement and general servicing.",
        "featured": True,
    },
    {
        "category": "generator-repairs-maintenance",
        "name": "Generator Engine Repair",
        "slug": "generator-engine-repair",
        "description": "Diagnosis and repair of generator engine faults and mechanical problems.",
    },
    {
        "category": "generator-repairs-maintenance",
        "name": "Generator Troubleshooting",
        "slug": "generator-troubleshooting",
        "description": "Inspection and diagnosis of generator starting, running and performance problems.",
    },
    {
        "category": "generator-repairs-maintenance",
        "name": "Generator Installation",
        "slug": "generator-installation",
        "description": "Installation, positioning and connection of generators for residential and commercial use.",
    },
    {
        "category": "generator-repairs-maintenance",
        "name": "Generator Alternator Repair",
        "slug": "generator-alternator-repair",
        "description": "Inspection and repair of generator alternators and electrical generation components.",
    },

    # --------------------------------------------------
    # AIR CONDITIONING AND REFRIGERATION
    # --------------------------------------------------
    {
        "category": "air-conditioning-refrigeration",
        "name": "Air Conditioner Installation",
        "slug": "air-conditioner-installation",
        "description": "Installation and setup of split, window and other residential or commercial air conditioning units.",
        "featured": True,
    },
    {
        "category": "air-conditioning-refrigeration",
        "name": "Air Conditioner Servicing",
        "slug": "air-conditioner-servicing",
        "description": "Cleaning, inspection and routine maintenance of air conditioning systems.",
    },
    {
        "category": "air-conditioning-refrigeration",
        "name": "Air Conditioner Repair",
        "slug": "air-conditioner-repair",
        "description": "Diagnosis and repair of air conditioning faults, cooling problems and electrical issues.",
    },
    {
        "category": "air-conditioning-refrigeration",
        "name": "Refrigerator Repair",
        "slug": "refrigerator-repair",
        "description": "Diagnosis and repair of domestic and commercial refrigerators.",
    },
    {
        "category": "air-conditioning-refrigeration",
        "name": "Freezer Repair",
        "slug": "freezer-repair",
        "description": "Inspection and repair of chest freezers, upright freezers and commercial freezing equipment.",
    },

    # --------------------------------------------------
    # CLEANING SERVICES
    # --------------------------------------------------
    {
        "category": "cleaning-services",
        "name": "Residential House Cleaning",
        "slug": "residential-house-cleaning",
        "description": "General cleaning of houses, apartments and residential properties.",
        "featured": True,
    },
    {
        "category": "cleaning-services",
        "name": "Office Cleaning",
        "slug": "office-cleaning",
        "description": "Routine and scheduled cleaning of offices, workspaces and commercial premises.",
    },
    {
        "category": "cleaning-services",
        "name": "Deep Cleaning",
        "slug": "deep-cleaning",
        "description": "Detailed cleaning of kitchens, bathrooms, floors, furniture and hard-to-reach areas.",
    },
    {
        "category": "cleaning-services",
        "name": "Post-Construction Cleaning",
        "slug": "post-construction-cleaning",
        "description": "Removal of construction dust, debris and residue after building or renovation work.",
    },
    {
        "category": "cleaning-services",
        "name": "Move-In and Move-Out Cleaning",
        "slug": "move-in-move-out-cleaning",
        "description": "Comprehensive property cleaning before moving into or leaving a home or office.",
    },

    # --------------------------------------------------
    # PAINTING AND DECORATION
    # --------------------------------------------------
    {
        "category": "painting-decoration",
        "name": "Interior House Painting",
        "slug": "interior-house-painting",
        "description": "Painting of interior walls, ceilings and other indoor surfaces.",
        "featured": True,
    },
    {
        "category": "painting-decoration",
        "name": "Exterior House Painting",
        "slug": "exterior-house-painting",
        "description": "Painting and protective finishing of external walls and building surfaces.",
    },
    {
        "category": "painting-decoration",
        "name": "Wall Screeding and Preparation",
        "slug": "wall-screeding-preparation",
        "description": "Wall surface preparation, filling, smoothing and screeding before painting.",
    },
    {
        "category": "painting-decoration",
        "name": "Decorative Wall Finishing",
        "slug": "decorative-wall-finishing",
        "description": "Decorative wall finishes, textures and specialist painting treatments.",
    },
    {
        "category": "painting-decoration",
        "name": "Wallpaper Installation",
        "slug": "wallpaper-installation",
        "description": "Measurement, preparation and installation of decorative wall coverings.",
    },

    # --------------------------------------------------
    # CARPENTRY AND FURNITURE
    # --------------------------------------------------
    {
        "category": "carpentry-furniture",
        "name": "Custom Furniture Making",
        "slug": "custom-furniture-making",
        "description": "Design and production of custom furniture for homes and commercial spaces.",
        "featured": True,
    },
    {
        "category": "carpentry-furniture",
        "name": "Door Installation and Repair",
        "slug": "door-installation-repair",
        "description": "Installation, adjustment and repair of wooden and other interior doors.",
    },
    {
        "category": "carpentry-furniture",
        "name": "Wardrobe and Cabinet Making",
        "slug": "wardrobe-cabinet-making",
        "description": "Construction and installation of wardrobes, kitchen cabinets and storage units.",
    },
    {
        "category": "carpentry-furniture",
        "name": "Furniture Repair",
        "slug": "furniture-repair",
        "description": "Repair and restoration of damaged chairs, tables, beds and other furniture.",
    },
    {
        "category": "carpentry-furniture",
        "name": "Kitchen Cabinet Installation",
        "slug": "kitchen-cabinet-installation",
        "description": "Installation and fitting of kitchen cabinets, shelves and storage components.",
    },

    # --------------------------------------------------
    # WELDING AND METAL FABRICATION
    # --------------------------------------------------
    {
        "category": "welding-metal-fabrication",
        "name": "Gate Fabrication",
        "slug": "gate-fabrication",
        "description": "Fabrication and installation of custom metal gates for residential and commercial properties.",
        "featured": True,
    },
    {
        "category": "welding-metal-fabrication",
        "name": "Metal Door Fabrication",
        "slug": "metal-door-fabrication",
        "description": "Fabrication and installation of metal security doors and related fittings.",
    },
    {
        "category": "welding-metal-fabrication",
        "name": "Window Burglar Proof Fabrication",
        "slug": "window-burglar-proof-fabrication",
        "description": "Measurement, fabrication and installation of window security bars and protective metalwork.",
    },
    {
        "category": "welding-metal-fabrication",
        "name": "Metal Welding and Repairs",
        "slug": "metal-welding-repairs",
        "description": "Welding and repair of damaged metal structures, equipment and components.",
    },
    {
        "category": "welding-metal-fabrication",
        "name": "Metal Railing Fabrication",
        "slug": "metal-railing-fabrication",
        "description": "Fabrication and installation of metal stair railings, balcony railings and handrails.",
    },

    # --------------------------------------------------
    # TILING AND FLOORING
    # --------------------------------------------------
    {
        "category": "tiling-flooring",
        "name": "Floor Tile Installation",
        "slug": "floor-tile-installation",
        "description": "Installation of floor tiles in residential and commercial buildings.",
        "featured": True,
    },
    {
        "category": "tiling-flooring",
        "name": "Wall Tile Installation",
        "slug": "wall-tile-installation",
        "description": "Installation of wall tiles in bathrooms, kitchens and other spaces.",
    },
    {
        "category": "tiling-flooring",
        "name": "Tile Replacement and Repair",
        "slug": "tile-replacement-repair",
        "description": "Replacement of broken tiles and repair of damaged tiled surfaces.",
    },
    {
        "category": "tiling-flooring",
        "name": "Floor Screeding",
        "slug": "floor-screeding",
        "description": "Preparation and levelling of floor surfaces before tile or flooring installation.",
    },
    {
        "category": "tiling-flooring",
        "name": "Marble and Stone Flooring",
        "slug": "marble-stone-flooring",
        "description": "Installation and finishing of marble, granite and other stone flooring materials.",
    },

    # --------------------------------------------------
    # ROOFING AND CEILING
    # --------------------------------------------------
    {
        "category": "roofing-ceiling",
        "name": "Roof Installation",
        "slug": "roof-installation",
        "description": "Installation of roofing systems for residential and commercial buildings.",
        "featured": True,
    },
    {
        "category": "roofing-ceiling",
        "name": "Roof Leak Repair",
        "slug": "roof-leak-repair",
        "description": "Inspection and repair of roof leaks, damaged sheets and roof waterproofing problems.",
    },
    {
        "category": "roofing-ceiling",
        "name": "Roof Replacement",
        "slug": "roof-replacement",
        "description": "Removal and replacement of existing roofing materials and components.",
    },
    {
        "category": "roofing-ceiling",
        "name": "POP Ceiling Installation",
        "slug": "pop-ceiling-installation",
        "description": "Design and installation of plaster of Paris ceiling systems and decorative features.",
    },
    {
        "category": "roofing-ceiling",
        "name": "Ceiling Repair and Replacement",
        "slug": "ceiling-repair-replacement",
        "description": "Repair and replacement of damaged ceiling boards, panels and support components.",
    },

    # --------------------------------------------------
    # BUILDING AND CONSTRUCTION
    # --------------------------------------------------
    {
        "category": "building-construction",
        "name": "Block Laying",
        "slug": "block-laying",
        "description": "Blockwork for walls, partitions and other building construction projects.",
        "featured": True,
    },
    {
        "category": "building-construction",
        "name": "Concrete Works",
        "slug": "concrete-works",
        "description": "Concrete mixing, placement and finishing for approved building and construction works.",
    },
    {
        "category": "building-construction",
        "name": "Building Renovation",
        "slug": "building-renovation",
        "description": "Renovation and improvement of existing residential and commercial buildings.",
    },
    {
        "category": "building-construction",
        "name": "Building Extension",
        "slug": "building-extension",
        "description": "Construction of additional rooms, spaces and extensions to existing buildings.",
    },
    {
        "category": "building-construction",
        "name": "Masonry and Plastering",
        "slug": "masonry-plastering",
        "description": "Masonry, wall rendering, plastering and related building finishing works.",
    },

    # --------------------------------------------------
    # AUTOMOTIVE REPAIRS
    # --------------------------------------------------
    {
        "category": "automotive-repairs",
        "name": "Car Diagnostics",
        "slug": "car-diagnostics",
        "description": "Vehicle fault diagnosis and inspection using appropriate automotive diagnostic equipment.",
        "featured": True,
    },
    {
        "category": "automotive-repairs",
        "name": "Engine Repair",
        "slug": "engine-repair",
        "description": "Inspection, diagnosis and repair of vehicle engine problems.",
    },
    {
        "category": "automotive-repairs",
        "name": "Brake System Repair",
        "slug": "brake-system-repair",
        "description": "Inspection and repair of vehicle brake pads, discs, drums and related components.",
    },
    {
        "category": "automotive-repairs",
        "name": "Car Battery Replacement",
        "slug": "car-battery-replacement",
        "description": "Vehicle battery testing, replacement and electrical connection inspection.",
    },
    {
        "category": "automotive-repairs",
        "name": "Vehicle Routine Maintenance",
        "slug": "vehicle-routine-maintenance",
        "description": "Routine vehicle maintenance, fluid checks, filter replacement and general servicing.",
    },

    # --------------------------------------------------
    # SOLAR INSTALLATION AND MAINTENANCE
    # --------------------------------------------------
    {
        "category": "solar-installation-maintenance",
        "name": "Solar Panel Installation",
        "slug": "solar-panel-installation",
        "description": "Installation and setup of solar panels for residential and commercial properties.",
        "featured": True,
    },
    {
        "category": "solar-installation-maintenance",
        "name": "Inverter Installation",
        "slug": "inverter-installation",
        "description": "Installation and configuration of inverter systems for backup and solar power.",
    },
    {
        "category": "solar-installation-maintenance",
        "name": "Solar Battery Installation",
        "slug": "solar-battery-installation",
        "description": "Installation and connection of batteries for solar and inverter systems.",
    },
    {
        "category": "solar-installation-maintenance",
        "name": "Solar System Maintenance",
        "slug": "solar-system-maintenance",
        "description": "Inspection, cleaning, testing and maintenance of installed solar power systems.",
    },
    {
        "category": "solar-installation-maintenance",
        "name": "Solar System Troubleshooting",
        "slug": "solar-system-troubleshooting",
        "description": "Diagnosis of solar power generation, inverter, battery and system performance problems.",
    },

    # --------------------------------------------------
    # LAUNDRY AND DRY CLEANING
    # --------------------------------------------------
    {
        "category": "laundry-dry-cleaning",
        "name": "Clothes Washing",
        "slug": "clothes-washing",
        "description": "Washing and care of everyday clothing and household garments.",
        "featured": True,
    },
    {
        "category": "laundry-dry-cleaning",
        "name": "Ironing Services",
        "slug": "ironing-services",
        "description": "Professional ironing and pressing of clothes and other suitable garments.",
    },
    {
        "category": "laundry-dry-cleaning",
        "name": "Dry Cleaning",
        "slug": "dry-cleaning",
        "description": "Specialist cleaning and care of garments requiring dry-cleaning treatment.",
    },
    {
        "category": "laundry-dry-cleaning",
        "name": "Bedding and Duvet Cleaning",
        "slug": "bedding-duvet-cleaning",
        "description": "Cleaning and care of bedsheets, duvets, blankets and other bedding items.",
    },
    {
        "category": "laundry-dry-cleaning",
        "name": "Laundry Pickup and Delivery",
        "slug": "laundry-pickup-delivery",
        "description": "Collection and delivery of laundry orders between customers and laundry providers.",
    },

    # --------------------------------------------------
    # MOVING AND RELOCATION
    # --------------------------------------------------
    {
        "category": "moving-relocation",
        "name": "Residential Moving",
        "slug": "residential-moving",
        "description": "Moving household belongings between residential properties.",
        "featured": True,
    },
    {
        "category": "moving-relocation",
        "name": "Office Relocation",
        "slug": "office-relocation",
        "description": "Moving office furniture, equipment and business belongings to a new location.",
    },
    {
        "category": "moving-relocation",
        "name": "Packing and Unpacking",
        "slug": "packing-unpacking",
        "description": "Packing, labelling and unpacking household or office belongings.",
    },
    {
        "category": "moving-relocation",
        "name": "Furniture Moving",
        "slug": "furniture-moving",
        "description": "Moving and handling furniture and bulky household or office items.",
    },
    {
        "category": "moving-relocation",
        "name": "Loading and Unloading",
        "slug": "loading-unloading",
        "description": "Loading and unloading goods, furniture and personal belongings during relocation.",
    },
]


class Command(BaseCommand):
    help = "Create the initial GWANI POINT individual service catalogue."

    def handle(self, *args, **options):
        category_slugs = {
            item["category"]
            for item in SERVICE_DATA
        }

        categories = {
            category.slug: category
            for category in ServiceCategory.objects.filter(
                slug__in=category_slugs
            )
        }

        missing_categories = category_slugs - set(categories)

        if missing_categories:
            missing = ", ".join(sorted(missing_categories))

            raise CommandError(
                "The following service categories do not exist: "
                f"{missing}. Run 'python manage.py seed_categories' first."
            )

        created_count = 0
        existing_count = 0

        with transaction.atomic():
            for item in SERVICE_DATA:
                category = categories[item["category"]]

                service_data = {
                    "category": category,
                    "name": item["name"],
                    "description": item["description"],
                    "is_featured": item.get("featured", False),
                    "is_active": True,
                    "display_order": item.get("display_order", 0),
                }

                service, created = Service.objects.get_or_create(
                    slug=item["slug"],
                    defaults=service_data,
                )

                if created:
                    created_count += 1

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Created: {category.name} → {service.name}"
                        )
                    )
                else:
                    existing_count += 1

                    self.stdout.write(
                        f"Already exists: {service.name}"
                    )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "Service catalogue seeding completed successfully."
            )
        )

        self.stdout.write(
            f"New services created: {created_count}"
        )

        self.stdout.write(
            f"Existing services preserved: {existing_count}"
        )

        self.stdout.write(
            f"Total services in database: {Service.objects.count()}"
        )

        self.stdout.write(
            f"Total service categories: {ServiceCategory.objects.count()}"
        )
