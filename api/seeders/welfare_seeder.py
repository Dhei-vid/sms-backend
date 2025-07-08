from .base_seeder import Seeder
from users.models import CustomUser
from api.helpers import Utils
from schools.models import School
from stakeholders.models import Stakeholder
from hostels.models import Hostel
from transports.models import Transport

admin_email = Utils.admin_email


class WelfareSeeder(Seeder):
    def run(self):
        admin_user = CustomUser.objects.get(email=admin_email)
        if not admin_user:
            self.log_warning('Admin user not found')
            return

        school = School.objects.filter(name='Delight Universal School').first()

        # Create hostels
        test_hostels = [
            {
                'school_id': school.id,
                'warden_id': Stakeholder.objects.filter(position='Hostel Warden', type='staff').first().id,
                'status': 'active',
                'name': 'Zamfara Hostel',
                'rooms': ['Zam Room 1', 'Zam Room 2', 'Zam Room 3', 'Zam Room 4', 'Zam Room 5', 'Zam Room 6'],
                'gender': 'male',
                'fees': '15000.00',
                'assignees': [
                    {
                        'stakeholder_id': Stakeholder.objects.filter(type='student').first().id,
                        'room': 'Zam Room 1',
                    },
                    {
                        'stakeholder_id': Stakeholder.objects.filter(type='student').last().id,
                        'room': 'Zam Room 6',
                    }
                ],
            }
        ]

        for hostel_data in test_hostels:
            found_hostel = Hostel.objects.filter(name=hostel_data['name']).exists()
            if not found_hostel:
                Hostel.objects.create(
                    creator_id=admin_user.id,
                    **hostel_data
                )
                self.log_success(f"Created hostel: {hostel_data['name']}")
            else:
                self.log_warning(f"Hostel: {hostel_data['name']} already exist")

            test_buses = [
                {
                    'school_id': school.id,
                    'driver_id': Stakeholder.objects.filter(position='School Bus Driver', type='staff').first().id,
                    'number': 'DRV123456',
                    'status': 'active',
                    'route': 'North Bank',
                    'seats': ['Seat 1', 'Seat 2', 'Seat 3', 'Seat 4'],
                    'assignees': [
                        {
                            'stakeholder_id': Stakeholder.objects.filter(type='teacher').first().id,
                            'seat': 'Seat 2',
                        },
                        {
                            'stakeholder_id': Stakeholder.objects.filter(type='student').last().id,
                            'room': 'Seat 4',
                        },
                        {
                            'stakeholder_id': Stakeholder.objects.filter(type='student').first().id,
                            'room': 'Seat 3',
                        },
                    ],
                }
            ]

            for bus_data in test_buses:
                found_transport = Transport.objects.filter(number=bus_data['number']).exists()
                if not found_transport:
                    Transport.objects.create(
                        creator_id=admin_user.id,
                        **bus_data
                    )
                    self.log_success(f"Created transport: {bus_data['number']}")
                else:
                    self.log_warning(f"Transport: {bus_data['number']} already exist")

        self.log_success("Completed hostel and transport seeding")
