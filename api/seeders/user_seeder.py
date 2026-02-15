from .base_seeder import Seeder
from users.models import CustomUser
from django.contrib.auth.hashers import make_password
from api.helpers import Utils
from notifications.models import Notification
from wallets.models import Wallet
from django.conf import settings

admin_email = Utils.admin_email
admin_password = settings.ADMIN_PASSWORD


class UserSeeder(Seeder):
    def run(self):
        # Admin user
        if not CustomUser.objects.filter(email=admin_email).exists():
            new_admin = CustomUser.objects.create(
                email=admin_email,
                username='admin',
                password=make_password(admin_password),
                first_name='Admin',
                last_name='User',
                role='admin',
                is_staff=True,
                is_superuser=True,
            )
            Notification.objects.create(
                title='Welcome to the System',
                content=f'Your account has been created. Your default password is: {admin_password}',
                type='success',
                users=[new_admin.id],
            )

            Wallet.objects.create(
                creator_id=new_admin.id,
                user_id=new_admin.id,
                currency='NGN',
            )
            self.log_success(f'Admin ({admin_email}) user created successfully')
        else:
            self.log_warning(f'Admin ({admin_email}) user already exists')

        # Regular users
        admin_user = CustomUser.objects.get(email=admin_email)
        user_password = settings.USER_PASSWORD
        test_users = [
            {
                'email': 'bernard.iorver28@gmail.com',
                'creator_id': admin_user.id,
                'password': make_password(user_password),
                'first_name': 'Bernard',
                'last_name': 'Iorver',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
                'username': 'benion',
                'gender': 'male',
                'profile_image_url': 'https://firebasestorage.googleapis.com/v0/b/benion-database.appspot.com/o/others%2FBenion%20Snapchat%20Profile%20Photo.jpg?alt=media&token=76ef8fea-dd09-4baa-b542-df4404a250b6" alt="Profile" className="w-3/4 h-3/4 rounded-full',
            },
            {
                'email': 'john@example.com',
                'creator_id': admin_user.id,
                'password': make_password(user_password),
                'first_name': 'John',
                'last_name': 'Doe',
                'role': 'user',
                'username': 'johndoe',
                'gender': 'male'
            },
            {
                'email': 'jane@example.com',
                'creator_id': admin_user.id,
                 'password': make_password(user_password),
                'first_name': 'Jane',
                'last_name': 'Smith',
                'role': 'user',
                'username': 'janesmith',
                'gender': 'female'
            },
            {
                'email': 'groq-ai@example.com',
                'creator_id': admin_user.id,
                'password': make_password(user_password),
                'first_name': 'Groq',
                'last_name': 'AI',
                'role': 'ai-developer',
                'username': 'groq',
                'gender': 'male'
            },
            {
                'email': 'gemeni-ai@example.com',
                'creator_id': admin_user.id,
                'password': make_password(user_password),
                'first_name': 'Gemeni',
                'last_name': 'AI',
                'role': 'ai-developer',
                'username': 'gemeni',
                'gender': 'female'
            },
            {
                'email': 'pascaldaniel@test.com',
                'password': make_password(user_password),
                'first_name': 'Pascal',
                'last_name': 'Daniel',
                'role': 'moderator',
                'creator_id': admin_user.id,
                'username': 'pascaldaniel',
                'gender': 'male'
            },
            {
                'email': 'johnteacher@test.com',
                'password': make_password(user_password),
                'first_name': 'John',
                'last_name': 'Teacher',
                'role': 'teacher',
                'creator_id': admin_user.id,
                'username': 'johnteacher',
                'gender': 'male'
            },
            {
                'email': 'maryparent@test.com',
                'password': make_password(user_password),
                'first_name': 'Mary',
                'last_name': 'Parent',
                'role': 'parent',
                'creator_id': admin_user.id,
                'username': 'maryparent',
                'gender': 'female'
            },
            {
                'email': 'tomstudent@test.com',
                'password': make_password(user_password),
                'first_name': 'Tom',
                'last_name': 'Student',
                'role': 'student',
                'creator_id': admin_user.id,
                'username': 'tomstudent',
                'gender': 'male'
            },
            {
                'email': 'jamesvendor@test.com',
                'password': make_password(user_password),
                'first_name': 'James',
                'last_name': 'Vendor',
                'role': 'vendor',
                'creator_id': admin_user.id,
                'username': 'jamesvendor',
                'gender': 'male'
            },
            {
                'email': 'canteen@test.com',
                'password': make_password(user_password),
                'first_name': 'Canteen',
                'last_name': 'Staff',
                'role': 'canteen',
                'creator_id': admin_user.id,
                'username': 'canteenstaff',
                'gender': 'male'
            },
            {
                'email': 'sarahstaff@test.com',
                 'password': make_password(user_password),
                'first_name': 'Sarah',
                'last_name': 'Staff',
                'role': 'staff',
                'creator_id': admin_user.id,
                'username': 'sarahstaff',
                'gender': 'female',
            },
            {
                'email': 'michaelstaff@test.com',
                'password': make_password(user_password),
                'first_name': 'Michael',
                'last_name': 'Driver',
                'role': 'staff',
                'creator_id': admin_user.id,
                'username': 'michaelstaff',
                'gender': 'male',
            },
            {
                'email': 'emilystaff@test.com',
                'password': make_password(user_password),
                'first_name': 'Emily',
                'last_name': 'Warden',
                'role': 'staff',
                'creator_id': admin_user.id,
                'username': 'emilystaff',
                'gender': 'female',
            }
        ]

        if admin_user:
            for user_data in test_users:
                if not CustomUser.objects.filter(email=user_data['email']).exists():
                    new_user = CustomUser.objects.create(**user_data)
                    Notification.objects.create(
                        creator_id=admin_user.id,
                        title='Welcome to the System',
                        content=f'Your account has been created. Your default password is: {user_password}',
                        type='success',
                        users=[new_user.id],
                    )
                    self.log_success(f"Created user: {user_data['email']}")
                else:
                    self.log_warning(f"User already exists: {user_data['email']}")
        else:
            self.log_warning('Admin user does not exist. Please create an admin user first.')
