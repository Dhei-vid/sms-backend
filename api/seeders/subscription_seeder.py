from .base_seeder import Seeder
from users.models import CustomUser
from api.helpers import Utils
from subscriptions.models import Subscription

admin_email = Utils.admin_email


class SubscriptionSeeder(Seeder):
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

        self.log_success("Completed subscription seeding")
