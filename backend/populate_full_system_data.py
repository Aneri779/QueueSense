# =============================================
# QueueSense - Full System Data Populator
# Seeds analytics, appointments, system settings,
# and queue entries for Admin, Staff, and Demo User roles.
# =============================================

from app import create_app, db
from app.models import (
    User, Staff, Service, Location, Appointment,
    QueueElder, QueueNormal, Analytics, SystemSettings
)
from datetime import datetime, timedelta, time, date
import random

app = create_app()

with app.app_context():
    print("Starting system data population...")

    # 1. System Settings Setup
    print("[1/4] Seeding System Settings...")
    settings_data = [
        ('elder_age_threshold', '60', 'Age threshold to classify user as elder'),
        ('default_service_window', '20', 'Default service window duration in minutes'),
        ('queue_refresh_interval', '5000', 'Queue status refresh interval in milliseconds'),
        ('voice_enabled', 'true', 'Enable voice announcements for token calls'),
        ('voice_repeat_count', '2', 'Number of times to repeat voice announcement'),
        ('elder_priority_weight', '3', 'Priority weight for elderly citizens'),
        ('appointment_priority_weight', '2', 'Priority weight for appointment holders'),
        ('wait_time_priority_weight', '1', 'Priority weight added per 10 mins wait'),
        ('auto_call_next', 'true', 'Automatically call next token when counter is ready')
    ]

    for key, val, desc in settings_data:
        setting = SystemSettings.query.filter_by(setting_key=key).first()
        if not setting:
            setting = SystemSettings(setting_key=key, setting_value=val, description=desc)
            db.session.add(setting)
        else:
            setting.setting_value = val
            setting.description = desc
    db.session.commit()
    print("   System Settings updated.")

    # Fetch users and services
    demo_user = User.query.filter_by(username='demo').first()
    admin_user = User.query.filter_by(username='admin').first()
    staff_user = User.query.filter_by(username='staff').first()
    all_users = User.query.all()
    services = Service.query.all()
    locations = Location.query.all()

    if not demo_user or not services or not locations:
        print("ERROR: Prerequisite users/services/locations not found!")
        exit(1)

    today = date.today()

    # 2. Seed Appointments for Demo User, Admin, and General Users
    print("[2/4] Seeding Appointments and Queues...")
    # Clear existing queues and appointments to avoid FK constraint errors
    QueueElder.query.delete()
    QueueNormal.query.delete()
    Appointment.query.delete()
    db.session.commit()

    # Appointments for Demo User (Today, Tomorrow, and Past)
    demo_apts = [
        # Today scheduled & checked-in
        (demo_user.user_id, services[0].service_id, locations[0].location_id, today, time(10, 0), time(10, 20), 'checked_in', 'Pension verification and update'),
        (demo_user.user_id, services[1].service_id, locations[1].location_id, today, time(14, 30), time(14, 50), 'scheduled', 'Senior citizen scheme inquiry'),
        # Tomorrow
        (demo_user.user_id, services[2].service_id, locations[2].location_id, today + timedelta(days=1), time(11, 0), time(11, 20), 'scheduled', 'Retirement benefits processing'),
        # Next Week
        (demo_user.user_id, services[3].service_id, locations[3].location_id, today + timedelta(days=5), time(15, 0), time(15, 20), 'scheduled', 'Digital Certificate Sync'),
        # Yesterday (Completed)
        (demo_user.user_id, services[4].service_id, locations[4].location_id, today - timedelta(days=1), time(9, 30), time(9, 50), 'completed', 'Annual Health Registry'),
    ]

    for uid, sid, lid, apt_date, t_start, t_end, status, notes in demo_apts:
        apt = Appointment(
            user_id=uid, service_id=sid, location_id=lid,
            appointment_date=apt_date, time_window_start=t_start, time_window_end=t_end,
            status=status, notes=notes
        )
        db.session.add(apt)

    # General user appointments
    for i, u in enumerate(all_users[:25]):
        s = services[i % len(services)]
        l = locations[i % len(locations)]
        apt_date = today + timedelta(days=random.randint(-3, 3))
        status = 'completed' if apt_date < today else ('scheduled' if apt_date > today else random.choice(['checked_in', 'scheduled']))
        
        start_h = random.randint(9, 16)
        apt = Appointment(
            user_id=u.user_id, service_id=s.service_id, location_id=l.location_id,
            appointment_date=apt_date,
            time_window_start=time(start_h, 0),
            time_window_end=time(start_h, 20),
            status=status,
            notes=f"Service request for {s.service_name}"
        )
        db.session.add(apt)

    db.session.commit()
    print("   Appointments populated.")

    # 3. Seed Analytics for Last 14 Days
    print("[3/4] Seeding Analytics Data...")
    Analytics.query.delete()
    db.session.commit()

    for day_offset in range(14, -1, -1):
        target_date = today - timedelta(days=day_offset)
        for s in services:
            l = Location.query.filter_by(service_id=s.service_id).first() or locations[0]
            
            # Realistic data curves
            elder_count = random.randint(12, 35)
            normal_count = random.randint(25, 75)
            total_served = elder_count + normal_count
            emergencies = random.randint(1, 6)
            avg_wait = round(random.uniform(7.5, 18.2), 1)
            avg_service = round(random.uniform(9.0, 15.5), 1)
            peak = random.choice([10, 11, 14, 15])
            no_shows = random.randint(0, 5)

            ana = Analytics(
                service_id=s.service_id,
                location_id=l.location_id,
                date=target_date,
                total_users_served=total_served,
                total_elder_served=elder_count,
                total_normal_served=normal_count,
                total_emergency=emergencies,
                avg_wait_time_minutes=avg_wait,
                avg_service_time_minutes=avg_service,
                peak_hour=peak,
                no_shows=no_shows
            )
            db.session.add(ana)

    db.session.commit()
    print("   14-day Analytics populated.")

    # 4. Seed Live Active Queue for Demo User & Staff counter
    print("[4/4] Seeding Active Queue Tokens...")
    # Add active token for Demo User
    demo_apt = Appointment.query.filter_by(user_id=demo_user.user_id, status='checked_in').first()
    demo_queue_entry = QueueNormal.query.filter_by(user_id=demo_user.user_id, status='waiting').first()
    if not demo_queue_entry:
        demo_queue_entry = QueueNormal(
            user_id=demo_user.user_id,
            service_id=services[0].service_id,
            location_id=locations[0].location_id,
            app_id=demo_apt.app_id if demo_apt else None,
            token="P101",
            priority_score=12,
            check_in_time=datetime.utcnow() - timedelta(minutes=15),
            status='waiting'
        )
        db.session.add(demo_queue_entry)

    db.session.commit()
    print("All system tables successfully populated!")

