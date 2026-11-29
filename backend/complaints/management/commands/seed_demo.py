from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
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

# (dt_tuple, title, cat_name, location, severity, status, description, student_username, staff_username)
COMPLAINTS_DATA = [
    # ─── SEPTEMBER 2026 (10 complaints) ──────────────────────────────────────
    ((2026, 9, 3, 9, 20),
     'Wi-Fi connectivity drop during semester opening', 'Internet / Network', 'Library Reading Hall 1',
     'high', 'closed',
     'Over 60 students reporting frequent drops on eduroam Wi-Fi during orientation week. IP lease pool running out.',
     'sameer.yadav', 'togi.rao'),

    ((2026, 9, 7, 10, 45),
     'Water cooler dispensing dirty water in Academic Block B', 'Plumbing', 'Block B, 2nd Floor Water Station',
     'high', 'closed',
     'Water dispenser is producing cloudy brownish water with odor. Urgent health concern for attending students.',
     'manpreet.sidhu', 'neeraj.negi'),

    ((2026, 9, 11, 11, 15),
     'Main lecture hall sound system producing loud feedback hum', 'Technical Issues', 'Auditorium Hall A',
     'medium', 'closed',
     'Microphone audio oscillates with loud screeching sound during department guest presentations.',
     'tushar.chauhan', 'abhay.sanger'),

    ((2026, 9, 15, 14, 30),
     'Broken laboratory bench electrical sockets', 'Electrical', 'Electronics Lab 3, Ground Floor',
     'critical', 'closed',
     'Exposed wires near work tables 4 and 5 pose shock hazard during practical circuit testing.',
     'aryan', 'abhay.sanger'),

    ((2026, 9, 18, 15, 40),
     'Corridor window shattered by high winds', 'Infrastructure', 'Science Wing, 3rd Floor East',
     'medium', 'closed',
     'Glass fragments on floor and rain entering corridor near chemistry research labs.',
     'shivam.yadav', 'yogansh.mahajan'),

    ((2026, 9, 22, 8, 50),
     'Hostel mess kitchen exhaust fan seized', 'Facilities', 'Boys Hostel 2 Mess Kitchen',
     'high', 'closed',
     'Heavy smoke and heat accumulating in cooking area, kitchen staff unable to operate safely.',
     'sahil', 'abhay.sanger'),

    ((2026, 9, 25, 12, 10),
     'LAN ports dead across Department seminar hall', 'Internet / Network', 'CS Seminar Hall, Room 310',
     'medium', 'closed',
     'Wall ethernet ports 1 through 8 have no link light; conference video streaming compromised.',
     'sarthak', 'togi.rao'),

    ((2026, 9, 28, 9, 35),
     'Washroom main drain blocked causing backflow', 'Plumbing', 'Civil Block, Ground Floor Washroom',
     'high', 'closed',
     'Standing water overflowing onto corridor tile creating immediate slip hazard.',
     'ayush.gaur', 'neeraj.negi'),

    ((2026, 9, 29, 16, 20),
     'Split AC unit leaking water over server racks', 'Electrical', 'Department Server Closet B-12',
     'critical', 'closed',
     'Condensation drain pan overflowing directly above backup power inverter and switch array.',
     'manpreet.sidhu', 'abhay.sanger'),

    ((2026, 9, 30, 14, 5),
     'Fire extinguisher inspection tag expired', 'Maintenance', 'Library Stacks, Level 2',
     'low', 'closed',
     'Pressure gauge needle is in red recharge zone and inspection tag is overdue.',
     'harshit.aggarwal', 'yogansh.mahajan'),

    # ─── OCTOBER 2026 (10 complaints) ────────────────────────────────────────
    ((2026, 10, 2, 9, 15),
     'Campus Wi-Fi authentication portal down (502 Bad Gateway)', 'Internet / Network', 'All Academic Blocks',
     'critical', 'closed',
     'Captive portal server is unreachable; campus wide devices cannot authenticate or reach class resources.',
     'manpreet.sidhu', 'togi.rao'),

    ((2026, 10, 6, 13, 40),
     'Overhead water tank float valve failure causing overflow', 'Plumbing', 'Girls Hostel Block C Rooftop',
     'high', 'closed',
     'Rooftop water storage tank is spilling thousands of liters of clean water into the stairwell.',
     'aryan', 'neeraj.negi'),

    ((2026, 10, 9, 10, 25),
     'Computer Graphics Lab workstation monitors flickering', 'Technical Issues', 'Computer Lab 5, Level 2',
     'medium', 'closed',
     'Power delivery or refresh rate issue causing 12 monitor screens to blackout intermittently.',
     'sameer.yadav', 'togi.rao'),

    ((2026, 10, 13, 15, 10),
     'Broken wooden steps on amphitheater stage', 'Infrastructure', 'Central Amphitheater',
     'medium', 'closed',
     'Loose wooden risers pose tripping risk ahead of annual university cultural festival.',
     'tushar.chauhan', 'yogansh.mahajan'),

    ((2026, 10, 16, 11, 5),
     'High voltage power fluctuation tripping lab MCB', 'Electrical', 'High Voltage Lab, Room 104',
     'critical', 'closed',
     'Substation phase imbalance causes main circuit breaker to trip under medium experimental load.',
     'shivam.yadav', 'abhay.sanger'),

    ((2026, 10, 20, 14, 20),
     'Hand dryer in main faculty restroom smoking', 'Electrical', 'Admin Block, Level 1 Restroom',
     'high', 'closed',
     'Electric heating element overheating, producing burning plastic smell and smoke.',
     'sahil', 'abhay.sanger'),

    ((2026, 10, 23, 10, 50),
     'Elevator doors getting stuck mid-operation', 'Maintenance', 'Mechanical Wing, Lift 2',
     'high', 'closed',
     'Doors jam repeatedly when arriving at floor 3, requiring manual assistance from passengers.',
     'sarthak', 'yogansh.mahajan'),

    ((2026, 10, 27, 9, 40),
     'Ceiling plaster cracked and flaking above benches', 'Infrastructure', 'Classroom 204, South Wing',
     'medium', 'closed',
     'Chunks of plaster fell onto student desks overnight following heavy seasonal rain.',
     'ayush.gaur', 'yogansh.mahajan'),

    ((2026, 10, 29, 16, 15),
     'Sewer odor permeating first floor chemistry labs', 'Plumbing', 'Chemistry Wing, Corridor 1',
     'medium', 'reopened',
     'Dry p-trap or broken vent pipe leaking sewer gas into classrooms. Persisted after initial flush.',
     'harshit.aggarwal', 'neeraj.negi'),

    ((2026, 10, 30, 17, 30),
     'Sports complex perimeter light poles unpowered', 'Electrical', 'Basketball Court & Track',
     'low', 'closed',
     'Night time illumination completely dark since substation circuit breaker trip.',
     'sameer.yadav', 'abhay.sanger'),

    # ─── NOVEMBER 2026 (12 complaints across active & resolved statuses) ─────
    ((2026, 11, 3, 9, 30),
     'Core network switch failure causing Block B outage', 'Internet / Network', 'Block B, All Floors',
     'high', 'in_progress',
     'Multiple users in Block B experiencing internet outages and slow connectivity due to overheating switch.',
     'manpreet.sidhu', 'togi.rao'),

    ((2026, 11, 6, 11, 20),
     'Continuous Wi-Fi drops in Science Lab 4', 'Internet / Network', 'Lab 4, Science Block',
     'high', 'in_progress',
     'Wireless connection drops every 5 minutes during online lab simulations. Students unable to complete work.',
     'manpreet.sidhu', 'togi.rao'),

    ((2026, 11, 10, 10, 15),
     'Water pipe burst under wash basin', 'Plumbing', 'Block B, Ground Floor Restroom',
     'high', 'assigned',
     'Pressure line under middle wash basin split open, flooding hallway and creating slip danger.',
     'shivam.yadav', 'neeraj.negi'),

    ((2026, 11, 13, 14, 40),
     'Smart Projector no signal in Lecture Hall 2', 'Technical Issues', 'Lecture Hall 2, Main Building',
     'medium', 'submitted',
     'Projector HDMI input fails to handshake with instructor laptops during scheduled classes.',
     'ayush.gaur', None),

    ((2026, 11, 17, 11, 5),
     'Emergency fire exit sign illumination failed', 'Electrical', 'Corridor A, Level 3',
     'critical', 'under_review',
     'Emergency illumination lamp unlit during evening hours, failing mandatory campus safety audit.',
     'harshit.aggarwal', 'abhay.sanger'),

    ((2026, 11, 19, 13, 25),
     'Air conditioner compressor grinding noise', 'Electrical', 'Faculty Wing, Room 101',
     'low', 'resolved',
     'Grinding mechanical noise during startup; refrigerant line serviced. Awaiting user verification.',
     'manpreet.sidhu', 'abhay.sanger'),

    ((2026, 11, 21, 10, 10),
     'Broken window latch letting rain into classroom', 'Infrastructure', 'Room 205, East Wing',
     'medium', 'closed',
     'Latch replaced with stainless steel lock and glass pane resealed against moisture.',
     'tushar.chauhan', 'yogansh.mahajan'),

    ((2026, 11, 23, 12, 15),
     'Student portal inaccessible on campus Wi-Fi', 'Internet / Network', 'Block B, Computer Center',
     'high', 'reopened',
     'Portal returns 502 Bad Gateway during course registration. Issue recurred after temporary restart.',
     'manpreet.sidhu', 'togi.rao'),

    ((2026, 11, 25, 15, 30),
     'Canteen roof dripping water on food counter', 'Infrastructure', 'Canteen, North Wing',
     'high', 'submitted',
     'Persistent roof seepage during seasonal showers dripping onto meal serving counters.',
     'aryan', None),

    ((2026, 11, 27, 9, 45),
     'North Gate parking perimeter floodlight dark', 'Electrical', 'North Gate Parking Area',
     'medium', 'in_progress',
     'LED driver module failed. Replacement driver requisitioned and technician dispatched on site.',
     'sahil', 'abhay.sanger'),

    ((2026, 11, 28, 14, 10),
     'Central elevator stalled between floors 2 and 3', 'Maintenance', 'Admin Block, Central Lift',
     'high', 'assigned',
     'Elevator car trapped on second level brake interlock. Emergency maintenance team assigned.',
     'sarthak', 'yogansh.mahajan'),

    ((2026, 11, 29, 9, 15),
     'Bioinformatics lab server room thermostat malfunction', 'Technical Issues', 'Bio-Informatics Lab, Room 402',
     'critical', 'submitted',
     'Ambient room temp reached 32°C. High-performance GPU nodes throttling due to thermal limits.',
     'sarthak', None),
]


class Command(BaseCommand):
    help = 'Populate the database with realistic, chronologically verified demo data for ResolveIQ across Sept, Oct, and Nov 2026.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Reset existing demo data before seeding.')

    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write('Resetting existing database records...')
            Notification.objects.all().delete()
            Feedback.objects.all().delete()
            ComplaintActivity.objects.all().delete()
            Complaint.objects.all().delete()
            Incident.objects.all().delete()
            KnowledgeArticle.objects.all().delete()
            Category.objects.all().delete()
            User.objects.filter(username__in=[
                'admin', 'dinesh.reddy', 'manpreet.sidhu',
                'yogansh.mahajan', 'togi.rao', 'abhay.sanger', 'neeraj.negi',
                'sameer.yadav', 'tushar.chauhan', 'aryan', 'shivam.yadav',
                'sahil', 'sarthak', 'ayush.gaur', 'harshit.aggarwal',
                'john.doe', 'jane.smith'
            ]).delete()
            self.stdout.write('  Reset complete.')

        # ─── 1. USER CREATION ──────────────────────────────────────────────────────
        self.stdout.write('Configuring system users and roles...')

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

        # Responsible Staff (4)
        staff_data = [
            ('yogansh.mahajan', 'Yogansh', 'Mahajan', 'Facilities & Physical Plant', '+91 97654 32109'),
            ('togi.rao', 'Togi Varprasad', 'Rao', 'Network & IT Services', '+91 97123 45678'),
            ('abhay.sanger', 'Abhay', 'Sanger', 'Electrical & HVAC Engineering', '+91 97234 56789'),
            ('neeraj.negi', 'Neeraj', 'Negi', 'Civil Infrastructure & Plumbing', '+91 97345 67890'),
        ]
        staff_map = {}
        for uname, fname, lname, dept, phone in staff_data:
            s_user, _ = User.objects.get_or_create(
                username=uname,
                defaults={
                    'email': f"{uname}@resolveiq.local",
                    'first_name': fname,
                    'last_name': lname,
                    'is_staff': True,
                }
            )
            s_user.set_password('Staff@1234')
            s_user.save()
            s_user.profile.role = 'staff'
            s_user.profile.department = dept
            s_user.profile.phone = phone
            s_user.profile.save()
            staff_map[uname] = s_user

        # Students / Regular Users
        student_data = [
            ('manpreet.sidhu', 'Manpreet Singh', 'Sidhu', 'Computer Science & Engineering', '+91 98123 45678'),
            ('sameer.yadav', 'Sameer', 'Yadav', 'Information Technology', '+91 98234 56789'),
            ('tushar.chauhan', 'Tushar', 'Chauhan', 'Mechanical Engineering', '+91 98345 67890'),
            ('aryan', 'Aryan', 'Sharma', 'Electronics & Communication', '+91 98456 78901'),
            ('shivam.yadav', 'Shivam', 'Yadav', 'Civil Engineering', '+91 98567 89012'),
            ('sahil', 'Sahil', 'Verma', 'Chemical Engineering', '+91 98678 90123'),
            ('sarthak', 'Sarthak', 'Bhatia', 'Biotechnology', '+91 98789 01234'),
            ('ayush.gaur', 'Ayush', 'Gaur', 'Electrical Engineering', '+91 96543 21098'),
            ('harshit.aggarwal', 'Harshit', 'Aggarwal', 'Computer Applications', '+91 95432 10987'),
        ]
        student_map = {}
        for uname, fname, lname, dept, phone in student_data:
            st_user, _ = User.objects.get_or_create(
                username=uname,
                defaults={
                    'email': f"{uname}@resolveiq.local",
                    'first_name': fname,
                    'last_name': lname,
                }
            )
            st_user.set_password('User@1234')
            st_user.save()
            st_user.profile.role = 'user'
            st_user.profile.department = dept
            st_user.profile.phone = phone
            st_user.profile.save()
            student_map[uname] = st_user

        self.stdout.write(f'  Users initialized: Dinesh Reddy (Admin), 4 Staff, 9 Students ✓')

        # ─── 2. CATEGORIES ─────────────────────────────────────────────────────────
        categories = {}
        for name, priority, icon in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'default_priority': priority, 'icon': icon, 'is_active': True}
            )
            categories[name] = cat

        # ─── 3. SEEDING COMPLAINTS WITH AUTHENTIC REALISTIC TIMESTAMPS ─────────────
        self.stdout.write('Seeding complaints with realistic chronological timelines (Sep, Oct, Nov 2026)...')
        tz = timezone.get_current_timezone()
        complaints_created = []

        for (yr, mo, dy, hr, mn), title, cat_name, location, severity, status, description, st_name, staff_name in COMPLAINTS_DATA:
            cat = categories[cat_name]
            user = student_map[st_name]
            staff_user = staff_map.get(staff_name) if staff_name else None

            submitted_at = datetime(yr, mo, dy, hr, mn, tzinfo=tz)

            complaint = Complaint(
                user=user,
                title=title,
                description=description,
                category=cat,
                location=location,
                severity=severity,
                status=status,
                assigned_to=staff_user,
            )
            complaint.save()

            # Calculate SLA based on priority
            sla_hours = complaint.calculate_sla_hours(complaint.priority)
            sla_deadline = submitted_at + timedelta(hours=sla_hours)

            # Build authentic activity timelines
            latest_time = submitted_at

            # 1. Submitted activity
            act_sub = ComplaintActivity.objects.create(
                complaint=complaint,
                actor=user,
                action='Submitted',
                description=f"Complaint submitted by {user.get_full_name()} ({user.profile.department}) with severity '{severity.capitalize()}'.",
            )
            ComplaintActivity.objects.filter(pk=act_sub.pk).update(timestamp=submitted_at)

            # 2. Under Review activity (30 to 75 mins later)
            if status in ('under_review', 'assigned', 'in_progress', 'resolved', 'closed', 'reopened'):
                review_time = submitted_at + timedelta(minutes=random.randint(30, 75))
                latest_time = review_time
                act_rev = ComplaintActivity.objects.create(
                    complaint=complaint,
                    actor=admin_user,
                    action='Status: Under Review',
                    description=f"Complaint reviewed and prioritized by Administrator Dinesh Reddy. Priority set to '{complaint.priority.capitalize()}'.",
                )
                ComplaintActivity.objects.filter(pk=act_rev.pk).update(timestamp=review_time)

            # 3. Assigned Staff activity (45 to 110 mins after review)
            if staff_user and status in ('assigned', 'in_progress', 'resolved', 'closed', 'reopened'):
                assign_time = review_time + timedelta(minutes=random.randint(45, 110))
                latest_time = assign_time
                act_ass = ComplaintActivity.objects.create(
                    complaint=complaint,
                    actor=admin_user,
                    action='Assigned Staff',
                    description=f"Ticket assigned to {staff_user.get_full_name()} ({staff_user.profile.department}).",
                )
                ComplaintActivity.objects.filter(pk=act_ass.pk).update(timestamp=assign_time)

            # 4. In Progress activity (1 to 2.5 hours after assignment)
            if staff_user and status in ('in_progress', 'resolved', 'closed', 'reopened'):
                start_time = assign_time + timedelta(minutes=random.randint(60, 150))
                latest_time = start_time
                act_prog = ComplaintActivity.objects.create(
                    complaint=complaint,
                    actor=staff_user,
                    action='Status: In Progress',
                    description=f"{staff_user.get_full_name()} arrived on site at {location}. Initial diagnostic inspection commenced.",
                )
                ComplaintActivity.objects.filter(pk=act_prog.pk).update(timestamp=start_time)

            # 5. Resolved activity (3 to 14 hours after start)
            res_time = None
            if status in ('resolved', 'closed', 'reopened'):
                # Add realistic duration based on severity
                hrs_to_resolve = random.randint(3, 8) if severity in ('critical', 'high') else random.randint(8, 20)
                res_time = start_time + timedelta(hours=hrs_to_resolve, minutes=random.randint(5, 45))
                latest_time = res_time
                act_res = ComplaintActivity.objects.create(
                    complaint=complaint,
                    actor=staff_user or admin_user,
                    action='Status: Resolved',
                    description='Physical repairs and operational checks completed. Maintenance logged against campus standards. Awaiting student resolution confirmation.',
                )
                ComplaintActivity.objects.filter(pk=act_res.pk).update(timestamp=res_time)

            # 6. Closed (Resolution Confirmed) activity (2 to 18 hours after resolved)
            if status == 'closed':
                close_time = res_time + timedelta(hours=random.randint(2, 16), minutes=random.randint(10, 30))
                latest_time = close_time
                act_close = ComplaintActivity.objects.create(
                    complaint=complaint,
                    actor=user,
                    action='Resolution Confirmed',
                    description='Requester verified that the service issue was completely rectified. Complaint closed.',
                )
                ComplaintActivity.objects.filter(pk=act_close.pk).update(timestamp=close_time)

                # Feedback record
                fb, _ = Feedback.objects.get_or_create(
                    complaint=complaint,
                    defaults={
                        'user': user,
                        'rating': random.choice([4, 5]),
                        'comments': random.choice([
                            'Quick turnaround and courteous staff.',
                            'Properly fixed and clean work left behind.',
                            'Problem resolved within expected SLA window.',
                            'Excellent service by the maintenance team.',
                        ])
                    }
                )
                Feedback.objects.filter(pk=fb.pk).update(created_at=close_time + timedelta(minutes=15))

            # 7. Reopened activity (6 to 20 hours after resolved)
            if status == 'reopened':
                reopen_time = res_time + timedelta(hours=random.randint(6, 20))
                latest_time = reopen_time
                act_reopen = ComplaintActivity.objects.create(
                    complaint=complaint,
                    actor=user,
                    action='Resolution Rejected – Reopened',
                    description='Requester reported that the problem recurred during active usage. Complaint reopened for re-inspection.',
                )
                ComplaintActivity.objects.filter(pk=act_reopen.pk).update(timestamp=reopen_time)

            # Persist exact timestamps onto Complaint record using QuerySet.update()
            update_kwargs = {
                'created_at': submitted_at,
                'updated_at': latest_time,
                'sla_deadline': sla_deadline,
            }
            if status in ('resolved', 'closed'):
                update_kwargs['resolved_at'] = res_time
                update_kwargs['root_cause'] = 'Component wear, physical connection failure, or threshold capacity exceeded.'
                update_kwargs['resolution_notes'] = 'Inspected on-site, replaced worn parts with certified equipment, and completed functional safety checklist.'
                if status == 'closed':
                    update_kwargs['resolution_verified'] = True
            elif status == 'reopened':
                update_kwargs['reopened_reason'] = 'Fault recurred under peak operating load within 24 hours of reported resolution.'
                update_kwargs['resolution_rejected_reason'] = 'Issue persists during live usage. Needs secondary review.'

            Complaint.objects.filter(pk=complaint.pk).update(**update_kwargs)
            complaint.refresh_from_db()
            complaints_created.append(complaint)

        self.stdout.write(f'  All {len(complaints_created)} complaints seeded with realistic timestamps ✓')

        # ─── 4. INCIDENT INTELLIGENCE ──────────────────────────────────────────────
        self.stdout.write('Linking operational incidents...')
        net_cat = categories['Internet / Network']
        inc_date = datetime(2026, 11, 3, 9, 30, tzinfo=tz)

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
        Incident.objects.filter(pk=inc.pk).update(created_at=inc_date, updated_at=inc_date + timedelta(hours=4))

        # Group Block B network complaints
        for c in complaints_created:
            if c.category == net_cat and 'Block B' in c.location and c.incident is None:
                Complaint.objects.filter(pk=c.pk).update(incident=inc)

        self.stdout.write('  Incident created with realistic grouped complaints ✓')

        # ─── 5. KNOWLEDGE BASE ARTICLES ────────────────────────────────────────────
        self.stdout.write('Seeding knowledge base articles...')
        kb_date = datetime(2026, 9, 10, 11, 0, tzinfo=tz)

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
            art, _ = KnowledgeArticle.objects.get_or_create(
                title=art_data['title'],
                defaults={**art_data, 'category': cat, 'author': admin_user, 'is_published': True, 'views_count': random.randint(45, 140)}
            )
            KnowledgeArticle.objects.filter(pk=art.pk).update(created_at=kb_date, updated_at=kb_date + timedelta(days=12))

        self.stdout.write('  Knowledge base articles seeded ✓')

        # ─── 6. NOTIFICATIONS ──────────────────────────────────────────────────────
        self.stdout.write('Seeding notifications...')
        notif_time = datetime(2026, 11, 29, 9, 30, tzinfo=tz)
        notif, _ = Notification.objects.get_or_create(
            user=student_map['manpreet.sidhu'],
            title='Welcome to ResolveIQ!',
            defaults={
                'notification_type': 'general',
                'message': 'Welcome Manpreet Singh Sidhu. Your service request portal is ready. You can submit complaints, verify resolutions, and track ongoing maintenance.',
                'is_read': False,
            }
        )
        Notification.objects.filter(pk=notif.pk).update(created_at=notif_time)

        self.stdout.write('\n' + '='*68)
        self.stdout.write('  ResolveIQ Database Populated with Authentic Timestamps!')
        self.stdout.write('='*68)
        self.stdout.write('  Months Covered:      September (10), October (10), November (12)')
        self.stdout.write('  Administrator:       dinesh.reddy     / Admin@1234')
        self.stdout.write('  Responsible Staff:   yogansh.mahajan  / Staff@1234')
        self.stdout.write('                       togi.rao         / Staff@1234')
        self.stdout.write('                       abhay.sanger     / Staff@1234')
        self.stdout.write('                       neeraj.negi      / Staff@1234')
        self.stdout.write('  Primary User:        manpreet.sidhu   / User@1234')
        self.stdout.write('  Students:            sameer.yadav     / User@1234')
        self.stdout.write('                       tushar.chauhan   / User@1234')
        self.stdout.write('                       aryan            / User@1234')
        self.stdout.write('                       shivam.yadav     / User@1234')
        self.stdout.write('                       sahil            / User@1234')
        self.stdout.write('                       sarthak          / User@1234')
        self.stdout.write('                       ayush.gaur       / User@1234')
        self.stdout.write('                       harshit.aggarwal / User@1234')
        self.stdout.write('='*68)
