# =============================================
# QueueSense - Sector Services Setup
# Populates Hospital, Bank, Government, and Restaurant
# services & locations into MySQL database.
# =============================================

from app import create_app, db
from app.models import (
    Service, Location, User, Staff, Appointment,
    QueueElder, QueueNormal, Analytics, SystemSettings
)
from datetime import datetime, timedelta, time, date
import random

app = create_app()

with app.app_context():
    print("Setting up Hospital, Bank, Government, and Restaurant services in MySQL database...")

    # Clear old data with FK safety
    db.session.execute(db.text("SET FOREIGN_KEY_CHECKS = 0"))
    QueueElder.query.delete()
    QueueNormal.query.delete()
    Appointment.query.delete()
    Analytics.query.delete()
    Location.query.delete()
    Service.query.delete()
    db.session.execute(db.text("SET FOREIGN_KEY_CHECKS = 1"))
    db.session.commit()

    # Define the 4 main sector services
    sector_services = [
        {
            'id': 1,
            'name': 'Hospital & Healthcare OPD',
            'code': 'H1',
            'icon': 'fa-hospital',
            'description': 'Outpatient department, emergency triage, and senior healthcare registration.',
            'elder_weight': 4,
            'appointment_weight': 3,
            'wait_time_weight': 2,
            'duration': 20,
            'locations': [
                {'id': 1, 'name': 'City General Hospital - Counter 1', 'address': '123 Medical Center Drive', 'start': time(8, 0), 'end': time(20, 0)},
                {'id': 2, 'name': 'Downtown Health Clinic - Counter 2', 'address': '456 Main Street', 'start': time(9, 0), 'end': time(18, 0)}
            ]
        },
        {
            'id': 2,
            'name': 'Bank & Financial Services',
            'code': 'B1',
            'icon': 'fa-building-columns',
            'description': 'Account opening, cash deposit/withdrawal, fixed deposits, and senior pension claims.',
            'elder_weight': 3,
            'appointment_weight': 2,
            'wait_time_weight': 1,
            'duration': 15,
            'locations': [
                {'id': 3, 'name': 'Central Bank - Main Branch', 'address': '789 Finance Avenue', 'start': time(9, 0), 'end': time(17, 0)},
                {'id': 4, 'name': 'Central Bank - Plaza Branch', 'address': '321 Shopping Plaza', 'start': time(10, 0), 'end': time(19, 0)}
            ]
        },
        {
            'id': 3,
            'name': 'Government & Public Services',
            'code': 'G1',
            'icon': 'fa-landmark',
            'description': 'Civic documents, passport verification, property tax, and senior welfare schemes.',
            'elder_weight': 3,
            'appointment_weight': 2,
            'wait_time_weight': 1,
            'duration': 25,
            'locations': [
                {'id': 5, 'name': 'Municipal Office - City Center', 'address': '555 Government Complex', 'start': time(9, 0), 'end': time(17, 0)},
                {'id': 6, 'name': 'Regional Admin Complex', 'address': '777 Secretariat Road', 'start': time(9, 0), 'end': time(16, 0)}
            ]
        },
        {
            'id': 4,
            'name': 'Restaurant Dining & Table Queue',
            'code': 'R1',
            'icon': 'fa-utensils',
            'description': 'Priority table reservation, family dining queues, and senior citizen seating.',
            'elder_weight': 2,
            'appointment_weight': 3,
            'wait_time_weight': 1,
            'duration': 30,
            'locations': [
                {'id': 7, 'name': 'Grand Bistro - Main Dining Hall', 'address': '100 Gourmet Street', 'start': time(11, 0), 'end': time(23, 0)},
                {'id': 8, 'name': 'Express Dine - Garden View', 'address': '200 Waterfront Avenue', 'start': time(12, 0), 'end': time(22, 0)}
            ]
        }
    ]

    # Insert Services & Locations
    print("Inserting Services & Locations into SQL...")
    created_services = []
    created_locations = []

    for s_info in sector_services:
        svc = Service(
            service_id=s_info['id'],
            service_name=s_info['name'],
            service_code=s_info['code'],
            icon=s_info['icon'],
            description=s_info['description'],
            elder_weight=s_info['elder_weight'],
            appointment_weight=s_info['appointment_weight'],
            wait_time_weight=s_info['wait_time_weight'],
            service_duration=s_info['duration'],
            is_active=True
        )
        db.session.add(svc)
        created_services.append(svc)

        for loc_info in s_info['locations']:
            loc = Location(
                location_id=loc_info['id'],
                service_id=s_info['id'],
                location_name=loc_info['name'],
                address=loc_info['address'],
                operating_hours_start=loc_info['start'],
                operating_hours_end=loc_info['end'],
                max_capacity=60,
                is_active=True
            )
            db.session.add(loc)
            created_locations.append(loc)

    db.session.commit()
    print("Services & Locations committed.")

    # Update Staff assigned services
    staff_entry = Staff.query.first()
    if staff_entry:
        staff_entry.assigned_services = [1, 2, 3, 4]
        db.session.commit()

    # Seed Appointments for Demo User across Hospital, Bank, Government, Restaurant
    print("Seeding Appointments across all 4 sectors...")
    demo_user = User.query.filter_by(username='demo').first()
    all_users = User.query.all()
    today = date.today()

    if demo_user:
        demo_apts = [
            (demo_user.user_id, 1, 1, today, time(10, 0), time(10, 20), 'checked_in', 'OPD Cardiology Checkup'),
            (demo_user.user_id, 2, 3, today, time(14, 0), time(14, 15), 'scheduled', 'Fixed Deposit Renewal'),
            (demo_user.user_id, 3, 5, today + timedelta(days=1), time(11, 30), time(11, 55), 'scheduled', 'Property Tax Verification'),
            (demo_user.user_id, 4, 7, today + timedelta(days=2), time(19, 0), time(19, 30), 'scheduled', 'Family Dinner Table Reservation'),
        ]
        for uid, sid, lid, apt_date, t_start, t_end, status, notes in demo_apts:
            apt = Appointment(
                user_id=uid, service_id=sid, location_id=lid,
                appointment_date=apt_date, time_window_start=t_start, time_window_end=t_end,
                status=status, notes=notes
            )
            db.session.add(apt)

    for i, u in enumerate(all_users[:20]):
        svc = created_services[i % len(created_services)]
        loc = created_locations[i % len(created_locations)]
        apt_date = today + timedelta(days=random.randint(-2, 2))
        apt = Appointment(
            user_id=u.user_id, service_id=svc.service_id, location_id=loc.location_id,
            appointment_date=apt_date,
            time_window_start=time(random.randint(9, 16), 0),
            time_window_end=time(random.randint(9, 16), 20),
            status='checked_in' if apt_date == today and i % 2 == 0 else ('completed' if apt_date < today else 'scheduled'),
            notes=f"Service request for {svc.service_name}"
        )
        db.session.add(apt)
    db.session.commit()

    # Seed 14-day Analytics for Hospital, Bank, Government, Restaurant
    print("Seeding Analytics for Hospital, Bank, Government, Restaurant...")
    for day_offset in range(14, -1, -1):
        target_date = today - timedelta(days=day_offset)
        for svc in created_services:
            loc = Location.query.filter_by(service_id=svc.service_id).first()
            elder_count = random.randint(15, 30)
            normal_count = random.randint(30, 65)
            total_served = elder_count + normal_count
            avg_w = round(random.uniform(8.0, 16.5), 1)
            avg_s = round(random.uniform(9.0, 14.0), 1)

            ana = Analytics(
                service_id=svc.service_id,
                location_id=loc.location_id,
                date=target_date,
                total_users_served=total_served,
                total_elder_served=elder_count,
                total_normal_served=normal_count,
                total_emergency=random.randint(1, 4),
                avg_wait_time_minutes=avg_w,
                avg_service_time_minutes=avg_s,
                peak_hour=random.choice([10, 11, 14, 15]),
                no_shows=random.randint(0, 3)
            )
            db.session.add(ana)
    db.session.commit()

    # Seed active queue tokens
    print("Seeding active queue tokens...")
    if demo_user:
        demo_queue = QueueNormal(
            user_id=demo_user.user_id,
            service_id=1,
            location_id=1,
            token="H101",
            priority_score=15,
            check_in_time=datetime.utcnow() - timedelta(minutes=10),
            status='waiting'
        )
        db.session.add(demo_queue)

    for i in range(6):
        u = all_users[i % len(all_users)]
        svc = created_services[i % len(created_services)]
        loc = created_locations[i % len(created_locations)]
        t_code = f"{svc.service_code}{102+i}"
        
        if i % 2 == 0:
            eq = QueueElder(
                user_id=u.user_id, service_id=svc.service_id, location_id=loc.location_id,
                token=t_code, priority_score=20,
                check_in_time=datetime.utcnow() - timedelta(minutes=random.randint(5, 25)),
                status='waiting'
            )
            db.session.add(eq)
        else:
            nq = QueueNormal(
                user_id=u.user_id, service_id=svc.service_id, location_id=loc.location_id,
                token=t_code, priority_score=10,
                check_in_time=datetime.utcnow() - timedelta(minutes=random.randint(5, 40)),
                status='waiting'
            )
            db.session.add(nq)

    db.session.commit()
    print("SUCCESS: Hospital, Bank, Government, and Restaurant services setup completed in MySQL!")

