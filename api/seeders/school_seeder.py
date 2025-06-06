from .base_seeder import Seeder
from users.models import CustomUser
from api.helpers import Utils
from schools.models import School
from stakeholders.models import Stakeholder
from .user_seeder import UserSeeder

admin_email = Utils.admin_email


class SchoolSeeder(Seeder):
    def run(self):
        admin_user = CustomUser.objects.get(email=admin_email)
        if not admin_user:
            self.log_warning('Admin user not found')
            return

        # Create school
        school_data = {
            'name': 'Benion International Academy',
            'creator_id': admin_user.id,
            'address': '90 Majelisa Street, Kaduna, Nigeria',
            'motto': 'Knowledge is Wealth',
            'type': 'secondary',
            'phone': '+2348168766556',
            'email': 'info@benion-academy.com',
            'website': 'https://benion-academy.com',
            'established_date': '2022-01-14',
            'accreditation_number': 'ACC423488',
            'license_number': 'LIC789012',
            'student_capacity': 1000,
            'current_enrollment': 750,
            'subscription': {
                'plan': 'standard',
                'start_date': '2024-01-01T00:00:00Z',
                'end_date': '2024-12-31T23:59:59Z',
                'status': 'active'
            },
            'color': {
                'primary': '#1a237e',
                'secondary': '#0d47a1',
                'tertiary': '#2196f3',
                'accent': '#ff4081'
            },
            'logo': {
                'image_url': 'https://storage.example.com/schools/example-logo.png',
                'image_public_id': 'schools/example-school/logo',
                'svg': '<svg>...</svg>'
            },
            'facebook_url': 'https://facebook.com/benion-academy',
            'twitter_url': 'https://twitter.com/benion-academy',
            'instagram_url': 'https://instagram.com/benion-academy',
            'linkedin_url': 'https://linkedin.com/company/benion-academy',
            'is_active': True,
            'status': 'active'
        }

        if not School.objects.filter(name=school_data['name'], creator_id=school_data['creator_id']).exists():
            school = School.objects.create(**school_data)  # Use ** to unpack the dictionary
            self.log_success(f"School ({school_data['name']}) created successfully")
        else:
            school = School.objects.get(name=school_data['name'], creator_id=school_data['creator_id'])
            self.log_warning(f"School ({school_data['name']}) already exists")

        # Create stakeholders
        test_stakeholders = [
            {
                'user_id': CustomUser.objects.filter(role='teacher').first().id,
                'school_id': school.id,
                'type': 'teacher',
                'phone': '555-0101',
                'status': 'active',
                'position': 'Senior Teacher',
                'subjects': ['Mathematics', 'Physics'],
                'qualification': 'Masters in Education',
                'salary': 50000
            },
            {
                'user_id': CustomUser.objects.filter(role='parent').first().id,
                'school_id': school.id,
                'type': 'parent',
                'phone': '555-0102',
                'status': 'active',
                'occupation': 'Engineer',
                'address': '456 Parent St'
            },
            {
                'user_id': CustomUser.objects.filter(role='student').first().id,
                'school_id': school.id,
                'type': 'student',
                'phone': '555-0103',
                'status': 'active',
                'grade': '10th',
                'age': 15,
                'performance': 'excellent'
            },
            {
                'user_id': CustomUser.objects.filter(role='vendor').first().id,
                'school_id': school.id,
                'type': 'vendor',
                'phone': '555-0104',
                'status': 'active',
                'business': 'School Supplies Ltd',
                'services': ['Books', 'Stationery'],
                'contracts': ['2024 Supply Agreement']
            },
            {
                'user_id': CustomUser.objects.filter(role='staff').first().id,
                'school_id': school.id,
                'type': 'staff',
                'phone': '555-0105',
                'status': 'active',
                'position': 'Administrative Assistant',
                'salary': 35000
            }
        ]

        created_stakeholders = {}
        for stakeholder_data in test_stakeholders:
            stakeholder = Stakeholder.objects.create(
                creator_id=admin_user.id,
                **stakeholder_data
            )
            created_stakeholders[stakeholder_data['type']] = stakeholder
            self.log_success(f"Created stakeholder: {stakeholder_data['type']}")

        # Link student to parent
        student_stakeholder = created_stakeholders['student']
        parent_stakeholder = created_stakeholders['parent']

        # Update parent's children array
        parent_stakeholder.children = [student_stakeholder.id]
        parent_stakeholder.save()

        # Update student's guardian
        student_stakeholder.guardian = parent_stakeholder
        student_stakeholder.save()

        self.log_success("Completed school and stakeholder seeding")
