from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from maintenance.models import (
    Asset, AssetCategory, ChecklistTemplate, ChecklistItem,
    ChecklistSubmission, ChecklistResponse, UserProfile
)


class Command(BaseCommand):
    help = 'Seed the database with demo data for all four asset categories.'

    def handle(self, *args, **options):
        if User.objects.filter(username='admin').exists():
            self.stdout.write('Seed data already present — skipping.')
            return

        self.stdout.write('Seeding database...')

        # Users
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Admin', 'last_name': 'User',
                'email': 'admin@itcportal.local', 'is_staff': True
            }
        )
        admin_user.set_password('admin123')
        admin_user.save()
        UserProfile.objects.get_or_create(
            user=admin_user,
            defaults={'role': 'admin', 'department': 'Facility Management'}
        )

        tech1, _ = User.objects.get_or_create(
            username='tech1',
            defaults={'first_name': 'Ali', 'last_name': 'Khan', 'email': 'ali@itcportal.local'}
        )
        tech1.set_password('tech123')
        tech1.save()
        UserProfile.objects.get_or_create(
            user=tech1,
            defaults={'role': 'technician', 'department': 'Electrical', 'phone': '+49 170 1234567'}
        )

        tech2, _ = User.objects.get_or_create(
            username='tech2',
            defaults={'first_name': 'Sara', 'last_name': 'Mueller', 'email': 'sara@itcportal.local'}
        )
        tech2.set_password('tech123')
        tech2.save()
        UserProfile.objects.get_or_create(
            user=tech2,
            defaults={'role': 'technician', 'department': 'Mechanical', 'phone': '+49 171 9876543'}
        )

        # Assets
        assets_data = [
            {'name': 'Main Distribution Panel A', 'asset_tag': 'ELEC-001',
             'category': AssetCategory.ELECTRICAL, 'location': 'Building A – Basement',
             'description': 'Main 400V distribution board for floors 1-5.'},
            {'name': 'Emergency Generator G1', 'asset_tag': 'ELEC-002',
             'category': AssetCategory.ELECTRICAL, 'location': 'External Generator Room',
             'description': '200 kVA diesel backup generator.'},
            {'name': 'UPS System – Server Room', 'asset_tag': 'ELEC-003',
             'category': AssetCategory.ELECTRICAL, 'location': 'Building B – Floor 2',
             'description': '40 kVA UPS for IT infrastructure.'},

            {'name': 'Rooftop AHU Unit 1', 'asset_tag': 'HVAC-001',
             'category': AssetCategory.HVAC, 'location': 'Building A – Rooftop',
             'description': 'Air handling unit for floors 1-3.'},
            {'name': 'Cooling Tower CT-2', 'asset_tag': 'HVAC-002',
             'category': AssetCategory.HVAC, 'location': 'External – West Side',
             'description': 'Evaporative cooling tower for chiller loop.'},
            {'name': 'Chiller Unit CH-1', 'asset_tag': 'HVAC-003',
             'category': AssetCategory.HVAC, 'location': 'Basement Plant Room',
             'description': '200 kW chiller.'},

            {'name': 'Booster Pump Set P1', 'asset_tag': 'PLMB-001',
             'category': AssetCategory.PLUMBING, 'location': 'Building A – Basement',
             'description': 'Cold water booster pumps (duty + standby).'},
            {'name': 'Calorifier HW-1', 'asset_tag': 'PLMB-002',
             'category': AssetCategory.PLUMBING, 'location': 'Building A – Basement',
             'description': '500L hot water storage.'},
            {'name': 'Water Softener WS-1', 'asset_tag': 'PLMB-003',
             'category': AssetCategory.PLUMBING, 'location': 'Utility Room – Floor 1',
             'description': 'Ion exchange water softener.'},

            {'name': 'Fire Alarm Control Panel', 'asset_tag': 'FIRE-001',
             'category': AssetCategory.FIRE_SAFETY, 'location': 'Reception – Ground Floor',
             'description': 'Addressable fire alarm panel, all zones.'},
            {'name': 'Sprinkler Pump Station', 'asset_tag': 'FIRE-002',
             'category': AssetCategory.FIRE_SAFETY, 'location': 'Basement Fire Room',
             'description': 'Electric + diesel standby + jockey pump.'},
            {'name': 'CO2 Suppression System', 'asset_tag': 'FIRE-003',
             'category': AssetCategory.FIRE_SAFETY, 'location': 'Server Room',
             'description': 'Total flood CO2 system for server room.'},
        ]

        assets = {}
        for d in assets_data:
            a, _ = Asset.objects.get_or_create(asset_tag=d['asset_tag'], defaults=d)
            assets[d['asset_tag']] = a

        # Checklist templates with items
        templates_data = [
            {
                'title': 'Electrical Equipment – Monthly Inspection',
                'category': AssetCategory.ELECTRICAL,
                'frequency': 'monthly',
                'description': 'Monthly preventive maintenance for electrical distribution equipment.',
                'items': [
                    ('Check incoming supply voltage (Phase L1)', '220-240 V', 'V', False),
                    ('Check incoming supply voltage (Phase L2)', '220-240 V', 'V', False),
                    ('Check incoming supply voltage (Phase L3)', '220-240 V', 'V', False),
                    ('Measure earth leakage current', '<30 mA', 'mA', True),
                    ('Inspect MCB/RCCB for trip marks or damage', 'No damage visible', '', False),
                    ('Check busbar temperature', '<60 deg C', 'deg C', True),
                    ('Inspect cable insulation for cracks', 'No defects', '', True),
                    ('Test emergency stop function', 'Operates correctly', '', True),
                    ('Check terminal screw torques', 'Firm, no loose connections', '', False),
                    ('Record power factor reading', '> 0.90', '', False),
                ]
            },
            {
                'title': 'HVAC System – Monthly Inspection',
                'category': AssetCategory.HVAC,
                'frequency': 'monthly',
                'description': 'Monthly inspection of AHUs, chillers and cooling towers.',
                'items': [
                    ('Check supply air temperature', '18-22 deg C', 'deg C', False),
                    ('Check return air temperature', '24-28 deg C', 'deg C', False),
                    ('Inspect air filters – differential pressure', '< 100 Pa', 'Pa', False),
                    ('Check refrigerant pressure (high side)', '14-16 bar', 'bar', True),
                    ('Check refrigerant pressure (low side)', '3-5 bar', 'bar', True),
                    ('Inspect fan belts for wear and tension', 'No cracks, correct tension', '', False),
                    ('Check cooling tower water level', 'Normal operating level', '', False),
                    ('Measure chilled water flow rate', '> 80% design flow', '', False),
                    ('Check condenser coil for fouling', 'Clean', '', False),
                    ('Verify thermostat setpoints', 'Set to 22 deg C', 'deg C', False),
                ]
            },
            {
                'title': 'Plumbing & Water – Monthly Inspection',
                'category': AssetCategory.PLUMBING,
                'frequency': 'monthly',
                'description': 'Monthly checks for water supply, pumps and storage.',
                'items': [
                    ('Check cold water pressure at pump outlet', '3.0-4.5 bar', 'bar', True),
                    ('Check hot water temp at calorifier outlet', '60-65 deg C', 'deg C', True),
                    ('Inspect pump for vibration or noise', 'No abnormal vibration', '', False),
                    ('Check pump motor current draw', '< rated FLA', 'A', False),
                    ('Inspect visible pipework for leaks', 'No leaks', '', True),
                    ('Check water softener salt level', '> 25 kg remaining', 'kg', False),
                    ('Test pressure relief valve', 'Opens and reseats correctly', '', True),
                    ('Check expansion vessel pre-charge', '1.5-2.0 bar', 'bar', False),
                    ('Inspect isolation valves – operate & return', 'No seized valves', '', False),
                    ('Check water meter readings', 'Record current reading', '', False),
                ]
            },
            {
                'title': 'Fire Safety Systems – Monthly Inspection',
                'category': AssetCategory.FIRE_SAFETY,
                'frequency': 'monthly',
                'description': 'Monthly inspection of fire detection and suppression systems.',
                'items': [
                    ('Test manual call point MCP-01', 'Signal received at panel', '', True),
                    ('Test smoke detector SD-01 with test spray', 'Alarm within 30s', '', True),
                    ('Check sprinkler pump pressure gauge', '7-9 bar', 'bar', True),
                    ('Test jockey pump auto start', 'Starts below 6 bar', '', True),
                    ('Inspect fire extinguishers – pressure', 'Green zone', '', True),
                    ('Check fire alarm panel for faults', 'No faults', '', True),
                    ('Verify emergency exit signs are lit', 'All lit', '', True),
                    ('Inspect CO2 cylinder pressure', '> 95% full', '', True),
                    ('Check fire door self-closing mechanism', 'Closes and latches', '', False),
                    ('Confirm fire log book up to date', 'Entries current', '', False),
                ]
            },
        ]

        templates = {}
        for td in templates_data:
            items = td.pop('items')
            tmpl, created = ChecklistTemplate.objects.get_or_create(
                title=td['title'],
                defaults={**td, 'created_by': admin_user}
            )
            templates[tmpl.title] = tmpl
            if created:
                for i, (desc, expected, unit, critical) in enumerate(items, 1):
                    ChecklistItem.objects.create(
                        template=tmpl, order=i, description=desc,
                        expected_value=expected, unit=unit, is_critical=critical
                    )

        # Sample submissions
        sample_submissions = [
            {
                'asset_tag': 'ELEC-001',
                'template_title': 'Electrical Equipment – Monthly Inspection',
                'user': tech1,
                'status': 'reviewed',
                'notes': 'Phase voltages within spec. Terminal at CB-07 slightly warm – tightened.',
                'responses': [
                    (1, '234', True, ''),
                    (2, '232', True, ''),
                    (3, '235', True, ''),
                    (4, '18', True, ''),
                    (5, '', True, ''),
                    (6, '58', True, 'CB-07 slightly warm, tightened terminal.'),
                    (7, '', True, ''),
                    (8, '', True, ''),
                    (9, '', True, ''),
                    (10, '0.92', True, ''),
                ],
            },
            {
                'asset_tag': 'HVAC-001',
                'template_title': 'HVAC System – Monthly Inspection',
                'user': tech2,
                'status': 'submitted',
                'notes': 'Filter differential pressure high – replacement scheduled.',
                'responses': [
                    (1, '19.5', True, ''),
                    (2, '25.2', True, ''),
                    (3, '120', False, 'Filter blocked – replacement scheduled.'),
                    (4, '15.1', True, ''),
                    (5, '4.2', True, ''),
                    (6, '', True, ''),
                    (7, '', True, ''),
                    (8, '', True, ''),
                    (9, '', True, ''),
                    (10, '22', True, ''),
                ],
            },
            {
                'asset_tag': 'PLMB-001',
                'template_title': 'Plumbing & Water – Monthly Inspection',
                'user': tech1,
                'status': 'reviewed',
                'notes': 'All within parameters. Salt replenished.',
                'responses': [
                    (1, '3.8', True, ''),
                    (2, '62', True, ''),
                    (3, '', True, ''),
                    (4, '', True, ''),
                    (5, '', True, ''),
                    (6, '20', False, 'Salt low – replenished to 40 kg.'),
                    (7, '', True, ''),
                    (8, '1.7', True, ''),
                    (9, '', True, ''),
                    (10, '4521', True, ''),
                ],
            },
            {
                'asset_tag': 'FIRE-001',
                'template_title': 'Fire Safety Systems – Monthly Inspection',
                'user': tech2,
                'status': 'reviewed',
                'notes': 'All systems operational. Log book updated.',
                'responses': [
                    (1, '', True, 'Signal confirmed with monitoring centre.'),
                    (2, '', True, ''),
                    (3, '8.2', True, ''),
                    (4, '', True, ''),
                    (5, '', True, ''),
                    (6, '', True, ''),
                    (7, '', True, ''),
                    (8, '97%', True, ''),
                    (9, '', True, ''),
                    (10, '', True, ''),
                ],
            },
        ]

        for s in sample_submissions:
            asset = assets[s['asset_tag']]
            template = templates[s['template_title']]
            sub, created = ChecklistSubmission.objects.get_or_create(
                asset=asset,
                template=template,
                submitted_by=s['user'],
                defaults={
                    'status': s['status'],
                    'notes': s['notes'],
                    'submitted_at': timezone.now(),
                    'reviewed_by': admin_user if s['status'] == 'reviewed' else None,
                    'reviewed_at': timezone.now() if s['status'] == 'reviewed' else None,
                }
            )
            if created:
                items = {item.order: item for item in template.items.all()}
                for order, actual, is_ok, note in s['responses']:
                    if order in items:
                        ChecklistResponse.objects.create(
                            submission=sub,
                            item=items[order],
                            actual_value=actual,
                            is_ok=is_ok,
                            note=note,
                        )

        self.stdout.write(self.style.SUCCESS(
            '\nDone! Users: admin/admin123, tech1/tech123, tech2/tech123'
        ))
