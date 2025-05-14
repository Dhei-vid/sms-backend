class Seeder:
    def __init__(self):
        self.command = None

    def set_command(self, command):
        self.command = command

    def run(self):
        raise NotImplementedError("Seeders must implement run() method")

    def log_success(self, message):
        if self.command:
            self.command.stdout.write(self.command.style.SUCCESS(message))

    def log_warning(self, message):
        if self.command:
            self.command.stdout.write(self.command.style.WARNING(message))