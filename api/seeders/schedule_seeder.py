from .base_seeder import Seeder
from schedules.models import Schedule
from users.models import CustomUser
from api.helpers import Utils
import datetime
from notifications.models import Notification

admin_email = Utils.admin_email


class ScheduleSeeder(Seeder):
    def run(self):
        admin_user = CustomUser.objects.get(email=admin_email)
        if admin_user:
            test_schedules = [
                {
                    'title': 'Morning Assembly',
                    'creator_id': admin_user.id,
                    'description': 'Daily morning assembly for all students.',
                    'start_time': (datetime.datetime.now() + datetime.timedelta(hours=2)).time(),
                    'end_time': (datetime.datetime.now() + datetime.timedelta(hours=6)).time(),
                    'date': datetime.date.today(),
                    "type": "meeting",
                },
                {
                    'title': 'Math Class',
                    'creator_id': admin_user.id,
                    'description': 'Mathematics class for Grade 10 students.',
                    'start_time': (datetime.datetime.now() + datetime.timedelta(hours=26)).time(),
                    'end_time': (datetime.datetime.now() + datetime.timedelta(hours=30)).time(),
                     'date': (datetime.datetime.now() + datetime.timedelta(days=1)).date(),
                    'type': 'exam',
                },
                {
                    'title': 'Lunch Break',
                    'creator_id': admin_user.id,
                    'description': 'Lunch break for all students.',
                    'start_time': (datetime.datetime.now() + datetime.timedelta(hours=51)).time(),
                    'end_time': (datetime.datetime.now() + datetime.timedelta(hours=60)).time(),
                     'date': (datetime.datetime.now() + datetime.timedelta(days=2)).date(),
                    'type': 'event',
                },
                {
                    'title': 'Science Class',
                    'creator_id': admin_user.id,
                    'description': 'Science class for Grade 8 students.',
                    'start_time': (datetime.datetime.now() + datetime.timedelta(hours=78)).time(),
                    'end_time': (datetime.datetime.now() + datetime.timedelta(hours=82)).time(),
                     'date': (datetime.datetime.now() + datetime.timedelta(days=3)).date(),
                    'type': 'notice',
                },
                {
                    'title': 'Sports Hour',
                    'creator_id': admin_user.id,
                    'description': 'Sports activities for all students.',
                    'start_time': (datetime.datetime.now() + datetime.timedelta(hours=98)).time(),
                    'end_time': (datetime.datetime.now() + datetime.timedelta(hours=105)).time(),
                     'date': (datetime.datetime.now() + datetime.timedelta(days=4)).date(),
                    'type': 'event',
                },
            ]

            for schedule_data in test_schedules:
                if not Schedule.objects.filter(title=schedule_data['title'], date=schedule_data['date'], description=schedule_data['description']).exists():
                    Schedule.objects.create(**schedule_data)
                    Notification.objects.create(
                        creator_id=admin_user.id,
                        title=schedule_data['title'],
                        content=schedule_data['description'],
                        type='info',
                        classes=['jss-1', 'jss-2', 'jss-3', 'sss-1', 'sss-2',  'sss-3'],
                    )
                    self.log_success(f"Created schedule: {schedule_data['title']} ({schedule_data['date']})")
                else:
                    self.log_warning(f"Schedule already exists: {schedule_data['title']} ({schedule_data['date']})")
        else:
            self.log_warning('Admin user does not exist. Please create an admin user first.')
