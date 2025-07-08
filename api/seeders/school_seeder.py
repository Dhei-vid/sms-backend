from .base_seeder import Seeder
from users.models import CustomUser
from api.helpers import Utils
from schools.models import School
from stakeholders.models import Stakeholder
from django.utils.timezone import make_aware
from wallets.models import Wallet
from subscriptions.models import Subscription
from datetime import datetime
from dateutil.relativedelta import relativedelta

admin_email = Utils.admin_email


class SchoolSeeder(Seeder):
    def run(self):
        admin_user = CustomUser.objects.get(email=admin_email)
        if not admin_user:
            self.log_warning('Admin user not found')
            return

        # Create subscription
        subscription_data = [
            {
                'plan': 'Basic Mini',
                'cost': '50000.00',
                'total_students': 100,
                'total_teachers': 10,
                'total_users': 110,
                'duration': 1,
                'features': [
                    'Up to 100 students', 'Basic features', 'Email support'
                ],
                'description': 'Up to 100 students, 10 teachers',
                'discount': 2500,
                'status': 'available',
            },
            {
                'plan': 'Basic',
                'cost': '200000.00',
                'total_students': 100,
                'total_teachers': 10,
                'total_users': 110,
                'duration': 4,
                'features': [
                    'Up to 100 students', 'Basic features', 'Email support'
                ],
                'description': 'Up to 100 students, 10 teachers',
                'discount': 7500,
                'status': 'available',
            },
            {
                'plan': 'Basic Max',
                'cost': '600000.00',
                'total_students': 100,
                'total_teachers': 10,
                'total_users': 110,
                'duration': 12,
                'features': [
                    'Up to 100 students', 'Basic features', 'Email support'
                ],
                'description': 'Up to 100 students, 10 teachers',
                'discount': 15000,
                'status': 'available',
            },
            {
                'plan': 'Premium Mini',
                'cost': '150000.00',
                'total_students': 1000,
                'total_teachers': 100,
                'total_users': 1500,
                'duration': 1,
                'features': [
                    'Unlimited students', 'Advanced features', 'Premium support'
                ],
                'description': 'Up to 1000 students, 50 teachers',
                'discount': 7500,
                'status': 'available',
            },
            {
                'plan': 'Premium',
                'cost': '600000.00',
                'total_students': 1000,
                'total_teachers': 100,
                'total_users': 1500,
                'duration': 4,
                'features': [
                    'Unlimited students', 'Advanced features', 'Premium support'
                ],
                'description': 'Up to 1000 students, 50 teachers',
                'discount': 15000,
                'status': 'available',
            },
            {
                'plan': 'Premium Max',
                'cost': '1800000.00',
                'total_students': 1000,
                'total_teachers': 100,
                'total_users': 1500,
                'duration': 12,
                'features': [
                    'Unlimited students', 'Advanced features', 'Premium support'
                ],
                'description': 'Up to 1000 students, 50 teachers',
                'discount': 20000,
                'status': 'available',
            },
            {
                'plan': 'Standard Mini',
                "cost": "100000.00",
                "total_students": 500,
                "total_teachers": 25,
                "total_users": 525,
                "duration": 1,
                "features": [
                    'Up to 500 students', 'Standard features', 'Priority support'
                ],
                "description": 'Up to 500 students, 25 teachers',
                "discount": 5000,
                "status": "available",
            },
            {
                'plan': 'Standard',
                "cost": "400000.00",
                "total_students": 500,
                "total_teachers": 25,
                "total_users": 525,
                "duration": 4,
                "features": [
                    'Up to 500 students', 'Standard features', 'Priority support'
                ],
                "description": 'Up to 500 students, 25 teachers',
                "discount": 7500,
                "status": "available",
            },
            {
                'plan': 'Standard Max',
                "cost": "1200000.00",
                "total_students": 500,
                "total_teachers": 25,
                "total_users": 525,
                "duration": 12,
                "features": [
                    'Up to 500 students', 'Standard features', 'Priority support'
                ],
                "description": 'Up to 500 students, 25 teachers',
                "discount": 10000,
                "status": "available",
            }
        ]

        for subscription_data in subscription_data:
            found_subscription = Subscription.objects.filter(plan=subscription_data['plan']).exists()
            if not found_subscription:
                Subscription.objects.create(
                    creator_id=admin_user.id,
                    **subscription_data
                )
                self.log_success(f"Created subscription: {subscription_data['plan']}")
            else:
                self.log_warning(f"Subscription: {subscription_data['plan']} already exist")

        # Create school
        school_data = {
            'name': 'Delight Universal School',
            'creator_id': admin_user.id,
            'address': '123 Education Street, City, Country',
            'motto': 'Knowledge is Wealth',
            'type': 'secondary',
            'phone': '+2348168766556',
            'email': 'info@delightsch.com',
            'website': 'https://delightsch.com',
            'established_date': '2022-01-14',
            'accreditation_number': 'ACC423488',
            'license_number': 'LIC789012',
            'student_capacity': 1000,
            'current_enrollment': 750,
            'subscription': {
                'subscription_id': Subscription.objects.filter(plan='Premium Max').first().id,
                'start_date': datetime.now().isoformat(),  # Convert to ISO 8601 string
                'end_date': (datetime.now() + relativedelta(months=4)).date().isoformat(),  # Convert to ISO 8601 string
                'status': 'active'
            },
            'color': {
                'primary': '#1a237e',
                'secondary': '#0d47a1',
                'tertiary': '#2196f3',
                'accent': '#ff4081'
            },
            'logo': {
                'image_url': None,
                'image_public_id': None,
                'svg': '<svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg"><rect width="80" height="80" rx="16" fill="#1a237e"/><path d="M20 15H60C62 15 64 17 64 19V31C64 33 62 35 60 35H20V15Z" fill="#2196f3"/><path d="M20 35H60L40 50L20 35Z" fill="#ff4081"/><path d="M25 55H55C57 55 59 57 59 59V61C59 63 57 65 55 65H25C23 65 21 63 21 61V59C21 57 23 55 25 55Z" fill="#2196f3"/><text x="40" y="28" fill="white" fontSize="12" textAnchor="middle" fontFamily="Arial">DUS</text><path d="M36 42H44" stroke="white" strokeWidth="2" strokeLinecap="round"/></svg>'
            },
            'facebook_url': 'https://facebook.com/delightsch',
            'twitter_url': 'https://twitter.com/delightsch',
            'instagram_url': 'https://instagram.com/delightsch',
            'linkedin_url': 'https://linkedin.com/company/delightsch',
            'is_active': True,
            'status': 'active',
            'term': {
                'name': 'first-term',
                'start_date': '2024-01-08',
                'end_date': '2024-04-30',
                'session': '2022/2023',
            },
            'classes': ['JSS 1', 'JSS 2', 'JSS 3', 'SSS 1', 'SSS 1 Science', 'SSS 1 Arts/Commercial', 'SSS 2', 'SSS 2 Science', 'SSS 2 Arts/Commercial',  'SSS 3', 'SSS 3 Science', 'SSS 3 Arts/Commercial']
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
                'salary': 50000,
                'class_assigned': 'SSS 3',
                'date_joined': make_aware(datetime.strptime('2022-02-18', '%Y-%m-%d')),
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
                'performance': 'excellent',
                'admission_number': 'ADM001',
                'school_fees': {
                    'paid': 38000,
                    'total': 50000,
                    'last_payment': '2022-10-14'
                },
                'position': 'Games Prefect',
                'class_assigned': 'SSS 3 Science',
                'date_joined': make_aware(datetime.strptime('2022-10-14', '%Y-%m-%d')),
            },
            {
                'user_id': CustomUser.objects.filter(role='vendor').first().id,
                'school_id': school.id,
                'type': 'vendor',
                'phone': '555-0104',
                'status': 'active',
                'business': 'School Supplies Ltd',
                'services': ['Books', 'Stationery'],
                'contracts': [
                    {
                        'id': "cnt-001",
                        'title': "Maths textbooks supply 2022 -2023",
                        'value': 57000,
                        'start_date': "2022-06-01",
                        'end_date': "2023-11-15",
                        'status': 'active'
                    }
                ]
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
            try:
                if not Stakeholder.objects.filter(user_id=stakeholder_data['user_id']).exists():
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
                else:
                    stakeholder = Stakeholder.objects.filter(user_id=stakeholder_data['user_id']).first()
                    self.log_warning(f"Stakeholder ({stakeholder_data['type']}) already exists")
            except Exception as e:
                self.log_warning(f"Error creating stakeholder ({stakeholder_data['type']}): {str(e)}")
                continue
            if not Wallet.objects.filter(user_id=stakeholder.user_id).exists():
                Wallet.objects.create(
                    creator_id=admin_user.id,
                    user_id=stakeholder.user_id,
                    school_id=school.id,
                    currency='NGN',
                )
            else:
                self.log_warning(f"Wallet for user ({stakeholder.type}) already exists")

        self.log_success("Completed school and stakeholder seeding")
