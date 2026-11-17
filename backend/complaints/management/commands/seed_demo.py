from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from complaints.models import Category, Complaint, ComplaintActivity, Feedback
from incidents.models import Incident
from knowledge.models import KnowledgeArticle
from notifications.models import Notification
from accounts.models import UserProfile
import random


CATEGORIES = [
    ('Technical Issues', 'high', 'cpu'),
    ('Infrastructure', 'medium', 'building'),
    ('Electrical', 'high', 'zap'),
    ('Plumbing', 'medium', 'droplets'),
    ('Internet / Network', 'high', 'wifi'),
    ('Maintenance', 'low', 'wrench'),
    ('Facilities', 'medium', 'clipboard'),
    ('Other', 'low', 'help-circle'),
]

SAMPLE_COMPLAINTS = [
    # (title, category_name, location, severity, status, description)
    ('Wi-Fi disconnecting repeatedly', 'Internet / Network', 'Lab 4, Science Block', 'high',
     'in_progress', 'The wireless connection drops every 5–10 minutes. Students cannot complete online assignments. The issue has persisted for 3 days.'),
    ('Water pipe leaking in restroom', 'Plumbing', 'Block B, Ground Floor Restroom', 'high',
     'assigned', 'A water pipe under the sink has been leaking since Monday. Water is pooling on the floor creating a slip hazard.'),
    ('Projector not working in Lecture Hall 2', 'Technical Issues', 'Lecture Hall 2, Main Building', 'medium',
     'submitted', 'The projector fails to display the laptop screen. The connection cable was replaced but the problem persists.'),
    ('Broken fire exit sign in corridor', 'Electrical', 'Corridor A, Level 3', 'critical',
     'under_review', 'The emergency fire exit sign is not illuminated. This is a safety hazard and must be rectified urgently.'),
    ('AC unit making loud noise', 'Electrical', 'Staff Room 101', 'low',
     'resolved', 'The air conditioning unit has been making a grinding noise for about two weeks. It becomes louder when first started.'),
    ('Broken window in classroom', 'Infrastructure', 'Room 205, East Wing', 'medium',
     'closed', 'A window panel in Room 205 is cracked and cannot close properly. Wind and rain enter the room.'),
    ('Internet portal inaccessible', 'Internet / Network', 'Block B, Computer Lab', 'high',
     'reopened', 'The student portal returns a 502 error. Students cannot access results or submit assignments.'),
    ('Canteen roof leaking during rain', 'Infrastructure', 'Canteen, Main Campus', 'high',
     'submitted', 'The canteen roof has started leaking whenever it rains. Water drips onto food preparation areas.'),
    ('Security light out near parking', 'Electrical', 'Parking Lot, North Entrance', 'medium',
     'in_progress', 'The floodlight near the north parking entrance has been off for several days. The area is completely dark at night.'),
    ('Elevator out of service', 'Maintenance', 'Admin Block, Main Elevator', 'high',
     'assigned', 'The main elevator is out of service. Staff and students with mobility issues cannot access the upper floors.'),
]


class Command(BaseCommand):
    help = 'Populate the database with realistic demo data for ResolveIQ.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Reset existing demo data before seeding.')

    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write('Resetting demo data...')
            Notification.objects.all().delete()
            Feedback.objects.all().delete()
            ComplaintActivity.objects.all().delete()
            Complaint.objects.all().delete()
            Incident.objects.all().delete()
            KnowledgeArticle.objects.all().delete()
            Category.objects.all().delete()
            User.objects.filter(username__in=['admin', 'john.doe', 'jane.smith']).delete()
            self.stdout.write('  Reset complete.')

        # --- Users ---
        self.stdout.write('Creating users...')
        admin, _ = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@resolveiq.local', 'first_name': 'Alex', 'last_name': 'Manager', 'is_staff': True}
        )
        if _:
            admin.set_password('Admin@1234')
            admin.save()
            admin.profile.role = 'admin'
            admin.profile.department = 'IT Administration'
            admin.profile.phone = '555-0001'
            admin.profile.save()

        demo_user, _ = User.objects.get_or_create(
            username='john.doe',
            defaults={'email': 'john.doe@resolveiq.local', 'first_name': 'John', 'last_name': 'Doe'}
        )
        if _:
            demo_user.set_password('User@1234')
            demo_user.save()
            demo_user.profile.role = 'user'
            demo_user.profile.department = 'Engineering'
            demo_user.profile.phone = '555-0002'
            demo_user.profile.save()

        staff_user, _ = User.objects.get_or_create(
            username='jane.smith',
            defaults={'email': 'jane.smith@resolveiq.local', 'first_name': 'Jane', 'last_name': 'Smith', 'is_staff': True}
        )
        if _:
            staff_user.set_password('Staff@1234')
            staff_user.save()
            staff_user.profile.role = 'staff'
            staff_user.profile.department = 'Facilities Management'
            staff_user.profile.phone = '555-0003'
            staff_user.profile.save()

        self.stdout.write('  Users: admin, john.doe, jane.smith ✓')

        # --- Categories ---
        self.stdout.write('Creating categories...')
        categories = {}
        for name, priority, icon in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'default_priority': priority, 'icon': icon, 'is_active': True}
            )
            categories[name] = cat
        self.stdout.write(f'  {len(categories)} categories ✓')

        # --- Complaints ---
        self.stdout.write('Creating complaints...')
        complaints_created = []
        for i, (title, cat_name, location, severity, status, description) in enumerate(SAMPLE_COMPLAINTS):
            cat = categories[cat_name]
            user = demo_user if i % 3 != 0 else admin

            existing = Complaint.objects.filter(title=title, user=user).first()
            if existing:
                complaints_created.append(existing)
                continue

            submitted_at = timezone.now() - timedelta(days=random.randint(1, 30), hours=random.randint(0, 23))

            complaint = Complaint(
                user=user,
                title=title,
                description=description,
                category=cat,
                location=location,
                severity=severity,
                status=status,
            )
            complaint.created_at = submitted_at
            complaint.save()
            complaint.created_at = submitted_at
            Complaint.objects.filter(pk=complaint.pk).update(created_at=submitted_at)

            # Activity: submitted
            ComplaintActivity.objects.create(
                complaint=complaint, actor=user, action='Submitted',
                description=f"Complaint submitted by {user.get_full_name() or user.username}.",
                timestamp=submitted_at,
            )

            # For non-submitted statuses, add additional history
            if status in ('under_review', 'assigned', 'in_progress', 'resolved', 'closed', 'reopened'):
                review_time = submitted_at + timedelta(hours=2)
                Complaint.objects.filter(pk=complaint.pk).update(status='under_review')
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=admin, action='Status: Under Review',
                    description='Complaint reviewed and taken under investigation.',
                    timestamp=review_time,
                )

            if status in ('assigned', 'in_progress', 'resolved', 'closed', 'reopened'):
                assign_time = submitted_at + timedelta(hours=5)
                Complaint.objects.filter(pk=complaint.pk).update(assigned_to=staff_user, status='assigned')
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=admin, action='Assigned Staff',
                    description=f"Assigned to {staff_user.get_full_name()}.",
                    timestamp=assign_time,
                )

            if status in ('in_progress', 'resolved', 'closed', 'reopened'):
                start_time = submitted_at + timedelta(hours=8)
                Complaint.objects.filter(pk=complaint.pk).update(status='in_progress')
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=staff_user, action='Status: In Progress',
                    description='Technician on-site. Work commenced.',
                    timestamp=start_time,
                )

            if status in ('resolved', 'closed'):
                res_time = submitted_at + timedelta(hours=20)
                Complaint.objects.filter(pk=complaint.pk).update(
                    status='resolved', resolved_at=res_time,
                    root_cause='Root cause identified and documented.',
                    resolution_notes='Issue resolved by maintenance team.'
                )
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=staff_user, action='Status: Resolved',
                    description='Issue has been resolved. Awaiting user confirmation.',
                    timestamp=res_time,
                )

            if status == 'closed':
                close_time = submitted_at + timedelta(hours=25)
                Complaint.objects.filter(pk=complaint.pk).update(status='closed', resolution_verified=True)
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=user, action='Resolution Confirmed',
                    description='User confirmed the issue is resolved. Complaint closed.',
                    timestamp=close_time,
                )
                # Add feedback for closed complaints
                Feedback.objects.get_or_create(
                    complaint=complaint,
                    defaults={'user': user, 'rating': random.randint(3, 5), 'comments': 'Issue resolved satisfactorily.'}
                )

            if status == 'reopened':
                reopen_time = submitted_at + timedelta(hours=26)
                Complaint.objects.filter(pk=complaint.pk).update(
                    status='reopened', reopened_reason='Problem recurred after the fix.'
                )
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=user, action='Resolution Rejected – Reopened',
                    description='User reported that the issue persists. Complaint reopened.',
                    timestamp=reopen_time,
                )

            complaint.refresh_from_db()
            complaints_created.append(complaint)

        self.stdout.write(f'  {len(complaints_created)} complaints ✓')

        # --- Incidents ---
        self.stdout.write('Creating incidents...')
        net_cat = categories['Internet / Network']
        inc, _ = Incident.objects.get_or_create(
            title='Network Connectivity Failure – Block B',
            defaults={
                'description': 'Multiple users in Block B are experiencing internet outages and slow connectivity. The issue appears to be linked to a faulty switch in the network room.',
                'location': 'Block B, All Floors',
                'category': net_cat,
                'severity': 'high',
                'status': 'investigating',
                'root_cause': 'Network switch failure detected in Server Room B-02.',
                'preventive_action': 'Replace aging switches and implement redundancy.',
                'created_by': admin,
            }
        )

        # Link related complaints to incident
        for c in complaints_created:
            if c.category == net_cat and c.incident is None:
                Complaint.objects.filter(pk=c.pk).update(incident=inc)
        self.stdout.write('  1 incident created ✓')

        # --- Knowledge Base ---
        self.stdout.write('Creating knowledge base articles...')
        articles_data = [
            {
                'title': 'Resolving Wi-Fi Disconnection Issues',
                'category': categories['Internet / Network'],
                'problem_description': 'Users experience repeated Wi-Fi disconnections, particularly in high-density areas such as labs and lecture halls.',
                'root_cause': 'Network switch capacity overload or DHCP lease exhaustion on the access point.',
                'resolution_steps': '1. Restart the access point.\n2. Check DHCP lease pool usage.\n3. Split users across two SSIDs if congested.\n4. Replace AP firmware if outdated.\n5. Increase DHCP pool range if needed.',
                'preventive_recommendations': 'Monitor AP load weekly. Plan capacity upgrades before semester starts.',
            },
            {
                'title': 'Plumbing Leak Response Procedure',
                'category': categories['Plumbing'],
                'problem_description': 'Water leaks from pipes or fixtures in restrooms, kitchens, or utility rooms.',
                'root_cause': 'Worn washers, pipe corrosion, or joint failure.',
                'resolution_steps': '1. Shut off water supply to the affected area.\n2. Place warning signs to prevent slip hazards.\n3. Contact licensed plumber for repair.\n4. Inspect adjacent pipes for corrosion.\n5. Document and photograph the damage.',
                'preventive_recommendations': 'Schedule quarterly pipe inspections. Replace washers annually.',
            },
            {
                'title': 'Projector Troubleshooting Guide',
                'category': categories['Technical Issues'],
                'problem_description': 'Projector fails to display laptop content or shows blank/distorted image.',
                'root_cause': 'Incorrect input source selection, faulty HDMI cable, or driver issue.',
                'resolution_steps': '1. Check cable connections at both ends.\n2. Press projector INPUT button to select correct source.\n3. Try a replacement cable.\n4. Update graphics driver on laptop.\n5. Reboot both projector and laptop.',
                'preventive_recommendations': 'Replace AV cables every 2 years. Keep spares in each lecture hall.',
            },
        ]

        for art_data in articles_data:
            cat = art_data.pop('category')
            KnowledgeArticle.objects.get_or_create(
                title=art_data['title'],
                defaults={**art_data, 'category': cat, 'author': admin, 'is_published': True, 'views_count': random.randint(10, 80)}
            )
        self.stdout.write('  3 knowledge base articles ✓')

        # --- Notifications ---
        self.stdout.write('Creating notifications...')
        if complaints_created:
            Notification.objects.get_or_create(
                user=demo_user, title='Welcome to ResolveIQ!',
                defaults={
                    'notification_type': 'general',
                    'message': 'Your account is set up. Submit a complaint using the sidebar to get started.',
                    'is_read': False,
                }
            )

        self.stdout.write('\n' + '='*50)
        self.stdout.write('  Demo data populated successfully!')
        self.stdout.write('='*50)
        self.stdout.write('  Admin:     admin / Admin@1234')
        self.stdout.write('  User:      john.doe / User@1234')
        self.stdout.write('  Staff:     jane.smith / Staff@1234')
        self.stdout.write('='*50)
