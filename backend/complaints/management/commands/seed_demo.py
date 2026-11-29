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
    # (title, category_name, location, severity, status, description, user_index)
    ('Wi-Fi disconnecting repeatedly in Science Block', 'Internet / Network', 'Lab 4, Science Block', 'high',
     'in_progress', 'The wireless connection drops every 5–10 minutes. Students cannot complete online lab assignments. The issue has persisted for 3 days.', 0),
    ('Water pipe leaking in Ground Floor restroom', 'Plumbing', 'Block B, Ground Floor Restroom', 'high',
     'assigned', 'A water pipe under the wash basin has been leaking continuously since Monday. Water is pooling on the floor creating a slip hazard.', 0),
    ('Smart Projector not displaying in Lecture Hall 2', 'Technical Issues', 'Lecture Hall 2, Main Building', 'medium',
     'submitted', 'The projector fails to detect laptop HDMI input. Cable replacement did not resolve the problem.', 1),
    ('Emergency fire exit sign illumination failed', 'Electrical', 'Corridor A, Level 3', 'critical',
     'under_review', 'The emergency fire exit sign is completely unlit. This is a severe safety hazard during evening hours and needs immediate replacement.', 2),
    ('Air conditioner grinding noise in faculty wing', 'Electrical', 'Faculty Wing, Room 101', 'low',
     'resolved', 'The AC unit has been making a harsh mechanical noise during startup. Airflow is also reduced.', 0),
    ('Broken window latch and cracked pane', 'Infrastructure', 'Room 205, East Wing', 'medium',
     'closed', 'A window panel in Room 205 is cracked and the latch is damaged, letting dust and rain enter the classroom.', 1),
    ('University student portal inaccessible on campus Wi-Fi', 'Internet / Network', 'Block B, Computer Center', 'high',
     'reopened', 'Student portal returns 502 Bad Gateway during course registration. The problem recurred after yesterday’s temporary server restart.', 0),
    ('Canteen dining hall roof seepage during rains', 'Infrastructure', 'Canteen, North Wing', 'high',
     'submitted', 'Water drips directly above the dining and food service counters during heavy rains.', 2),
    ('Campus perimeter floodlight not working', 'Electrical', 'North Gate Parking Area', 'medium',
     'in_progress', 'The security floodlight near the bicycle stand is dark at night, making vehicle retrieval unsafe.', 1),
    ('Passenger elevator stalled between floors 2 and 3', 'Maintenance', 'Admin Block, Central Lift', 'high',
     'assigned', 'The elevator is producing an intermittent warning alarm and remains suspended on floor 2. Mobility-impaired staff are unable to reach the dean’s office.', 0),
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
            User.objects.filter(username__in=[
                'admin', 'dinesh.reddy', 'manpreet.sidhu', 'yogansh.mahajan',
                'ayush.gaur', 'harshit.aggarwal', 'john.doe', 'jane.smith'
            ]).delete()
            self.stdout.write('  Reset complete.')

        # --- Users ---
        self.stdout.write('Creating users...')

        # Administrator: Dinesh Reddy
        admin_user, _ = User.objects.get_or_create(
            username='dinesh.reddy',
            defaults={
                'email': 'dinesh.reddy@resolveiq.local',
                'first_name': 'Dinesh',
                'last_name': 'Reddy',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('Admin@1234')
        admin_user.save()
        admin_user.profile.role = 'admin'
        admin_user.profile.department = 'Campus IT & Infrastructure'
        admin_user.profile.phone = '+91 98765 43210'
        admin_user.profile.save()

        # Regular User: Manpreet Singh Sidhu (Primary User)
        primary_user, _ = User.objects.get_or_create(
            username='manpreet.sidhu',
            defaults={
                'email': 'manpreet.sidhu@resolveiq.local',
                'first_name': 'Manpreet Singh',
                'last_name': 'Sidhu',
            }
        )
        primary_user.set_password('User@1234')
        primary_user.save()
        primary_user.profile.role = 'user'
        primary_user.profile.department = 'Computer Science & Engineering'
        primary_user.profile.phone = '+91 98123 45678'
        primary_user.profile.save()

        # Responsible Staff: Yogansh Mahajan
        staff_user, _ = User.objects.get_or_create(
            username='yogansh.mahajan',
            defaults={
                'email': 'yogansh.mahajan@resolveiq.local',
                'first_name': 'Yogansh',
                'last_name': 'Mahajan',
                'is_staff': True,
            }
        )
        staff_user.set_password('Staff@1234')
        staff_user.save()
        staff_user.profile.role = 'staff'
        staff_user.profile.department = 'Facilities & Physical Plant'
        staff_user.profile.phone = '+91 97654 32109'
        staff_user.profile.save()

        # User: Ayush Gaur
        user_ayush, _ = User.objects.get_or_create(
            username='ayush.gaur',
            defaults={
                'email': 'ayush.gaur@resolveiq.local',
                'first_name': 'Ayush',
                'last_name': 'Gaur',
            }
        )
        user_ayush.set_password('User@1234')
        user_ayush.save()
        user_ayush.profile.role = 'user'
        user_ayush.profile.department = 'Electrical Engineering'
        user_ayush.profile.phone = '+91 96543 21098'
        user_ayush.profile.save()

        # User: Harshit Aggarwal
        user_harshit, _ = User.objects.get_or_create(
            username='harshit.aggarwal',
            defaults={
                'email': 'harshit.aggarwal@resolveiq.local',
                'first_name': 'Harshit',
                'last_name': 'Aggarwal',
            }
        )
        user_harshit.set_password('User@1234')
        user_harshit.save()
        user_harshit.profile.role = 'user'
        user_harshit.profile.department = 'Mechanical Engineering'
        user_harshit.profile.phone = '+91 95432 10987'
        user_harshit.profile.save()

        demo_users_pool = [primary_user, user_ayush, user_harshit]

        self.stdout.write('  Users: dinesh.reddy, manpreet.sidhu, yogansh.mahajan, ayush.gaur, harshit.aggarwal ✓')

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
        for i, (title, cat_name, location, severity, status, description, user_idx) in enumerate(SAMPLE_COMPLAINTS):
            cat = categories[cat_name]
            user = demo_users_pool[user_idx % len(demo_users_pool)]

            existing = Complaint.objects.filter(title=title, user=user).first()
            if existing:
                complaints_created.append(existing)
                continue

            submitted_at = timezone.now() - timedelta(days=random.randint(1, 28), hours=random.randint(1, 22))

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
            Complaint.objects.filter(pk=complaint.pk).update(created_at=submitted_at)

            # Activity: submitted
            ComplaintActivity.objects.create(
                complaint=complaint, actor=user, action='Submitted',
                description=f"Complaint submitted by {user.get_full_name()}.",
                timestamp=submitted_at,
            )

            # Additional lifecycle history
            if status in ('under_review', 'assigned', 'in_progress', 'resolved', 'closed', 'reopened'):
                review_time = submitted_at + timedelta(hours=2)
                Complaint.objects.filter(pk=complaint.pk).update(status='under_review')
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=admin_user, action='Status: Under Review',
                    description='Complaint reviewed by Administrator Dinesh Reddy.',
                    timestamp=review_time,
                )

            if status in ('assigned', 'in_progress', 'resolved', 'closed', 'reopened'):
                assign_time = submitted_at + timedelta(hours=4)
                Complaint.objects.filter(pk=complaint.pk).update(assigned_to=staff_user, status='assigned')
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=admin_user, action='Assigned Staff',
                    description=f"Assigned to {staff_user.get_full_name()} (Facilities & Physical Plant).",
                    timestamp=assign_time,
                )

            if status in ('in_progress', 'resolved', 'closed', 'reopened'):
                start_time = submitted_at + timedelta(hours=6)
                Complaint.objects.filter(pk=complaint.pk).update(status='in_progress')
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=staff_user, action='Status: In Progress',
                    description='Staff arrived on-site. Inspection and repair initiated.',
                    timestamp=start_time,
                )

            if status in ('resolved', 'closed'):
                res_time = submitted_at + timedelta(hours=14)
                Complaint.objects.filter(pk=complaint.pk).update(
                    status='resolved', resolved_at=res_time,
                    root_cause='Component wear and tear addressed with certified replacement.',
                    resolution_notes='Repairs completed, inspected, and verified against safety checklist.'
                )
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=staff_user, action='Status: Resolved',
                    description='Work completed by maintenance team. Awaiting user resolution verification.',
                    timestamp=res_time,
                )

            if status == 'closed':
                close_time = submitted_at + timedelta(hours=18)
                Complaint.objects.filter(pk=complaint.pk).update(status='closed', resolution_verified=True)
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=user, action='Resolution Confirmed',
                    description='User verified resolution in person and closed the ticket.',
                    timestamp=close_time,
                )
                # Add feedback
                Feedback.objects.get_or_create(
                    complaint=complaint,
                    defaults={'user': user, 'rating': 5, 'comments': 'Resolved promptly and clean work done.'}
                )

            if status == 'reopened':
                reopen_time = submitted_at + timedelta(hours=20)
                Complaint.objects.filter(pk=complaint.pk).update(
                    status='reopened', reopened_reason='Problem recurred within 24 hours of reported fix.'
                )
                ComplaintActivity.objects.create(
                    complaint=complaint, actor=user, action='Resolution Rejected – Reopened',
                    description='User rejected resolution stating the problem recurred. Ticket reopened for inspection.',
                    timestamp=reopen_time,
                )

            complaint.refresh_from_db()
            complaints_created.append(complaint)

        self.stdout.write(f'  {len(complaints_created)} complaints ✓')

        # --- Incidents ---
        self.stdout.write('Creating incidents...')
        net_cat = categories['Internet / Network']
        inc, _ = Incident.objects.get_or_create(
            title='Core Network Switch Failure – Block B',
            defaults={
                'description': 'Multiple users in Block B reported continuous Wi-Fi disconnections and portal downtime due to an overheating L3 aggregation switch in Server Room B-02.',
                'location': 'Block B, All Floors',
                'category': net_cat,
                'severity': 'high',
                'status': 'investigating',
                'root_cause': 'Power supply capacitor breakdown on core distribution switch B-SW01.',
                'preventive_action': 'Install secondary redundant switch and upgrade server room ventilation.',
                'created_by': admin_user,
            }
        )

        for c in complaints_created:
            if c.category == net_cat and c.incident is None:
                Complaint.objects.filter(pk=c.pk).update(incident=inc)
        self.stdout.write('  1 incident created with linked complaints ✓')

        # --- Knowledge Base ---
        self.stdout.write('Creating knowledge base articles...')
        articles_data = [
            {
                'title': 'Resolving Campus Wi-Fi Disconnection & Authentication Failures',
                'category': categories['Internet / Network'],
                'problem_description': 'Laptops and smartphones experience frequent disconnections in high-density areas like lecture halls and science labs.',
                'root_cause': 'Access point channel congestion and DHCP lease pool exhaustion during peak lecture hours.',
                'resolution_steps': '1. Forget network profile and reconnect with university credentials.\n2. Verify device IP lease renews under the 10.20.x.x subnet.\n3. Switch to 5GHz band if available.\n4. If failure persists, report AP MAC address to IT desk.',
                'preventive_recommendations': 'Perform bi-weekly DHCP pool audits and deploy dual-band load balancing.',
            },
            {
                'title': 'Water Pipe Leak Emergency Containment & Reporting',
                'category': categories['Plumbing'],
                'problem_description': 'Water leaking from valves or sanitary lines creating pooling hazards in academic blocks.',
                'root_cause': 'Gasket degradation and seasonal water pressure surges.',
                'resolution_steps': '1. Turn local isolation valve clockwise to stop main flow.\n2. Place yellow hazard caution sign near wet areas.\n3. Log service ticket marked High severity in ResolveIQ.\n4. Duty plumber dispatches within 30 minutes.',
                'preventive_recommendations': 'Execute quarterly pressure testing on all risers.',
            },
            {
                'title': 'Classroom Projector HDMI Signal Troubleshooting',
                'category': categories['Technical Issues'],
                'problem_description': 'Ceiling-mounted projector displays "No Signal" or flashes intermittently during lecture presentations.',
                'root_cause': 'Bent pins in wall-plate HDMI connectors or unsupported display resolution scaling.',
                'resolution_steps': '1. Set laptop display output to 1920x1080 @ 60Hz.\n2. Use Windows Key + P to verify "Duplicate" mode.\n3. Inspect wall-socket connector for physical damage.\n4. Power cycle projector via wall controller.',
                'preventive_recommendations': 'Keep spare high-grade braided HDMI patch cables in department offices.',
            },
        ]

        for art_data in articles_data:
            cat = art_data.pop('category')
            KnowledgeArticle.objects.get_or_create(
                title=art_data['title'],
                defaults={**art_data, 'category': cat, 'author': admin_user, 'is_published': True, 'views_count': random.randint(15, 95)}
            )
        self.stdout.write('  3 knowledge base articles ✓')

        # --- Notifications ---
        self.stdout.write('Creating notifications...')
        Notification.objects.get_or_create(
            user=primary_user, title='Welcome to ResolveIQ!',
            defaults={
                'notification_type': 'general',
                'message': 'Welcome Manpreet Singh Sidhu. Your service portal is active. You can track complaints, verify resolutions, and review outages.',
                'is_read': False,
            }
        )

        self.stdout.write('\n' + '='*60)
        self.stdout.write('  ResolveIQ Demo Data Populated Successfully!')
        self.stdout.write('='*60)
        self.stdout.write('  Administrator:   dinesh.reddy     / Admin@1234')
        self.stdout.write('  Regular User:    manpreet.sidhu   / User@1234')
        self.stdout.write('  Staff Member:    yogansh.mahajan  / Staff@1234')
        self.stdout.write('  Student User:    ayush.gaur       / User@1234')
        self.stdout.write('  Student User:    harshit.aggarwal / User@1234')
        self.stdout.write('='*60)
