from django.core.management.base import BaseCommand
from api.seeders.user_seeder import UserSeeder
from api.seeders.product_seeder import ProductSeeder
from api.seeders.school_seeder import SchoolSeeder
from api.seeders.schedule_seeder import ScheduleSeeder
from api.seeders.subscription_seeder import SubscriptionSeeder
from api.seeders.welfare_seeder import WelfareSeeder
# Import other seeders here


class Command(BaseCommand):
    help = 'Seed the database with initial data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--class',
            dest='seeder_class',
            help='Specify a seeder class to run'
        )

    def handle(self, *args, **options):
        # List of all seeders
        seeders = {
            'users': UserSeeder,
            'products': ProductSeeder,
            'subscriptions': SubscriptionSeeder,
            'schools': SchoolSeeder,
            'schedules': ScheduleSeeder,
            'welfare': WelfareSeeder,  # Uncomment if you have a WelfareSeeder
            # Add other seeders here
        }

        try:
            if options['seeder_class']:
                if options['seeder_class'] not in seeders:
                    self.stdout.write(
                        self.style.ERROR(f"Seeder {options['seeder_class']} not found")
                    )
                    return

                seeder = seeders[options['seeder_class']]()
                seeder.set_command(self)
                seeder.run()
                self.stdout.write(
                    self.style.SUCCESS(f"Successfully ran {options['seeder_class']} seeder")
                )
            else:
                # Run all seeders
                for seeder_name, seeder_class in seeders.items():
                    self.stdout.write(
                        self.style.NOTICE(f"Running {seeder_name} seeder...")
                    )
                    seeder = seeder_class()
                    seeder.set_command(self)
                    seeder.run()

                self.stdout.write(
                    self.style.SUCCESS('Database seeding completed successfully')
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error seeding database: {str(e)}')
            )
